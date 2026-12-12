"""Research model for the frozen intersection. Facts entering this model are synthetic."""
import hashlib,json
def resolve(x,e):
    t=e['time']
    if e.get('unavailable') or x.get('bindingsUnavailable'):return None,None,'resolution_unavailable',None
    if not x['bindings']:return None,None,'no_binding_chain',None
    if not x['history']:return None,None,'terminal_history_unverifiable',None
    terminal=[v for v in x['terminal'] if v['at']<=t and v['authority']!='refuted']
    if any(v['authority']=='unverifiable' for v in terminal):
        return None,None,'terminal_authority_unverifiable',None
    admitted=[];held=False;rec=None;lift=-1
    # Admission uses the latest mark. Artifact resolution needs its own
    # effective mark, tied to each accepted successor and its recovery.
    admitted_lifts=[]
    for b in x['bindings']:
        if b['A']>t:continue
        if not b.get('final',True):return None,None,'anchor_not_final',rec
        if b.get('held'):held=True;continue
        prior=admitted[-1] if admitted else None
        if (b['prev']!=(prior['id'] if prior else None) or b['B']<b['A'] or
            prior and (b['A']<=prior['A'] or b['B']<prior['B']) or
            b.get('R',t+1)<=t and b['R']<b['B']):
            return None,None,'malformed_chain',rec
        if prior:
            terms=[v for v in terminal if v['at']<=b['A']]
            if any(v['type']!='incident' for v in terms):continue
            incident=max([v['at'] for v in terms]+[-1])
            if incident>lift:
                r=b.get('recovery')
                if not r or not r['route'] or not r['commit']:rec='refused_evidence';continue
                if not incident<r['at']<b['A']:rec='refused_order';continue
                if r['epoch']!=r['current'] or r['epoch']<=r['consumed']:rec='refused_epoch';continue
                if b['key']==prior['key']:rec='refused_predecessor_key';continue
                rec='admitted';lift=incident
                admitted_lifts.append((incident,b))  # b carries this recovery and activation
        admitted.append(b)
    if any(r['type']=='owner' for r in terminal):return 'authority_revoked',None,'terminal_owner',rec
    if any(r['type']!='incident' for r in terminal):return None,None,'terminal_subtype_unknown',rec
    active=[b for b in admitted if b['B']<=t]
    # ERC-8373 terminal rule 4. A later mark cannot borrow an earlier activation.
    lifted=max((mark for mark,successor in admitted_lifts if successor['B']<=t),default=-1)
    if any(v['at']>lifted for v in terminal):return 'authority_revoked',None,'incident_unlifted',rec
    if held:return None,None,'rotation_ownership_unverifiable',rec
    if not active:return 'pre_baseline',None,'before_activation',rec
    b=active[-1]
    if b.get('R',t+1)<=t:return 'authority_revoked',None,'revoked_at_anchor',rec
    return 'in_force',b,None,rec

def gate(c):
    if not c['authenticated']:return 'checkpoint_unauthenticated'
    if not c['final']:return 'checkpoint_unfinalized'
    if c['canonical']!=c['checkpoint']:return 'checkpoint_replaced'
    if not c['complete'] or not c['fromGenesis'] or c.get('firstOmitted') or not c['method']:return 'history_not_exhaustive'

def screen(e,s,c):
    a=e['statement']
    if any(a[k]!=s[k] for k in ('chainId','verifier','account')):return 'wrong_namespace'
    if e['position'][0]!=a['chainId']:return 'chain_mismatch'
    if e['contract']!=s['contract']:return 'wrong_contract'
    if e['identity']!=s['identity']:return 'wrong_identity'
    if e.get('pending'):return 'position_not_final'
    if e['position'][1]>c['through']:return 'beyond_checkpoint'

def announcement(x,verify,steps,mode='hold'):
    scope=x['scope'];cp=x['checkpoint'];events=x['events']
    block=gate(cp);records={};out=[];wins=[];unknown=[];recovery=None
    for e in events:
        pos=tuple(e['position'])
        if pos in records and records[pos]!=e:block='inconsistent_positions'
        records[pos]=e
    seen=set()
    for e in events:
        pos=tuple(e['position']);s=None;b=None;ok=False
        r=('position_conflict' if block=='inconsistent_positions' else block) or screen(e,scope,cp)
        if not r and pos in seen:r='duplicate_copy'
        seen.add(pos)
        if not r:
            s,b,r,admit=resolve(x,e)
            recovery=admit or recovery
            steps.append(dict(event=e['id'],position=pos,t=e['time'],resolution=s,diagnostic=r,binding=b and b['id'],admission=admit))
            if s=='in_force':
                if e['signature'] is None:r='companion_missing'
                else:
                    ok=verify(e,b['key'])
                    r='valid_companion' if ok else 'invalid_companion'
                    if not ok and b['prev'] is not None:
                        pass  # sole permitted binding already tried
            elif s is None:
                unknown.append(pos)
        elif r=='position_not_final':unknown.append(None)
        out.append(dict(event=e['id'],position=list(pos),binding=b and b['id'],state=s,reason=r,eligible=ok))
        if ok:wins.append(e)
    choice=min(wins,key=lambda e:tuple(e['position'][1:])) if wins else None
    reason=block or ('earliest_eligible' if choice else 'none_eligible')
    if choice and any(p is None or p[1:]<tuple(choice['position'][1:]) for p in unknown) and mode=='hold':
        choice=None;reason='OPEN_DECISION'
    return dict(events=out,decision='ANNOUNCED' if choice else 'UNANNOUNCED',selected=choice and choice['id'],key0=choice and choice['statement']['key0'],reason=reason,recovery=recovery,execution=False)

def signing(x,steps):
    local={};ledger={};tag='A';idx=gen=0;fresh=True;hint='UNANNOUNCED'
    msg='call';cache=None;retry=False;backup={};race=False;weak=None
    for op in x['steps']:
        pair=(tag,idx)
        if op=='announced':hint='ANNOUNCED'
        elif op=='snapshot':backup=(tag,idx,gen,dict(local))
        elif op in ('reserve','race'):
            if not fresh or pair in ledger:raise ValueError('precondition')
            ledger[pair]=msg;local[pair]=msg;race=op=='race'
        elif op=='cache':
            if ledger.get(pair)!=msg:raise ValueError('unreserved')
            cache=(tag,idx,msg,'fixed-response')
        elif op=='lose_bytes':cache=None
        elif op=='lose_delivery':pass
        elif op=='retry':retry=True
        elif op in ('change_fee','different_digest'):msg='replaced'
        elif op=='original':msg='call'
        elif op in ('stale','no_record','slot_unknown','slot_dropped'):fresh=False
        elif op in ('old_backup','clone','restore'):
            if op=='restore':tag,idx,gen,local=backup
            else:local={}
            weak=(tag,idx) not in local if ledger else None
            fresh=False
        elif op=='rotateB':tag,idx,gen='B',1,gen+1
        elif op=='returnA':
            tag,idx,gen='A',0,gen+1
            weak=True  # generation-only comparator
        elif op=='next_index':idx+=1
        else:raise ValueError(op)
        steps.append(dict(op=op,material=tag,index=idx,generation=gen,known=fresh,spent=len(ledger),message=msg,cached=bool(cache)))
    pair=(tag,idx)
    if not fresh:d='HOLD_STALE'
    elif race:d='ONE_RESERVATION'
    elif pair not in ledger:d='READY_TO_RESERVE'
    elif ledger[pair]!=msg:d='HOLD_CHANGED_DIGEST'
    elif retry and cache and cache[:3]==(tag,idx,msg):d='RETRANSMIT_IDENTICAL'
    else:d='HOLD_SPENT'
    return dict(announcement=hint,material=tag,index=idx,generation=gen,decision=d,spent_pairs=len(ledger),execution=False,local_only_would_allocate=weak)
