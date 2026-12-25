"""Recompute the offline two-case experiment. No wallets, RPC, network or source imports."""
from hashlib import sha256
import json
from pathlib import Path
import re
from coincurve import PublicKey
from Crypto.Hash import keccak

HERE = Path(__file__).resolve().parent
VERSIONS = ('v1','v2')
DOMAIN = 'EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)'
START = 'VerdictReceipt(bytes32 requestId,bytes32 attemptId,address targetContract,bytes32 subjectId,bytes32 deliverableHash,'
END = 'uint8 verdict,uint8 independence,uint8 reasonCode,uint64 observedAt,uint64 validUntil,address evaluator,address client,address provider,bytes32 evidenceRoot,string escalationURI,uint64 reviewDeadline)'
SCHEMAS = {'v1':START+END, 'v2':START+'bytes32 criteriaHash,'+END}
ATTEST = 'ControlAttestation(bytes32 policySha256,bytes32 receiptDigest,bytes32 subjectId,address evaluator,bool clientDoesNotControl,bool providerDoesNotControl,uint64 validFrom,uint64 validUntil)'
FIXED_POLICY = 'dcec67a9a0d93b06a5e632bb3ef17ec2f78c46e3a30ccf82b6b66695869c99c2'

def require(test, msg):
    if not test:
        raise ValueError(msg)

def unique(pairs):
    require(len(dict(pairs)) == len(pairs), 'duplicate JSON key')
    return dict(pairs)

def read_json(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique)

def compact(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,
                      allow_nan=False).encode('ascii')

def h(obj):
    return sha256(compact(obj)).hexdigest()

def k(data):
    return keccak.new(digest_bits=256, data=data).digest()

def raw(x,n):
    require(isinstance(x,str) and re.fullmatch('0x[0-9A-Fa-f]{%d}'%(2*n),x),
            'invalid hex value')
    return bytes.fromhex(x[2:])

def word(kind,value):
    if kind=='address':
        return raw(value,20).rjust(32,b'\0')
    if kind=='bytes32':
        return raw(value,32)
    if kind=='string':
        require(type(value) is str, 'invalid string')
        return k(value.encode('utf-8'))
    if kind=='bool':
        require(type(value) is bool, 'invalid bool')
        return int(value).to_bytes(32,'big')
    require(kind in ('uint8','uint64','uint256') and type(value) is int
            and 0<=value<1<<int(kind[4:]), 'invalid uint')
    return value.to_bytes(32,'big')

def struct(schema,m):
    fields=[pair.split(' ') for pair in schema.split('(',1)[1][:-1].split(',')]
    require(set(m)=={name for _,name in fields},'unexpected or missing signed field')
    return k(k(schema.encode('ascii')) + b''.join(word(t,m[n]) for t,n in fields))

def typed(schema,domain,m):
    return k(b'\x19\x01'+struct(DOMAIN,domain)+struct(schema,m))

def digest(version,domain,m):
    return typed(SCHEMAS[version],domain,m)

def signature_ok(dg,sig,address):
    """EOA fixtures only. Verify against the expected address using libsecp256k1."""
    try:
        b=raw(sig,65)
        if b[64] not in (27,28):
            return False
        from coincurve.ecdsa import deserialize_compact, cdata_to_der
        compact_sig=deserialize_compact(b[:64])
        pub=PublicKey.from_signature_and_message(b[:64]+bytes([b[64]-27]),dg,hasher=None)
        return (k(pub.format(compressed=False)[1:])[-20:]==raw(address,20)
                and pub.verify(cdata_to_der(compact_sig),dg,hasher=None))
    except (TypeError,ValueError):
        return False

def distinct(m):
    e=raw(m['evaluator'],20)
    return e not in (bytes(20),raw(m['client'],20),raw(m['provider'],20))

def judge(v,p,envelope,attestation):
    """A strict consumer check on fixed synthetic inputs, with no payment decision."""
    m=envelope['message']
    dg=digest(v,p['domain'],m)
    good=signature_ok(dg,envelope['signature'],m['evaluator'])
    t=p['now']
    record=dict(receipt_digest='0x'+dg.hex(),signature_valid=good,
                policy_sha256=h(p),evaluation_time=t,address_distinct=distinct(m),
                signed_receipt_sha256=h([SCHEMAS[v],p['domain'],envelope]),
                attester_signature_valid=None)
    def done(why):
        return {**record,'result':'SATISFIED' if why=='ATTESTED' else 'NOT_ESTABLISHED',
                'reason':why}
    if not good: return done('RECEIPT_SIGNATURE')
    if any(m[n]!=val for n,val in p['binding'].items()): return done('BINDING')
    if v=='v2' and m['criteriaHash']!=p['v2CriteriaHash']: return done('BINDING')
    if m['verdict']!=1 or m['reasonCode']!=1 or int(m['evidenceRoot'],16)==0:
        return done('NOT_FIXED_PASS')
    if not m['observedAt']<=t<m['validUntil']: return done('RECEIPT_WINDOW')
    if not distinct(m) or m['independence']!=2: return done('DISCLOSURE')
    if attestation is None: return done('NO_ATTESTATION')
    a=attestation['message']
    ad=typed(ATTEST,p['confirmationDomain'],a)
    root=p['trustedAttester']
    record['attester_signature_valid']=signature_ok(ad,attestation['signature'],root)
    if not record['attester_signature_valid'] or root.lower() in {
            m[n].lower() for n in ('client','provider','evaluator')}:
        return done('ATTESTER')
    if a['policySha256']!='0x'+h(p): return done('POLICY')
    if a['receiptDigest']!='0x'+dg.hex(): return done('RECEIPT')
    if a['subjectId']!=m['subjectId']: return done('SUBJECT')
    if a['evaluator']!=m['evaluator']: return done('EVALUATOR')
    if not a['validFrom']<=t<a['validUntil']: return done('ATTESTATION_WINDOW')
    if not (a['clientDoesNotControl'] and a['providerDoesNotControl']):
        return done('CONTROL_CLAIM')
    return done('ATTESTED')

def scan():
    p=read_json(HERE/'policy.json')
    require(h(p)==FIXED_POLICY,'policy changed')
    result={'policy':p['id'],'evaluator':p['binding']['evaluator'],
            'trusted_attester':p['trustedAttester'],'pairs':{}}
    for v in VERSIONS:
        f=read_json(HERE/(v+'.json'))
        s=f['receipt']
        a=judge(v,p,s,None)
        b=judge(v,p,s,f['confirmation'])
        require(a['signature_valid'] and b['signature_valid'] and
                a['signed_receipt_sha256']==b['signed_receipt_sha256'] and
                a['policy_sha256']==b['policy_sha256'] and
                a['reason']=='NO_ATTESTATION' and b['reason']=='ATTESTED',v+' pair changed')
        controls={}
        for name,data in sorted(f['controls'].items()):
            if 'verdict' in data['message']:
                row=judge(v,p,data,f['confirmation'])
            else:
                row=judge(v,p,s,data)
            require(row['signature_valid'] and row['result']=='NOT_ESTABLISHED',
                    v+' '+name+' control failed')
            controls[name]=row['reason']
        result['pairs'][v]={'type_hash':'0x'+k(SCHEMAS[v].encode()).hex(),
                            'A':a,'B':b,'signed_controls':controls}
    return result

if __name__=='__main__':
    print(json.dumps(scan(),indent=2,sort_keys=True))
