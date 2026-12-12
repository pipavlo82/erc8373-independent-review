"""Explicit decisions by inspection of the two pinned texts. No candidate imports.
The short forms below are literal predictions, not a second transition engine.
Event result = state, governing binding, diagnostic, requested verifier key and result.
"""
import json,sys,hashlib,base64
from pathlib import Path
def req(x,t):
    if not x:raise ValueError(t)
def load(n):return json.loads(Path(n).read_bytes())
def enc(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def H(b):return hashlib.sha256(b).hexdigest()
def dump(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def unique(rows):
    m={x['id']:x for x in rows}
    req(len(rows)==len(m),'duplicate id')
    return m
def derive():
    cases=unique(load('CASES.json'))
    keys=load('COMPANIONS.json')['keys']
    rows={}
    # Explicit selectors use the event ID rather than the order supplied by a read.
    def put(names,answers,winner=None,why='none_eligible',admit=None):
        for n in names.split():
            req(n not in rows,n)
            events=cases[n]['input']['events']
            req(len(answers)==len(events),n)
            obs=[];calls=[]
            for e,v in zip(events,answers):
                state,binding,key,result,reason=v
                trace=dict(event=e['id'],position=e['position'],binding=binding,state=state,reason=reason,eligible=result is True)
                obs.append(trace)
                if key:
                    calls.append(dict(event=e['id'],key=key,public_key_sha256=H(base64.b64decode(keys[key])),valid=result))
            chosen=next((e for e in events if e['id']==winner),None)
            rows[n]=dict(events=obs,calls=calls,decision='ANNOUNCED' if winner else 'UNANNOUNCED',selected=winner,key0=chosen['statement']['key0'] if chosen else None,reason=why if not winner else 'earliest_eligible',recovery=admit,execution=False)
    def valid(key='A',binding=None):return ('in_force',binding or key,key,True,'valid_companion')
    def unknown(s):return (None,None,None,None,s)
    def revoked(s):return ('authority_revoked',None,None,None,s)
    yes=valid();bad=('in_force','A','A',False,'invalid_companion')
    hold=unknown('rotation_ownership_unverifiable')
    off=revoked('incident_unlifted')
    term=revoked('terminal_owner')
    uncertain=unknown('terminal_authority_unverifiable')
    missing=unknown('resolution_unavailable')
    later=valid('B')
    put('valid before_R terminal_future refuted_terminal future_malformed before_rotation history_only reorg_rebound new_owner_history classical_incident_refuted',[yes],'p')
    put('invalid wrong_key altered_body',[bad])
    put('missing classical',[('in_force','A',None,None,'companion_missing')])
    put('pre',[('pre_baseline',None,None,None,'before_activation')])
    put('revoked revocation_gap revoked_successor',[revoked('revoked_at_anchor')])
    put('owner owner_before_held',[term])
    put('incident terminal_equal same_time_terminal_later_log classical_incident_accepted',[off])
    put('held unverified_callpath',[hold])
    put('unverified_terminal unknown_before_owner',[uncertain])
    put('unknown_terminal',[unknown('terminal_subtype_unknown')])
    put('terminal_history',[unknown('terminal_history_unverifiable')])
    put('pending_anchor',[unknown('anchor_not_final')])
    put('pending_position',[unknown('position_not_final')])
    put('bad_chain backdated R_lt_B',[unknown('malformed_chain')])
    put('old_key old_key_invalid',[('in_force','B','B',False,'invalid_companion')])
    put('rotation_boundary',[later],'p')
    put('recovery_wait',[off],admit='admitted')
    put('recovery_active',[valid('C')],'p',admit='admitted')
    put('after_recovery',[valid('D')],'p',admit='admitted')
    put('post_lift_incident',[off],admit='admitted')
    put('same_material',[off],admit='refused_predecessor_key')
    put('reused_epoch',[off],admit='refused_epoch')
    put('late_recovery',[off],admit='refused_order')
    put('old_material_return',[valid('A','C')],'p',admit='admitted')
    put('missing_resolution',[missing])
    put('no_key',[unknown('no_binding_chain')])
    foreign=unknown('chain_mismatch')
    put('other_chain',[foreign])
    put('other_chain_named wrong_name namespace_verifier namespace_account',[unknown('wrong_namespace')])
    put('foreign_before_local',[foreign,yes],'p')
    put('contract',[unknown('wrong_contract')])
    put('identity',[unknown('wrong_identity')])
    put('blocks transactions logs',[yes,yes],'p')
    put('duplicated',[yes,unknown('duplicate_copy')],'p')
    put('position_conflict',[unknown('position_conflict')]*2,why='inconsistent_positions')
    for name,reason in [('omitted','history_not_exhaustive'),('partial','history_not_exhaustive'),('late_start','history_not_exhaustive'),('bare_rpc','checkpoint_unauthenticated'),('unfinalized','checkpoint_unfinalized'),('reorg','checkpoint_replaced'),('history_complete_no_method','history_not_exhaustive')]:
        put(name,[unknown(reason)],why=reason)
    put('empty',[])
    put('invalid_then_good',[bad,yes],'q')
    put('early_unknown',[missing,later],why='OPEN_DECISION')
    put('early_good_late_unknown',[yes,missing],'p')
    put('held_then_later',[hold,hold])
    put('recover_pair',[valid('C'),off],'q',admit='admitted')
    put('different_key0',[('in_force','B','B',False,'invalid_companion'),later],'q')
    put('different_key0_before',[yes,later],'p')
    put('pending_before_known',[unknown('position_not_final'),yes],why='OPEN_DECISION')
    put('anchor_after_checkpoint',[unknown('beyond_checkpoint')])
    def sign(names,reason,logical='A',index=0,gen=0,counts=1,observed=False,alloc=None):
        for name in names.split():
            n='sign_'+name
            req(n not in rows,n)
            rows[n]=dict(announcement='ANNOUNCED' if observed else 'UNANNOUNCED',material=logical,index=index,generation=gen,decision=reason,spent_pairs=counts,execution=False,local_only_would_allocate=alloc)
    sign('absent_spent lost_response','HOLD_SPENT')
    sign('rollback restore_backup clone rollback_after_aba','HOLD_STALE',alloc=True)
    sign('concurrent','ONE_RESERVATION')
    sign('interrupted old_same_bytes after_refusal','RETRANSMIT_IDENTICAL')
    sign('fee_replacement double_request','HOLD_CHANGED_DIGEST')
    sign('aba','HOLD_SPENT',gen=2,alloc=True)
    sign('fresh_recovery','READY_TO_RESERVE','B',1,1)
    sign('fresh_start','READY_TO_RESERVE',counts=0)
    sign('fresh_announced','READY_TO_RESERVE',counts=0,observed=True)
    sign('old_generation','HOLD_STALE','B',1,1)
    sign('unknown_state unknown_restored stale_slot reorg_slot','HOLD_STALE',counts=0)
    sign('unknown_announced','HOLD_STALE',counts=0,observed=True)
    sign('shared_fresh_index','READY_TO_RESERVE',index=1)
    sign('lost_freshness','HOLD_STALE')
    sign('rollback_different','HOLD_STALE',alloc=True)
    from recovery_cases import points,make_cases
    inputs=list(cases.values())
    req(enc(inputs[104:])==enc(make_cases(inputs[:104])),'cycle inputs')
    for tag,_,_,_,governing,admission in points():
        if governing=='-':
            put(tag,[off],admit=admission)
        else:
            put(tag,[valid(governing)],'p',admit=admission)
    req(rows.keys()==cases.keys(),rows.keys()^cases.keys())
    # Ambiguity labels select a local policy. No normative binary result is asserted for either open row.
    return [dict(id=n,expected=rows[n]) for n in cases]
if __name__=='__main__':
    b=dump(derive())
    if '--freeze' in sys.argv:
        with open('INDEPENDENT_EXPECTED_RESULTS.json','xb') as f:f.write(b)
    else:req(b==Path('INDEPENDENT_EXPECTED_RESULTS.json').read_bytes(),'expectation drift')
    print('independent table',len(derive()),H(b))
