"""Export four standalone, public test fixtures. They do not change Minik's releases."""
import argparse
import json
from pathlib import Path
from sources import HERE, SOURCES, archive, canonical, check, dump
from reader import read_receipt
from typed import ATTEST, RECEIPT, digest, encode, signature

REASONS = {'A':'ATTESTATION_MISSING','B':None,
           'C':'ATTESTATION_DIGEST_MISMATCH','D':'ATTESTATION_INVALID_WINDOW'}


def build(folder):
    pin = SOURCES['releases'][1]
    _,doc,_ = archive(folder,pin)
    domain = doc['domain']
    v = doc['vectors'][28]
    check(v['id']=='V29','signed source')
    h = digest(encode(domain,RECEIPT,v['receipt']))
    support = json.loads((HERE/'support.json').read_bytes())
    policy = dict(independenceRequirement='attestation-required',requireFinalObservation=False,
                  trustedAttesters=support['trustedAttesters'])
    base = {k:val for k,val in v['context'].items() if k not in ('policy','now','signer')}
    base.update(policy=policy,now=support['now'])
    att = support['good']
    samples = {'A':None,'B':att,'C':{**att,'digest':'0x'+'00'*32},'D':support['emptyWindow']}
    rows = []
    for label, evidence in samples.items():
        c = base.copy()
        if evidence:
            c.update(attestation=evidence)
        allow = label=='B'
        expected = dict(digest=h, disposition='EXECUTE' if allow else 'HOLD',
                        effectiveVerdict='PASS',effectiveReasonCode='OK' if allow else 'INDEPENDENCE_REQUIRED',
                        actionAllowed=allow, countsAsIndependentQualitySignal=allow,
                        attestationCheck=dict(present=evidence is not None,valid=allow,reason=REASONS[label]))
        if allow:
            expected['attestationCheck']['attester']=support['trustedAttesters'][0]
        rows.append(dict(id=label,receipt=v['receipt'],signature=v['signature'],context=c,expected=expected,
                         consumerTrace=dict(registryCalled=allow, firstConsumption=True if allow else None,
                                            consumedEventCount=int(allow))))
    return dict(source=dict(repository=pin['repository'], commit=pin['commit'], vector='V29',
                            receipt='Unchanged public signed test receipt', license='CC0-1.0'),
                scope='Local, separate snapshots. A/B differ only by the attestation. C and D are consumer denials.',
                domain=domain,receiptType=RECEIPT,attestationType=ATTEST, vectors=rows)


def verify(data):
    domain,rows = data['domain'],data['vectors']
    check(data['receiptType']==RECEIPT and data['attestationType']==ATTEST,'types')
    check([x['id'] for x in rows]==list(REASONS),'ids')
    first = rows[0]
    check('attestation' not in first['context'] and 'signer' not in first['context'],'strict baseline')
    for x in rows:
        name = x['id']
        r,c,sig = x['receipt'],x['context'],x['signature']
        check((r,sig)==(first['receipt'],first['signature']) and
              {k:v for k,v in c.items() if k!='attestation'}==first['context'],name+' common inputs')
        out,trace=read_receipt(domain,r,c,sig,{})
        check(trace['receiptSignature']=='VALID',name+' receipt')
        if name!='A':
            att = c['attestation']
            check(signature(encode(domain,ATTEST,att['signed']),att['signature'],att['signed']['attester'])=='VALID',
                  name+' signed attestation')
        check(out['attestationCheck']['reason']==REASONS[name] and out['actionAllowed']==(name=='B'),name+' semantics')
        keys = {'digest','disposition','effectiveVerdict','effectiveReasonCode','actionAllowed',
                'countsAsIndependentQualitySignal','attestationCheck'}
        check(canonical({k:out[k] for k in keys})==canonical(x['expected']),name+' expectations')
        allow = name=='B'
        check(canonical(x['consumerTrace']) == canonical(dict(registryCalled=allow,
              firstConsumption=True if allow else None,consumedEventCount=int(allow))),name+' trace')

        print(name,out['disposition'],out['attestationCheck']['reason'] or 'trusted attestation')


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('path',type=Path,help='standalone fixture file')
    p.add_argument('--export-from',type=Path,help='directory of pinned upstream inputs')
    args=p.parse_args()
    if args.export_from:
        dump(args.path,build(args.export_from))
    verify(json.loads(args.path.read_bytes()))
