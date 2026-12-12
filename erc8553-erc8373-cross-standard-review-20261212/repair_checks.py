"""Check the repaired acceptance boundary and the unchanged parent in isolation."""
from pathlib import Path
from derive import H, enc, dump, load, req, unique
import difflib

OLD_SOURCE = 'b830c4f1cf2030c7a2a91483eb8e3dbd6219ddbdda24449693c977c47f3c3a66'
OLD_104 = 'a88968602ebfa869717d64101c036ede436672758b95d2195a13dd0872f4c72e'
BEFORE = '0484c8ad56c818130df8a699689636230473719e48c1764428884086be91b632'

def before_after(root, current, fresh, cases, expected, execute, compare, emit):
    parent_source=Path('history/parent104/model.py').read_bytes()
    req(H(parent_source)==OLD_SOURCE,'original model bytes')
    parent_lock=load('history/parent104/DERIVATION_LOCK.json')['files']
    for rows, filename in [(cases,'CASES.json'),(expected,'INDEPENDENT_EXPECTED_RESULTS.json')]:
        req(H(dump(list(rows.values())[:104]))==parent_lock[filename],filename+' original 104')
    prior=execute(root,parent_source)
    req(prior['exit']==0 and H(dump(prior))==BEFORE,'original expanded transcript')
    previous=dict(prior,rows=prior['rows'][:104],call_count=37)
    req(H(dump(previous))==OLD_104,'original 104 recorded transcript')
    req(enc(previous['rows'])==enc(fresh['rows'][:104]),'legacy regression')
    delta=compare(prior['rows'],expected)
    changed=[t for t in delta if t.startswith('cycle_')]
    req(len(changed)==len(delta)==11,'old disagreement set')
    patch=''.join(difflib.unified_diff(parent_source.decode().splitlines(True),current.decode().splitlines(True),'parent104/model.py','model.py'))
    emit('history/parent104/repair.diff',patch.encode())
    old=unique(prior['rows'])
    new=unique(fresh['rows'])
    data=[]; blocked=0; proofs=0; decisions=[]
    for n in list(cases)[104:]:
        row=cases[n]['input']
        t=row['events'][0]['time']
        req(n.startswith('cycle_') and n.endswith('_'+str(t)),n)
        res=new[n]
        req(len(res['steps'])==1,n)
        event=res['actual']['events'][0]
        trace=res['steps'][0]
        req(trace['t']==t and trace['resolution']==event['state'] and trace['binding']==event['binding'] and trace['admission']==expected[n]['expected']['recovery'],n)
        if event['state']=='authority_revoked':
            req(event['binding'] is None and not res['crypto'] and res['actual']['calls']==[] and trace['diagnostic']=='incident_unlifted',n)
            blocked+=1
        else:
            req(event['state']=='in_force' and len(res['crypto'])==1 and res['crypto'][0]['valid'] is True and trace['diagnostic'] is None,n)
            proofs+=1
        if old[n]['actual']['decision']!=res['actual']['decision']:decisions.append(n)
        data.append(dict(id=n,at=t,expected=expected[n]['expected'],old=old[n],repaired=res,old_failed_fields=delta.get(n,[])))
    req(blocked+proofs==42 and len(decisions)==10 and set(delta)-set(decisions)=={'cycle_delayed_499'},'evidence delta')
    examples=['cycle_two_'+str(t) for t in (250,260,279,280)]
    for n in examples:
        before=old[n]['actual']; after=new[n]['actual']
        req(before['events'][0]['binding']==('C' if n.endswith('_280') else 'B') and before['decision']=='ANNOUNCED' and len(old[n]['crypto'])==1,n)
        req((after['decision']=='ANNOUNCED')==n.endswith('_280'),n)
    emit('ORIGINAL_COUNTEREXAMPLE.json',dict(parent=load('DERIVATION_LOCK.json')['parent_zip_sha256'],source_sha256=OLD_SOURCE,command='python -B run.py',timeline=cases[examples[0]]['input']['bindings'],incidents=cases[examples[0]]['input']['terminal'],queries=[r for r in data if r['id'] in examples]))
    emit('RECOVERY_ACCEPTANCE_RESULTS.json',dict(parent_model_sha256=OLD_SOURCE,original_104_result_sha256=OLD_104,extended_parent_sha256=BEFORE,repaired_model_sha256=H(current),parent_exit=prior['exit'],repaired_exit=fresh['exit'],parent_calls=prior['call_count'],corrected_calls=fresh['call_count'],targeted=len(data),zero_call_revocations=blocked,active_single_valid_call=proofs,prior_wrong_results=changed,prior_wrong_selections=decisions,rows=data))
    print('Parent 104 unchanged. Targeted',len(data),'old disagreements',len(changed),'new disagreements 0. Revoked with no calls',blocked,'active single calls',proofs,flush=True)
    return prior,delta
