"""Replay the signed Base Sepolia example using captured historical RPC fields."""
import sys
import json
import runpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from profile_reader import derive, HX, K, TYPE, EVENTS, check_intent, payload_bytes
from replay import ROOT, HERE, PINS, SHA, READ, DUMP, need, pins, nodes, coord, invoke, output
from signatures import rebuild, pyverify, unhex

SELECTOR=TYPE('proposeCoordination((bytes32,uint64,uint64,address,bytes32,uint256,address[]),bytes,(bytes32,bytes32,bytes,bytes32,uint256,bytes))')[:4]
N=lambda h:int(h,16)


def decode_proposal(hx):
    raw=bytes.fromhex(hx[2:])
    need(raw[:4]==SELECTOR and len(raw)%32==4,'direct ABI call')
    words=[raw[j:j+32] for j in range(4,len(raw),32)]
    num=lambda j:int.from_bytes(words[j],'big')
    def offset(j):
        q,r=divmod(num(j),32)
        need(r==0 and q<len(words),'word offset')
        return q
    def address(j):
        need(words[j][:12]==bytes(12),'address')
        return HX(words[j][12:])
    def bytefield(j):
        remaining=b''.join(words[j+1:])
        need(num(j)<=len(remaining),'byte data length')
        return HX(remaining[:num(j)])
    i,p=offset(0),offset(2)
    start=i+offset(i+6)
    need(start+1+num(start)<=len(words),'participants')
    intent=dict(payloadHash=HX(words[i]),expiry=str(num(i+1)),nonce=str(num(i+2)),agentId=address(i+3),
        coordinationType=HX(words[i+4]),coordinationValue=str(num(i+5)),
        participants=[address(start+1+k) for k in range(num(start))])
    payload=dict(version=HX(words[p]),coordinationType=HX(words[p+1]),coordinationData=bytefield(p+offset(p+2)),
        conditionsHash=HX(words[p+3]),timestamp=str(num(p+4)),metadata=bytefield(p+offset(p+5)))
    return dict(intent=intent,payload=payload)


def replay(out):
    pins()
    rpc=READ(PINS/'base-sepolia-rpc.json')
    run=READ(coord('head')/'runs/base-sepolia.json')
    a=run['attestation']
    expected=READ(coord('head')/'runs/base-sepolia.report.json')
    message=rebuild(a,2,False)
    need(message==a['message'].encode() and all(pyverify(unhex(a['publicKey'],1952),message,unhex(a['signature'],3309)).values()),'signed input')
    source=dict(chain='eip155:'+str(rpc['chain_id']),coordinators=run['coordinators'],finalizedBlock=N(rpc['finalized']['number']))
    org,=run['coordinators']
    need(source['chain']=='eip155:84532' and source['finalizedBlock']>=expected['source']['finalizedBlock'],'source')
    need(len(a['entries'])==7,'seven citations')
    cited=[s.split('|')[-1] or s.split('|')[3] for s in a['entries']]
    need(set(cited)==set(rpc['comparison_receipts']) and len(set(cited))==7,'second endpoint receipt set')
    blocks,receipts=rpc['blocks'],rpc['receipts']
    txs,inputs,records={},{},{}
    for key,receipt in receipts.items():
        block=blocks[receipt['blockNumber']]
        need(receipt['transactionHash']==key and receipt['blockHash']==block['hash'] and receipt['blockNumber']==block['number'],'block join')
        need(N(block['number'])<=source['finalizedBlock'] and N(block['number'])<=expected['source']['finalizedBlock'],'heights')
        for log in receipt['logs']:
            need(log['removed'] is False and all(receipt[t]==log[t] for t in ('transactionHash','blockHash','blockNumber','transactionIndex')),'log join')
        txs[key]=dict(block=N(block['number']),transactionIndex=N(receipt['transactionIndex']),status=N(receipt['status']),
            blockTimestamp=N(block['timestamp']),logs=[dict(logIndex=N(l['logIndex']),address=l['address'],topics=l['topics'],data=l['data']) for l in receipt['logs']])
    need(all(receipts[tx]==rpc['comparison_receipts'][tx] for tx in cited),'two endpoint comparison')
    for batch in rpc['filtered_history']:
        fl=batch['filter']
        need(fl['address']==org['address'],'coordinator')
        for item in batch['logs']:
            need(item in receipts[item['transactionHash']]['logs'] and fl['address']==item['address'] and
                 item['topics'][0] in fl['topics'][0] and item['topics'][1]==fl['topics'][1] and
                 N(fl['fromBlock'])<=N(item['blockNumber'])<=N(fl['toBlock']),'filtered event')
    for tx,call in rpc['proposal_transactions'].items():
        r=receipts[tx]
        need(r['to']==call['to']==org['address'] and call['hash']==tx and N(r['status'])==1 and
             all(r[k]==call[k] for k in ('blockHash','blockNumber','transactionIndex')),'proposal transaction')
        h,=[l['topics'][1] for l in r['logs'] if l['address']==org['address'] and EVENTS.get(l['topics'][0])=='CoordinationProposed']
        pair=decode_proposal(call['input'])
        need(h not in inputs and check_intent(pair['intent'],h),'proposal struct hash')
        need(HX(K(payload_bytes(pair['payload'],org['payloadHash'])))==pair['intent']['payloadHash'],'proposal payload hash')
        inputs[h]=call['input']
        records[h]=pair
    need(len(inputs)==6,'proposals')
    evidence=dict(transactions=txs,preimages=records)
    args=a['day'],a['entries'],a['wallets'],source,evidence
    observations=derive(*args)
    rebuilt=dict(v=1,standard='pq-agent-log-coordination-report',messageHash=HX(K(message)),source=source,coordinations=observations)
    need(rebuilt!=expected,'record live finality independently')
    old_bound=dict(source,finalizedBlock=expected['source']['finalizedBlock'])
    need(dict(rebuilt,source=old_bound)==expected,'only finalizedBlock may differ')
    need((DUMP(dict(rebuilt,source=old_bound))+'\n').encode()==(coord('head')/'runs/base-sepolia.report.json').read_bytes(),'historical bytes')
    for ref in ('base','head'):
        upstream=runpy.run_path(str(coord(ref)/'check.py'))
        need(upstream['signature_ok'](a) is True and upstream['expected_message'](a)==a['message'],'Python signed fixture')
        need(upstream['evaluate'](*args)==observations,'Python replay')
        need(upstream['report'](a,source,observations).decode()==DUMP(rebuilt),'Python current report')
    for name,exe in nodes().items():
        payload=dict(source=source,evidence=dict(transactions=txs),proposalInputs=inputs)
        js=json.loads(invoke([exe,str(HERE/'base-replay.mjs')],ROOT,DUMP(payload).encode()))
        need(js['derived']==records and js['report']==DUMP(rebuilt),name+' calldata, outcomes and report')
    need(sum(x['outcome']=='confirmed' for x in observations)==6 and observations[5]['reason']=='not_executed','outcomes')
    need(all(x['payload']=={'effect':'unread','reason':'format_not_listed'} for x in observations if x['outcome']=='confirmed'),'effect')
    need(any(EVENTS.get(l['topics'][0])=='CoordinationAccepted' for l in receipts[cited[5]]['logs']),'sixth references acceptance')
    summary=dict(capture_started_utc=rpc['started_utc'],capture_finished_utc=rpc['finished_utc'],chain=source['chain'],
        finalized_observed=source['finalizedBlock'],finalized_published=old_bound['finalizedBlock'],
        source_difference='source.finalizedBlock',cited_receipts_equal_across_endpoints=len(cited),
        total_receipts=len(receipts),proposal_intents_and_payloads_recomputed=len(records),report_rows_equal=len(observations),
        unsigned_report_keccak=HX(K(DUMP(rebuilt).encode())),historical_report_keccak=HX(K(DUMP(expected).encode())),
        count_confirmed=6,refuted_entry_index=5,refuted_reason='not_executed',unread_payload_effects=6,
        signed_message_keccak=HX(K(message)),cited_transactions=cited)
    output(out/'base-current.report.json',DUMP(rebuilt)+'\n')
    output(out/'base-summary.json',summary)
    output(out/'base-proposals.json',records)
    print(DUMP({k:v for k,v in summary.items() if k!='cited_transactions'}))


if __name__=='__main__':
    replay(Path(sys.argv[1]))
