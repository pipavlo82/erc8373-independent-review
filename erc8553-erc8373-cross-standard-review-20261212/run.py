"""Rebuild evidence in fresh processes and compare deterministic fields byte for byte."""
import sys,os,subprocess,json,hashlib,shutil,tempfile,difflib,base64
from pathlib import Path
from derive import derive,dump,H,load,enc,req,unique
from changes import variants
from reservations import run as reserve_check
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
capture='--record' in sys.argv
def emit(n,x):
    dest=ROOT/n
    b=x if type(x)==bytes else dump(x)
    if capture:
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(b)
    else:req(b==dest.read_bytes(),n+' differs from recorded bytes')
def inventory():
    text=Path('SHA256SUMS').read_text().splitlines()
    m={r[66:]:r[:64] for r in text}
    req(len(text)==len(m) and set(m)=={p.as_posix() for p in Path('.').rglob('*') if p.is_file()}-{'SHA256SUMS'},'inventory')
    for k,v in m.items():req(H(Path(k).read_bytes())==v,k)
def identical(a,b):
    if type(a)!=type(b):return False
    if type(a)==dict:return a.keys()==b.keys() and all(identical(v,b[k]) for k,v in a.items())
    if type(a)==list:return len(a)==len(b) and all(identical(x,y) for x,y in zip(a,b))
    return a==b
def locked(prefix=''):
    for n,h in load(prefix+'DERIVATION_LOCK.json')['files'].items():
        p=Path(prefix+n)
        if n=='COMPANIONS.json':p=Path(n)
        req(H(p.read_bytes())==h,str(p))
def execute(root,source,extra=None):
    path=root/'model.py'
    path.write_bytes(source)
    p=subprocess.run([sys.executable,'-B','execute.py']+(extra or []),capture_output=True,cwd=root)
    if p.returncode:
        err=p.stderr.decode().splitlines()
        record=next((json.loads(l) for l in err if l.startswith('{"module_sha256":')),None)
        req(record and record['module_sha256']==H(source),'crash requires module provenance')
        return dict(exit=p.returncode,error=err[-1] if err else 'no stderr',rows=[],**record)
    r=json.loads(p.stdout)
    req(r['module_sha256']==H(source)==H(path.read_bytes()),'imported wrong module')
    req(r['call_count']==sum(len(x['crypto']) for x in r['rows']),'backend count')
    return dict(exit=0,**r)
def compare(actual,expected):
    obs=unique(actual)
    req(set(obs)==set(expected),'missing or extra rows')
    return {n:[k for k in sorted(set(z['actual'])|set(expected[n]['expected'])) if k not in z['actual'] or k not in expected[n]['expected'] or not identical(z['actual'][k],expected[n]['expected'][k])] for n,z in obs.items() if not identical(z['actual'],expected[n]['expected'])}
def main():
    if not capture:inventory()
    locked();locked('history/')
    expected=unique(derive());cases=unique(load('CASES.json'))
    req(dump(list(expected.values()))==Path('INDEPENDENT_EXPECTED_RESULTS.json').read_bytes(),'derive')
    req(list(cases)==list(expected) and len(expected)==146,'exact IDs')
    req(len(variants)==len(set(v[0] for v in variants)),'mutation IDs')
    original=Path('model.py').read_bytes()
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        for n in ('execute.py','CASES.json','COMPANIONS.json','verify.mjs'):shutil.copyfile(n,root/n)
        shutil.copytree('vendor',root/'vendor')
        first=execute(root,original)
        obs=unique(first['rows'])
        failures=compare(first['rows'],expected)
        req(not failures,failures)
        for n,r in obs.items():
            req(r['input_sha256']==H(enc(cases[n]['input'])),n)
        historical=unique(load('history/INDEPENDENT_EXPECTED_RESULTS.json'))
        req(identical(load('history/CASES.json'),load('CASES.json')[:103]),'prior inputs')
        req(list(compare(first['rows'][:103],historical))==['different_key0'],'old disagreement')
        req(obs['different_key0']==load('history/INITIAL_MISMATCH.json')['record'],'original row')
        print('Initial 102/103 reproduced. Legacy 104/104. Total 146/146. Calls',first['call_count'],flush=True)
        from repair_checks import before_after
        parent,prior_delta=before_after(root,original,first,cases,expected,execute,compare,emit)
        emit('INDEPENDENT_ORACLE_RESULTS.json',first)
        emit('NO_FALLBACK_EXECUTION_TRACES.json',[dict(id=n,position_checks=v['actual']['events'],calls=v['crypto'],path=v['steps']) for n,v in obs.items() if 'events' in v['actual']])
        alt=execute(root,original,['--skip'])
        delta=compare(alt['rows'],expected)
        req(set(delta)=={'early_unknown','pending_before_known'},delta)
        alt=unique(alt['rows'])
        emit('ANNOUNCEMENT_ORDERING_RESULTS.json',[dict(id=n,checkpoint=cases[n]['input']['checkpoint'],hold=v['actual'],ignore_and_continue=alt[n]['actual'],open_decision=n in delta) for n,v in obs.items() if 'events' in v['actual']])
        emit('SIGNING_STATE_BOUNDARY_RESULTS.json',dict(rows=[v for v in first['rows'] if 'steps' in cases[v['id']]['input']],sqlite=reserve_check()))
        print('Eligibility alternate changed',sorted(delta),'SQLite controls passed',flush=True)
        ledger=[];examples=[]
        for name,wid,old,new in variants:
            src=original.decode()
            req(src.count(old)==1,(name,src.count(old)))
            s=src.replace(old,new)
            patch=''.join(difflib.unified_diff(src.splitlines(True),s.splitlines(True),'model.py','model.py',n=3))
            path='diffs/'+name+'.diff'
            emit(path,patch.encode())
            res=execute(root,s.encode())
            bad={};changed={};witness=None
            if res['exit']:
                status='CRASH'
            else:
                bad=compare(res['rows'],expected)
                status='SEMANTIC_KILL' if bad else 'SURVIVOR'
                changed=unique(res['rows'])
                witness=changed[wid]['actual']
                if bad:req(wid in bad,(name,'designated control missed',list(bad)))
            b=obs[wid]['actual']
            scope='accounting_control' if name=='raise_on_missing' else 'original_probe_error' if name=='initial_unguarded_probe' else 'review_policy' if name in ('untrusted_eligibility','generation_reset','restored_index','resign') else 'model_obligation'
            ledger.append(dict(id=name,target=wid,scope=scope,source_sha256=H(original),mutant_sha256=H(s.encode()),diff=path,diff_sha256=H(patch.encode()),exit_code=res['exit'],error=res.get('error'),classification=status,expected=expected[wid]['expected'],baseline=b,mutated=witness,semantic_mismatches=bad,executed_rows=len(res['rows']),executed_module=res.get('module_sha256'),all_rows_sha256=H(enc(res['rows'])) if not res['exit'] else None,command='python -B execute.py',call_trace=changed[wid]['crypto'] if changed else None))
            examples.append(dict(id=name,case=wid,inputs='CASES.json#'+wid,expected=b,observed=witness,changed=bad.get(wid,[]),classification=status,scope=scope))
            if res['exit']:
                req(res['case']==wid,'unexpected crash location')
                ledger[-1].update(executed_rows=res['completed'],crash_case=res['case'])
            if name=='restore_reuse':ledger[-1]['scope']='review_policy'
            if name=='global_lift_regression':
                req(status=='SEMANTIC_KILL' and not res['exit'] and bad==prior_delta and identical(res['rows'],parent['rows']),'global lift regression')
                req(not b['calls'] and witness['events'][0]['binding']=='B' and witness['calls'][0]['valid'] is True,'invalid witness')
                ledger[-1].update(parent_behavior_reproduced=True,old_104_mismatches=0,targeted_mismatches=len(bad),basis='ERC-8373:207,211,241,269')
            if name=='illegal_call_same_result':req(bad[wid]==['calls'],'path-only control')
        req(original==Path('model.py').read_bytes(),'model drift')
        totals={k:sum(r['classification']==k for r in ledger) for k in ['SEMANTIC_KILL','STATIC_KILL','CRASH','SURVIVOR','EQUIVALENT','NOT_RUN']}
        print(totals,flush=True)
        req(len(ledger)==44 and totals['SEMANTIC_KILL']==42 and totals['CRASH']==2 and {r['id'] for r in ledger if r['classification']=='CRASH'}=={'initial_unguarded_probe','raise_on_missing'},'unexpected mutation change')
        emit('PHYSICAL_MUTATION_REPORT.json',dict(baseline_exit=first['exit'],summary=totals,variants=ledger))
        emit('MINIMIZED_COUNTEREXAMPLES.json',examples)
        if not capture:
            matrix=unique(load('OBLIGATION_EVIDENCE_MATRIX.json'))
            req(set(matrix)==set(expected),'matrix IDs')
            for n,row in matrix.items():
                req(row['case_sha256']==H(enc(cases[n]['input'])) and row['assertions']==list(expected[n]['expected']),n)
                req(row['designated']==[v['id'] for v in ledger if n==v['target']],n)
                req(row['mutations']==[v['id'] for v in ledger if n in v['semantic_mismatches']],n)
                req(row['observed_sha256']==H(enc(obs[n]['actual'])) and row['expected_sha256']==H(enc(expected[n]['expected'])),n)
            inventory()
            from boundary import check_boundary
            check_boundary()
            print('REPLAY_MATCH. Production HOLD.')
if __name__=='__main__':main()
