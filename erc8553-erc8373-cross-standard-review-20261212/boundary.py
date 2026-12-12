"""Independent invariants over the observed transcript. No resolver import."""
from derive import *
import base64
from collections import Counter
def check_boundary():
    cases=unique(load('CASES.json'))
    res=load('INDEPENDENT_ORACLE_RESULTS.json')
    seen=unique(res['rows'])
    need= req
    need(set(cases)==set(seen),'case ID mismatch')
    all_calls=[];counts=Counter()
    for name,ob in seen.items():
        x=cases[name]['input'];a=ob['actual']
        need(a['execution'] is False,name)
        if 'events' not in x:
            need(a['decision'] in ('ONE_RESERVATION','READY_TO_RESERVE','RETRANSMIT_IDENTICAL') or a['decision'].startswith('HOLD_'),name)
            continue
        need(len(a['events'])==len(x['events']),name)
        winning=[]
        for src,t in zip(x['events'],a['events']):
            need(t['event']==src['id'] and src['position']==t['position'],name)
            if t['state']=='in_force' and src['signature'] is not None:
                binding=next(b for b in x['bindings'] if b['id']==t['binding'])
                winning.append((src['id'],binding['key'],t['eligible']))
            else:
                need(not t['eligible'],name)
                counts['forbidden_or_absent']+=1
            if t['state']!='in_force':need(t['binding'] is None,name)
            if t['eligible']:need(src['position'][0]==x['scope']['chainId']==src['statement']['chainId'],name)
        observed=[(e['event'],e['key'],e['valid']) for e in ob['crypto']]
        need(winning==observed,(name,'call path'))
        all_calls.extend(ob['crypto'])
        if a['selected']:
            good=[i for i in a['events'] if i['eligible']]
            need(a['selected']==min(good,key=lambda r:r['position'][1:])['event'],name)
        counts[a['decision']]+=1
    need([c['ordinal'] for c in all_calls]==list(range(1,1+res['call_count'])),'unique verifier call IDs')
    for n,m in [('sign_fresh_start','sign_fresh_announced'),('sign_unknown_state','sign_unknown_announced')]:
        need(seen[n]['actual']['decision']==seen[m]['actual']['decision'],'independence')
    need(seen['sign_absent_spent']['actual']['decision']=='HOLD_SPENT','absence')
    src=load('SOURCE_PINS.json')
    for k,p in src['PRs'].items():
        b=Path('sources/erc-'+('8553' if k=='2347' else '8373')+'.md').read_bytes()
        need(H(b)==p['sha256'] and hashlib.sha1(b'blob '+str(len(b)).encode()+bytes(1)+b).hexdigest()==p['blob'],k)
    creds=load('COMPANIONS.json')
    need(set(creds)=={'keys','signatures'} and all(len(base64.b64decode(k,validate=True))==1952 for k in creds['keys'].values()),'public keys only')
    for h,b in creds['signatures'].items():
        sig=base64.b64decode(b,validate=True)
        need(len(sig)==3309 and h==H(sig),'detached signature')
    x=load('PHYSICAL_MUTATION_REPORT.json')['variants']
    unique(x)
    need(all(i['mutant_sha256']==i['executed_module'] for i in x),'loaded mutant')
    need(len(set(i['mutant_sha256'] for i in x))==len(x),'distinct sources')
    print('Independent trace checks',dict(counts),'invocations',len(all_calls),'true',sum(c['valid'] for c in all_calls))
if __name__=='__main__':check_boundary()
