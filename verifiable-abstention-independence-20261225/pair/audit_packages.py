"""Optional comparison of original decision data. Read pinned ZIPs in memory only."""
import io
import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from check import (HERE, DOMAIN, SCHEMAS, digest, distinct, k, read_json,
                   require, struct, unique)

PINS = {
    'v1': (32778, 'b57ba3272e1b4ff14ed47af4bb43ab1cf5cce9e620910b2b5a43bf0932aa9db4', 10),
    'v2': (45965, 'a3e4debb474930d3b352347c921a5a975ce3eeaebf64c770ae604f441908298f', 18),
}

def sha(b):
    return sha256(b).hexdigest()

def structural(v, r):
    verdict = r['verdict']
    t = r['observedAt']
    return all((
        verdict in range(1,7),
        int(r['evaluator'],16) != 0, int(r['targetContract'],16) != 0,
        verdict not in (1,2) or int(r['evidenceRoot'],16) != 0,
        verdict != 1 or (int(r['deliverableHash'],16) != 0 and r['validUntil'] > t),
        v != 'v2' or verdict not in (1,2,5) or int(r['criteriaHash'],16) != 0,
        all(not r[field] or r[field] > t for field in ('validUntil','reviewDeadline')),
        distinct(r) or r['independence']==1,
        verdict != 1 or r['independence']!=0,
    ))

def checks(v, domain, r, ctx):
    fields=['targetContract','subjectId','deliverableHash']
    if v=='v2': fields.append('criteriaHash')
    bound=domain['chainId']==ctx['expectedChainId'] and all(
        r[field]==ctx['expected'+field[0].upper()+field[1:]] for field in fields)
    fresh=(r['observedAt']<=ctx['now']<r['validUntil'] and
           r['observedAt']<=ctx.get('firstSeenAt',ctx['now']))
    return {'digest':'0x'+digest(v,domain,r).hex(),
            'structuralValid':structural(v,r), 'bindingValid':bound,
            'isIndependent':distinct(r), 'fresh':fresh}

def audit(blob):
    v=next((v for v,(size,pin,_) in PINS.items() if (len(blob),sha(blob))==(size,pin)),None)
    require(v is not None,'unexpected archive size or SHA-256')
    with ZipFile(io.BytesIO(blob)) as z:
        names=z.namelist()
        require(len(names)==8 and z.testzip() is None,'ZIP inventory or CRC')
        files={n.split('/',1)[1]:z.read(n) for n in names}
    manifest=files.pop('MANIFEST.sha256')
    listed={}
    for line in manifest.decode('utf-8').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  \./(.+)',line)
        require(m and m[2] not in listed, 'manifest entry')
        listed[m[2]]=m[1]
    require(len(files)==7 and listed=={name:sha(b) for name,b in files.items()},
            'incomplete or mismatching manifest')
    body=files['test-vectors/verdict-vectors.json']
    doc=json.loads(body,object_pairs_hook=unique)
    domain=doc['domain']
    rows=doc['vectors']
    require([x['id'] for x in rows]==['V%02d'%i for i in range(1,PINS[v][2]+1)],
            'unexpected vector identifiers')
    dt='0x'+k(SCHEMAS[v].encode('ascii')).hex()
    ds='0x'+struct(DOMAIN,domain).hex()
    data={'domainTypeString':DOMAIN, 'domainTypeHash':'0x'+k(DOMAIN.encode('ascii')).hex(),
          'domainSeparator':ds,'typeString':SCHEMAS[v],'typeHash':dt}
    require(doc['eip712']==data and dt.encode('ascii') in files['erc-xxxx.md'],'type metadata')
    checked=[]
    for vector in rows:
        values=checks(v,domain,vector['receipt'],vector['context'])
        comparisons={key:x==vector['expected'][key] for key,x in values.items()}
        require(all(comparisons.values()),vector['id']+' '+str(comparisons))
        checked.append({'id':vector['id'],'recomputed':values,'matches':comparisons})
    row=rows[0]
    original=row['receipt']
    test=read_json(HERE/(v+'.json'))['receipt']['message']
    p=read_json(HERE/'policy.json')
    require(original != test and dict(original,evaluator=p['binding']['evaluator'])==test
            and p['domain']==domain and p['now']==row['context']['now'],'V01 adaptation')
    report={'version':v,'draft':doc['version'],'zip_bytes':len(blob),'zip_sha256':sha(blob),
            'manifest_sha256':sha(manifest),'manifest_entries':len(listed),
            'vectors_sha256':sha(body),'draft_sha256':sha(files['erc-xxxx.md']),
            'type_hash':dt,'domain_separator':ds,'vectors_checked':len(checked),
            'vectors':checked,'adaptation_changed_evaluator_only':True,
            'V01':{'declared_signer_present':'signer' in row['context'],
                   'signature_present':bool(re.search(r'"[^"]*signature[^"]*"\s*:',json.dumps(row),re.I)),
                   'attestation_present':bool(re.search(r'"[^"]*attestat[^"]*"\s*:',json.dumps(row),re.I)),
                   'disposition_expected':row['expected']['disposition'],
                   'quality_signal_expected':row['expected']['countsAsIndependentQualitySignal'],
                   'requireIndependentForAction':row['context']['policy']['requireIndependentForAction']}}
    if v=='v2':
        examples=doc['criteriaHashEncoding']['workedExamples']
        for label in ('A','B'):
            x=examples[label]
            b=x['preimage'].encode('utf-8')
            require(len(b)==x['preimageByteLength'] and '0x'+k(b).hex()==x['criteriaHash']
                    and sha(b)==x['sha256OfSamePreimage'], 'criteria '+label)
        pair=rows[10]['expected']['pairedReceipt']
        require(pair['receipt']==original and pair['expected']['digest']==checked[0]['recomputed']['digest'],
                'V11 paired receipt must repeat V01')
        report['paired_v11_repeats_v01']=True
        report['criteria_preimages_checked']=['A','B']
    return report

if __name__=='__main__':
    if len(sys.argv)!=2:
        raise SystemExit('Usage: python audit_packages.py /path/to/one-original.zip')
    src=Path(sys.argv[1])
    require(src.stat().st_size in [p[0] for p in PINS.values()], 'unexpected archive size')
    report=audit(src.read_bytes())
    print(json.dumps(report,indent=2,sort_keys=True))
    require(report==read_json(HERE/('audit-'+report['version']+'.json')),'replay differs')
