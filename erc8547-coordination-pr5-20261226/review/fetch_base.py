"""Optional public read-only fetch. The offline replay does not invoke this program."""
import datetime
import json
import sys
import time
import urllib.request
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from profile_reader import FIXTURES, EVENTS, read

RPC='https://base-sepolia.gateway.tenderly.co'
SECOND='https://sepolia.base.org'
CHAIN=84532
ONLY={'eth_chainId','eth_getBlockByNumber','eth_getTransactionReceipt','eth_getLogs','eth_getTransactionByHash'}
CLOCK=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')
REQUESTS=0


def rpc(method,*params,endpoint=RPC):
    global REQUESTS
    if method not in ONLY:
        raise ValueError('read-only')
    REQUESTS+=1
    req=urllib.request.Request(endpoint,data=json.dumps(dict(jsonrpc='2.0',id=1,method=method,params=params)).encode(),
              headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'IndependentReview/1.0'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req,timeout=16) as reply:
                body=json.load(reply)
            if body.get('error') or body.get('result') is None:
                raise ValueError(str(body.get('error','no data'))[:240])
            return body['result']
        except (OSError,ValueError) as exc:
            if attempt==2:
                raise
            time.sleep(1.5*(attempt+1))


def keep(d,keys):
    return {k:d[k] for k in keys.split()}


def collect():
    start=CLOCK()
    run=read(FIXTURES/'runs/base-sepolia.json')
    att=run['attestation']
    agent=run['coordinators'][0]['address']
    if agent!='0xc5e3f06abc4fd34cc39d42b62064aa159cb4e8b5' or len(att['entries'])!=7:
        raise ValueError('unexpected sample')
    chain=int(rpc('eth_chainId'),16)
    if chain!=CHAIN:
        raise ValueError('wrong network')
    blockkeys='number hash timestamp'
    final=keep(rpc('eth_getBlockByNumber','finalized',False),blockkeys)
    blocks,receipts,proposals,queries={},{},{},[]
    topics={v:k for k,v in EVENTS.items()}
    logkeys='address topics data logIndex transactionHash blockHash blockNumber transactionIndex removed'
    def take(tx):
        if tx not in receipts:
            raw=rpc('eth_getTransactionReceipt',tx)
            height=raw['blockNumber']
            item=keep(raw,'transactionHash transactionIndex blockHash blockNumber status to')
            item['logs']=[keep(l,logkeys) for l in raw['logs']]
            receipts[tx]=item
            if height not in blocks:
                blocks[height]=keep(rpc('eth_getBlockByNumber',height,False),blockkeys)
        return receipts[tx]
    for entry in att['entries']:
        fields=entry.split('|')
        tx=fields[-1] or fields[3]
        receipt=take(tx)
        if not any(log['topics'][:2]==[topics['CoordinationExecuted'],fields[5]] and log['address']==agent for log in receipt['logs']):
            continue
        # Query 200-block ranges only. Stop upon reaching the corresponding proposal.
        last=int(receipt['blockNumber'],16)
        found=False
        for j in range(12):
            end=last-j*200
            query={'address':agent,'topics':[[topics['CoordinationProposed'],topics['CoordinationAccepted']],fields[5]],
                   'fromBlock':hex(end-199),'toBlock':hex(end)}
            history=rpc('eth_getLogs',query)
            queries.append({'filter':query,'logs':[keep(l,logkeys) for l in history]})
            for log in history:
                txid=log['transactionHash']
                take(txid)
                if log['topics'][0]==topics['CoordinationProposed']:
                    obj=rpc('eth_getTransactionByHash',txid)
                    proposals[txid]=keep(obj,'hash blockHash blockNumber transactionIndex to input')
                    found=True
            if found:
                break
        if not found:
            raise ValueError('archives did not return proposal')
    # The official endpoint can return receipts while old full blocks are pruned.
    if int(rpc('eth_chainId',endpoint=SECOND),16)!=chain:
        raise ValueError('second source network')
    cross={}
    for entry in att['entries']:
        tx=entry.split('|')[-1] or entry.split('|')[3]
        reread=rpc('eth_getTransactionReceipt',tx,endpoint=SECOND)
        ref=keep(reread,'transactionHash transactionIndex blockHash blockNumber status to')
        ref['logs']=[keep(l,logkeys) for l in reread['logs']]
        cross[tx]=ref
    end=CLOCK()
    return dict(endpoint=RPC,chain_id=chain,started_utc=start,finished_utc=end,finalized=final,method_count=REQUESTS,
                comparison_endpoint=SECOND,comparison_receipts=cross,blocks=blocks,receipts=receipts,proposal_transactions=proposals,filtered_history=queries)


if __name__=='__main__':
    dest=Path(sys.argv[1])
    if dest.exists():
        raise FileExistsError('use a fresh output path')
    obj=collect()
    with dest.open('xb') as f:
        f.write((json.dumps(obj,sort_keys=True,indent=2)+'\n').encode())
    print(obj['started_utc'],obj['finished_utc'],obj['method_count'],len(obj['receipts']),len(obj['proposal_transactions']),len(obj['filtered_history']))
