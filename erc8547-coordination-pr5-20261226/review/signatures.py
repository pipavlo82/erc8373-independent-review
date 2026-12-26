"""Signature and message checks from the pinned ERC text. No signing keys are used."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from replay import PINS, READ, SHA, need, pins, output, invoke, coord, nodes, ROOT
import json
import re
from collections import Counter
from datetime import date
from Crypto.Hash import keccak
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey
from cryptography.exceptions import InvalidSignature
from pqcrypto import InvalidSignatureError
from pqcrypto.sign import ml_dsa_65 as pq
from dilithium_py.ml_dsa import ML_DSA_65 as dp

AUX = PINS / 'additional' / 'assets' / 'eip-8547'
K = lambda b: keccak.new(digest_bits=256,data=b).digest()
HX = lambda b: '0x'+b.hex()
ADDR = re.compile(r'0x[0-9a-f]{40}')
DEC = re.compile(r'0|[1-9][0-9]*')


def unhex(s,size):
    need(re.fullmatch('0x[0-9a-f]+',s) and len(s)==2+2*size, 'hex width')
    return bytes.fromhex(s[2:])


def fmt(x, sort=False):
    # Ordered message members. Reports and requests use sorted ASCII keys, no floats.
    return json.dumps(x,sort_keys=sort,ensure_ascii=False,separators=(',',':')).encode('utf8')


def tree(entries):
    # Recursive split at the largest power of two smaller than n, equivalent to
    # carrying an unpaired node intact. Deliberately independent of both checkers.
    if not entries:
        return K(bytes([2]))
    if len(entries)==1:
        return K(bytes([0])+entries[0].encode('utf8'))
    k = 1 << ((len(entries)-1).bit_length()-1)
    return K(bytes([1])+tree(entries[:k])+tree(entries[k:]))


def rebuild(att,v,request):
    aid = att['agentId']
    if request:
        need(isinstance(aid,str) and DEC.fullmatch(aid), 'nested agentId')
        aid = int(aid)
    need(type(aid) is int and 0<=aid<2**256, 'numeric id')
    day = date.fromisoformat(att['day'])
    need(day.isoformat()==att['day'],'day')
    need(v in (1,2,3),'version')
    msg = {'v':v,'standard':'pq-agent-log','agentRegistry':att['agentRegistry'],'agentId':aid,'day':att['day']}
    if v>=2:
        w=att['wallets']
        need(w==sorted(set(w)) and all(ADDR.fullmatch(a) for a in w), 'wallet order')
        msg['wallets']=HX(K(fmt(w)))
    if v==3:
        rr=att['resolutions']
        tuples=[(i['day'],i['wallet']) for i in rr]
        need(len(rr) in range(1,65) and tuples==sorted(set(tuples)), 'resolution order')
        need(all(date.fromisoformat(i['day'])<day and ADDR.fullmatch(i['wallet']) and i['as'] in ('adopt','disown') for i in rr), 'resolution shape')
        wire=[{k:r[k] for k in ('day','wallet','as')} for r in rr]
        msg['resolves']=HX(K(fmt(wire)))
    else:
        need('resolutions' not in att,'extra resolutions')
    msg['entries']=len(att['entries'])
    msg['root']=HX(tree(att['entries']))
    return fmt(msg)


def read_records():
    c=coord('head')
    yield 'coordination.A', READ(c/'coordination-vectors.json')['attestation'],2
    yield 'coordination.base-sepolia', READ(c/'runs/base-sepolia.json')['attestation'],2
    for p in sorted((AUX/'refusals').rglob('*.json')):
        x=READ(p)
        yield 'refusals.'+p.stem, x.get('attestation',x),2
    for x in READ(AUX/'request-vectors.json')['cases']:
        yield 'request.'+x['id'],x['payload']['attestation'],1
    ref=READ(AUX/'test-vectors.json')
    # The core vectors give registry, day and ID only inside the example message.
    # Hold those values fixed, explicitly, for the three conformance fixtures.
    core = dict(agentRegistry='eip155:4663:0x8004A169FB4a3325136EB29fA0ceB6D2e539a432',
                agentId=21409, day='2026-12-04', entries=ref['entries'],publicKey=ref['publicKey'],alg='ML-DSA-65')
    need(HX(tree(ref['entries']))==ref['entriesRoot'] and HX(tree([]))==ref['emptyRoot'],'core entry roots')
    need(HX(K(unhex(core['publicKey'],1952)))==ref['publicKeyHash'],'key hash')
    need(HX(K(b'\x00'+ref['message'].encode()))==ref['messageLeaf'],'leaf v1')
    need(HX(K(b'\x03'+K(ref['message'].encode())+K(unhex(ref['signature'],3309))))==ref['attestationLeafV2'],'leaf v2')
    for v in (1,2,3):
        sub = ref if v==1 else ref['v'+str(v)]
        core.update(message=sub['message'],signature=sub['signature'])
        need(HX(K(unhex(core['signature'],3309)))==sub['signatureHash'],'signature hash')
        if v==2:
            core['wallets']=sub['wallets']
            need(fmt(core['wallets']).decode()==sub['walletSetJson'] and HX(K(fmt(core['wallets'])))==sub['walletSetHash'],'core wallet set')
        if v==3:
            core['resolutions']=sub['resolutions']
            need(fmt(core['resolutions']).decode()==sub['resolutionsJson'] and HX(K(fmt(core['resolutions'])))==sub['resolutionsHash'],'core resolutions')
        yield 'core.v'+str(v),dict(core),v


def pyverify(pk,msg,sig):
    try:
        MLDSA65PublicKey.from_public_bytes(pk).verify(sig,msg,context=b'')
        ok=True
    except InvalidSignature:
        ok=False
    # pqcrypto 1.0.0 and cryptography both return None on success and raise on rejection.
    try:
        need(pq.verify(pk,msg,sig,context=b'') is None, 'pqcrypto API contract')
        pq_ok=True
    except InvalidSignatureError:
        pq_ok=False
    return dict(cryptography=ok,pqcrypto=pq_ok,dilithium_py=bool(dp.verify(pk,msg,sig,ctx=b'')))


def report_checks():
    d=READ(coord('head')/'coordination-vectors.json')
    c,=[x for x in d['cases'] if x.get('signed')]
    a=d['attestation']
    need(c['id']==d['report']['case']=='A' and c['entries']==a['entries'] and c['day']==a['day']
         and c['signedWallets']==a['wallets'],'A signed fields')
    p={'v':1,'standard':'pq-agent-log-coordination-report','messageHash':HX(K(a['message'].encode())),
       'source':c['source'],'coordinations':c['expected']}
    raw=fmt(p,True)
    need(raw==d['report']['bytes'].encode() and HX(K(raw))==d['report']['keccak256'],'A report bytes')
    second=READ(coord('head')/'runs/base-sepolia.json')
    path=coord('head')/'runs/base-sepolia.report.json'
    r=READ(path)
    need(path.read_bytes().removesuffix(b'\n')==fmt(r,True), 'Base report canonical bytes')
    need(r['messageHash']==HX(K(second['attestation']['message'].encode())), 'Base report message')
    need([i['entry'] for i in r['coordinations']]==list(range(len(second['attestation']['entries']))),'report indices')
    request={}
    for row in READ(AUX/'request-vectors.json')['cases']:
        rawreq=fmt(row['payload'],True)
        need(rawreq==row['bytes'].encode() and HX(K(rawreq))==row['requestHash'],'request bytes')
        request[row['id']]={'outer_agent_id_is_string':type(row['payload']['agentId']) is str,
                            'matches_R0_hash':row['requestHash']==READ(AUX/'request-vectors.json')['cases'][0]['requestHash']}
    need([k for k,v in request.items() if not v['outer_agent_id_is_string']]==['R2'],'outer agent id control')
    return {'A_report_keccak':HX(K(raw)),'base_report_message_hash':r['messageHash'],
            'base_saved_outcomes':dict(Counter(z['outcome'] for z in r['coordinations'])),
            'request_envelopes':request}


def inventory():
    # Parse JSON objects recursively. Escaped JSON strings such as request bytes
    # are data, not additional signatures. Do not count the duplicate base tree.
    assets=[(f,'coordinations/'+f.relative_to(coord('head')).as_posix()) for f in coord('head').rglob('*.json')]
    assets+=[(f,f.relative_to(AUX).as_posix()) for f in AUX.rglob('*.json')]
    def signatures(obj,loc=''):
        if isinstance(obj,list):
            for idx,x in enumerate(obj):
                yield from signatures(x,loc+'/'+str(idx))
        if isinstance(obj,dict):
            for name,x in obj.items():
                if name=='signature' and isinstance(x,str):
                    need(re.fullmatch(r'0x(?:[0-9a-f]{2})+',x),'hex signature')
                    raw=bytes.fromhex(x[2:])
                    yield {'field':loc+'/signature','bytes':len(raw),'sha256':SHA(raw)}
                else:
                    yield from signatures(x,loc+'/'+name)
    info={name:list(signatures(READ(f))) for f,name in assets}
    need(len(info)==15,'JSON inputs')
    short=[(k,v['bytes']) for k,vs in info.items() for v in vs if v['bytes']!=3309]
    need(short==[('anchor-root-vectors.json',8)]*4,('unclassified fields',short))
    return info


def verify_all():
    pins()
    result = report_checks()
    rows = list(read_records())
    table, jobs = {}, []
    need(len(rows)==13, 'occurrences')
    for label,att,version in rows:
        pk=unhex(att['publicKey'],1952)
        sig=unhex(att['signature'],3309)
        msg=att['message'].encode('utf-8')
        rebuilt=rebuild(att,version,label.startswith('request.'))
        need(att['alg']=='ML-DSA-65',label)
        need((msg==rebuilt)==(label!='request.R1'), 'unexpected binding '+label)
        alt=next(unhex(other['signature'],3309) for _,other,_ in rows if other['signature']!=att['signature'])
        variants={'message':(msg,sig,True),'reconstructed':(rebuilt,sig,msg==rebuilt),
                  'added_LF':(msg+b'\n',sig,False),
                  'changed_signature':(msg,sig[:-1]+bytes([sig[-1]^1]),False),
                  'other_fixture_signature':(msg,alt,False)}
        table[label]=dict(version=version,entries=len(att['entries']),declared_count=json.loads(msg)['entries'],
                          canonical=msg==rebuilt,public_key_sha256=SHA(pk),message_sha256=SHA(msg),
                          signature_sha256=SHA(sig),message_bytes=len(msg),message_keccak=HX(K(msg)),
                          independent_root=HX(tree(att['entries'])),declared_root=json.loads(msg)['root'],
                          controls={})
        for kind,(value,signature,expect) in variants.items():
            outcomes=pyverify(pk,value,signature)
            need(all(v is expect for v in outcomes.values()),(label,kind,outcomes))
            table[label]['controls'][kind]=outcomes
            jobs.append([label,kind,pk.hex(),value.hex(),signature.hex(),expect])
    for name,exe in nodes().items():
        data=fmt([j[:-1] for j in jobs])
        checks=json.loads(invoke([exe,str(Path(__file__).with_name('verify-node.mjs'))],ROOT,data))
        need(len(checks)==len(jobs),'node count')
        for (tag,kind,*_,expect),check in zip(jobs,checks):
            need(check == [tag,kind,expect], (name,tag,kind,check))
            table[tag]['controls'][kind][name]=check[-1]
    result['inventory']=inventory()
    sigs=[v['sha256'] for vv in result['inventory'].values() for v in vv if v['bytes']==3309]
    need(Counter(sigs)==Counter(row['signature_sha256'] for row in table.values()),'signature inventory')
    result['distinct_signatures']=len(set(sigs))
    result['records']=table
    result['occurrences']=len(table)
    result['distinct_tuples']=len(set((t['public_key_sha256'],t['message_sha256'],t['signature_sha256']) for t in table.values()))
    result['distinct_keys']=len(set(t['public_key_sha256'] for t in table.values()))
    result['matching_envelopes']=sum(t['canonical'] for t in table.values())
    result['negative_controls_per_runtime']=3*len(table)
    return result


if __name__=='__main__':
    result=verify_all()
    output(Path(sys.argv[1])/'signatures.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('records','inventory')}))
