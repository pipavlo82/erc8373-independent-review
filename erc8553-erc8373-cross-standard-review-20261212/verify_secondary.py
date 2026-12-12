"""Optional, public fixtures only. Requires pyca/cryptography with ML-DSA support."""
from derive import H, load, req, unique, enc
from base64 import b64decode
from cryptography.hazmat.primitives.asymmetric.mldsa import MLDSA65PublicKey
from cryptography.hazmat.backends.openssl.backend import backend
from cryptography.exceptions import InvalidSignature
import cryptography,json

def check(name,rows):
    cases=unique(load('CASES.json'))
    bundle=load('COMPANIONS.json')
    req(list(unique(rows))==list(cases),name)
    calls=[]
    for r in rows:
        for c in r['crypto']:
            e=next(e for e in cases[r['id']]['input']['events'] if e['id']==c['event'])
            pk=b64decode(bundle['keys'][c['key']],validate=True)
            sig=b64decode(bundle['signatures'][e['signature']],validate=True)
            digest=H(enc(e['statement']))
            req(H(sig)==c['signature_sha256']==e['signature'] and H(pk)==c['public_key_sha256'] and digest==c['digest'],r['id'])
            try:
                MLDSA65PublicKey.from_public_bytes(pk).verify(sig,bytes.fromhex(digest))
                valid=True
            except InvalidSignature:
                valid=False
            req(valid is c['valid'] and c['ordinal']==len(calls)+1,r['id'])
            calls.append([r['id'],c['ordinal'],digest,H(pk),H(sig),valid])
    return dict(run=name,checked=len(calls),valid=sum(c[-1] for c in calls),invalid=sum(not c[-1] for c in calls),records_sha256=H(enc(calls)))

if __name__=='__main__':
    repaired=load('INDEPENDENT_ORACLE_RESULTS.json')['rows']
    old=repaired[:104]+[r['old'] for r in load('RECOVERY_ACCEPTANCE_RESULTS.json')['rows']]
    outputs=[check('original_extended',old),check('repair',repaired)]
    req([r['checked'] for r in outputs]==[62,51],'incorrect transcript')
    print(json.dumps(dict(cryptography=cryptography.__version__,openssl=backend.openssl_version_text(),outputs=outputs),indent=2))
