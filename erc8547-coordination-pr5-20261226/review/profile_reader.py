"""Offline profile reader for the pinned ERC-8547/8001 fixture domain only.

The function derive() receives no scenario ID or expected outcome. Event types and
struct layouts follow ERC-8001. Decision order is section 3 of the coordination
profile. Inputs are already decoded transactions and logs as in the pinned corpus.
No upstream checker is imported or executed in this program.
"""
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter
import re
import json
import hashlib
import sys
from Crypto.Hash import keccak

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT/'pins/head/assets/eip-8547/coordinations'
K = lambda b: keccak.new(digest_bits=256,data=b).digest()
TYPE = lambda s: K(s.encode('ascii'))
HX = lambda b:'0x'+b.hex()
UINT = lambda n:n.to_bytes(32,'big')
A = r'0x[0-9a-f]{40}'
H = r'0x[0-9a-f]{64}'
MASK = 2**160
INTENT = TYPE('AgentIntent(bytes32 payloadHash,uint64 expiry,uint64 nonce,address agentId,bytes32 coordinationType,uint256 coordinationValue,address[] participants)')
PAYLOAD = TYPE('CoordinationPayload(bytes32 version,bytes32 coordinationType,bytes coordinationData,bytes32 conditionsHash,uint256 timestamp,bytes metadata)')
EVENTS = {HX(TYPE(name+'('+args+')')):name for name,args in [
    ('CoordinationProposed','bytes32,address,bytes32,uint256,uint256'),
    ('CoordinationAccepted','bytes32,address,bytes32,uint256,uint256'),
    ('CoordinationExecuted','bytes32,address,bool,uint256,bytes'),
    ('Transfer','address,address,uint256')]}


def binary(s,pattern):
    if type(s) is not str or not re.fullmatch(pattern,s):
        raise ValueError('non-canonical field')
    return bytes.fromhex(s[2:])


def natural(s,bits):
    if type(s) is not str or not re.fullmatch('0|[1-9][0-9]*',s) or int(s)>=2**bits:
        raise ValueError('non-canonical integer')
    return UINT(int(s))


def check_intent(i,h):
    if type(i) is not dict:
        return False
    try:
        parts=i['participants']
        if not isinstance(parts,list):
            return False
        addresses=b''.join(binary(a,A).rjust(32,b'\0') for a in parts)
        fields=[INTENT,binary(i['payloadHash'],H),natural(i['expiry'],64),natural(i['nonce'],64),
                binary(i['agentId'],A).rjust(32,b'\0'),binary(i['coordinationType'],H),
                natural(i['coordinationValue'],256),K(addresses)]
        return HX(K(b''.join(fields)))==h
    except (ValueError,KeyError,TypeError):
        return False


def payload_bytes(p,mode):
    data,meta=(binary(p[k],r'0x(?:[0-9a-f]{2})*') for k in ['coordinationData','metadata'])
    start=binary(p['version'],H)+binary(p['coordinationType'],H)
    rest=binary(p['conditionsHash'],H)+natural(p['timestamp'],256)
    if mode=='abi':
        # Six arguments. The two dynamic values start after the head.
        segment=lambda v:UINT(len(v))+v+bytes((-len(v))%32)
        first=segment(data)
        return start+UINT(6*32)+rest+UINT(6*32+len(first))+first+segment(meta)
    if mode in ('abi-hashed','eip712'):
        return (PAYLOAD if mode=='eip712' else b'')+start+K(data)+rest+K(meta)
    raise ValueError('unsupported form')


def decode(records,org,h):
    item=records.get(h)
    if not isinstance(item,dict) or not check_intent(item.get('intent'),h):
        return None,None,None,'intent_not_available'
    i=item['intent']
    p=item.get('payload')
    try:
        if HX(K(payload_bytes(p,org.get('payloadHash'))))!=i['payloadHash']:
            raise ValueError('payload binding')
    except (ValueError,KeyError,TypeError):
        return i,None,None,'payload_not_available'
    if (p['coordinationType'],p['version'],'payment.v1') not in {
            (f['coordinationType'],f['version'],f['reader']) for f in org['formats']}:
        return i,p,None,'format_not_listed'
    wire=bytes.fromhex(p['coordinationData'][2:])
    if len(wire)==96:
        token,to,amount=[int.from_bytes(wire[j:j+32],'big') for j in (0,32,64)]
        if max(token,to)<MASK and amount:
            return i,p,(token,int(i['agentId'],16),to,amount),None
    return i,p,None,'undecodable'


def parse(day,raw):
    at,kind,chain,first,org,h,end=raw.split('|')
    if not at.endswith('Z') or datetime.fromisoformat(at).date().isoformat()!=day:
        raise ValueError('time')
    if not (kind=='erc8001' and re.fullmatch('eip155:[0-9]+',chain) and re.fullmatch(A,org) and re.fullmatch(H,h)):
        raise ValueError('identity')
    if end and first and not re.fullmatch(A,first):
        raise ValueError('token')
    if not re.fullmatch(H,end or first):
        raise ValueError('transaction')
    return chain,end or first,org,h


def derive(day,entries,wallets,source,evidence):
    orgs={c['address']:c for c in source['coordinators']}
    transactions=evidence['transactions']
    # Sort a single journal across the fixture before applying any entry rule.
    journal=[]
    for key,t in transactions.items():
        for event in t['logs']:
            topics=event['topics']
            pos=(t['block'],t['transactionIndex'],event['logIndex'])
            journal.append((pos,key,EVENTS.get(topics[0]),event['address'],topics[1],int(topics[2],16),event['data']))
    journal.sort(key=lambda row:row[0])

    def decision(chain,tx,org,h):
        def verdict(why):
            state='refuted' if why in {'reverted','block_outside_day','not_executed','execution_failed','not_a_party','expired'} else 'unknown'
            return dict(outcome=state,reason=why)
        for ok,why in [(wallets is not None,'no_signed_wallet_set'),(chain==source['chain'],'chain_not_read'),
                       (org in orgs,'coordinator_not_recognised'),(tx in transactions,'transaction_not_found')]:
            if not ok:
                return verdict(why)
        trx=transactions[tx]
        ts=trx['blockTimestamp']
        if trx['block']>source['finalizedBlock']:
            return verdict('not_final')
        if not trx['status']:
            return verdict('reverted')
        if datetime.fromtimestamp(ts,timezone.utc).date().isoformat()!=day:
            return verdict('block_outside_day')
        executions=[ev for ev in journal if ev[1]==tx and ev[2]=='CoordinationExecuted' and ev[3] in orgs]
        if not any(ev[3:5]==(org,h) for ev in executions):
            return verdict('not_executed')
        successful=[ev for ev in executions if int(ev[6][2:66],16)==1]
        pos=next((ev[0] for ev in successful if ev[3:5]==(org,h)),None)
        if pos is None:
            return verdict('execution_failed')
        records=evidence['preimages']
        i,p,pay,reason=decode(records,orgs[org],h)
        if not i:
            return verdict(reason)
        if not set(wallets).intersection(i['participants']):
            return verdict('not_a_party')
        if ts>=int(i['expiry']):
            return verdict('expired')
        accepted={actor for where,_,kind,o,ih,actor,_ in journal
                  if where<pos and (o,ih)==(org,h) and
                  (kind=='CoordinationAccepted' or (kind=='CoordinationProposed' and actor==int(i['agentId'],16)))}
        if any(int(a,16) not in accepted for a in i['participants']):
            return verdict('acceptance_not_found')
        confirmed=dict(outcome='confirmed',role='proposer' if i['agentId'] in wallets else 'participant',
                       participants=i['participants'])
        if p:
            confirmed['conditionsHash']=p['conditionsHash']
        if reason:
            confirmed['payload']=dict(effect='unread',reason=reason)
            if reason=='undecodable':
                confirmed['payload']['reader']='payment.v1'
            return confirmed
        transfers=[(int(token,16),int(payer,16),to,int(amount,16)) for _,tid,kind,token,payer,to,amount in journal
                   if tid==tx and kind=='Transfer']
        requirements=[decode(records,orgs[e[3]],e[4])[2] for e in successful]
        n=transfers.count(pay)
        effect='not_observed' if n==0 else ('observed' if None not in requirements and n==requirements.count(pay) else 'ambiguous')
        confirmed['payload']=dict(reader='payment.v1',effect=effect)
        return confirmed

    answer=[]
    seen={}
    for index,raw in enumerate(entries):
        if raw.split('|')[1:2]!=['erc8001']:
            continue
        try:
            arg=parse(day,raw)
        except ValueError:
            answer.append(dict(entry=index,outcome='malformed'))
            continue
        line=dict(entry=index,**decision(*arg))
        first=seen.setdefault(arg[1:],index)
        if first!=index:
            line['sameAs']=first
        answer.append(line)
    return answer


def read(file):
    return json.loads(file.read_bytes())


def digest(obj):
    return hashlib.sha256(json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def assess(out):
    cases=read(FIXTURES/'coordination-vectors.json')['cases']
    byid={c['id']:c for c in cases}
    def model(c,change=None):
        ev=c['evidence'].copy()
        ev['preimages']=ev['preimages'].copy()
        if change:
            key,omit,val=change
            if omit:
                del ev['preimages'][key]
            else:
                ev['preimages'][key]=val
        return derive(c['day'],c['entries'],c['signedWallets'],c['source'],ev)
    clean={cid:model(c) for cid,c in byid.items()}
    for cid,reading in clean.items():
        if reading!=byid[cid]['expected']:
            raise ValueError((cid,reading,byid[cid]['expected']))
    rep=read(Path(__file__).with_name('replacements.json'))
    options=rep['non_object']+[rep['empty_object'],None]
    integrity=read(out/'matrix.json')
    counts=Counter()
    for row in integrity['runs']:
        cid,key,i=row['case'],row['key'],row['variant']
        actual=model(byid[cid],(key,i==17,options[i]))
        if not (digest(actual)==row['head']==row['js'] and actual==integrity['responses'][row['head']]):
            raise ValueError((cid,key,i,actual))
        counts['omitted_key' if i==17 else 'empty_object' if i==16 else 'primary']+=1
    for row in read(out/'absence-controls.json'):
        for variant in read(out/'composition.json')['substitutions']:
            actual=model(byid[row['case']],(row['key'],False,variant))
            if actual!=row['absent']:
                raise ValueError((row['case'],variant))
            counts['post_hoc']+=1
    if counts!={'primary':1056,'post_hoc':1056,'empty_object':66,'omitted_key':66} or len(clean)!=65:
        raise ValueError('trial coverage')
    counts['original_cases']=len(clean)
    counts['original_rows']=sum(len(i) for i in clean.values())
    summary=dict(agreements=dict(counts),original_outcomes=dict(Counter(y['outcome'] for x in clean.values() for y in x)))
    (out/'profile-reader.json').write_bytes((json.dumps(dict(summary,readings=clean),indent=2,sort_keys=True)+'\n').encode())
    print(json.dumps(summary))


if __name__=='__main__':
    assess(Path(sys.argv[1]))
