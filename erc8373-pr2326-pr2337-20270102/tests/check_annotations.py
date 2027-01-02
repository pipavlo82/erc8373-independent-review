from run_tests import *
from copy import deepcopy
import importlib.util
def data(k):return root/'inputs'/k/'assets/erc-8373'
def strict(d):
    keys=dict(d)
    assert len(keys)==len(d),'duplicate key'
    return keys
def read(k,kind):
    return json.loads((data(k)/('pq-key-binding-'+kind+'-vectors.json')).read_bytes(),object_pairs_hook=strict)
def canon(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
oracle=data('master')/'cutoff_enforce.py'
assert all((data(key)/oracle.name).read_bytes()==oracle.read_bytes() for key in ['p2326','m2337','joint'])
spec=importlib.util.spec_from_file_location('ce',oracle)
ce=importlib.util.module_from_spec(spec)
spec.loader.exec_module(ce)
def decide(fx,row,profile=None):
    c=deepcopy(row)
    b=ce.apply_revocations(c.get('bindings',fx.get('bindings',[])),c.get('revocations',fx.get('revocations',[])))
    return ce.decide(b,c.get('consumer_cutoff',fx['consumer_cutoff']),c['artifact'],profile or c.get('profile',fx['profile']))
def select(got,expected):
    assert all(k in got for k in expected),(got,expected)
    return {k:got[k] for k in expected}
asof='v2.revocation-asof'
holder='v2.holder-cutoff'
a,b=read('master',asof),read('p2337',asof)
assert canon(a)==canon(read('p2326',asof))==canon(read('b2337',asof))
assert canon(b)==canon(read('joint',asof))==canon(read('m2337',asof))
def stripped(x,all_annotations=False):
    y=deepcopy(x)
    y.pop('description')
    for c in y['cases']:
        c.pop('whole_chain_v1')
        if all_annotations:c.pop('whole_chain_rule_gives',None)
    return y
assert a['description']!=b['description'] and canon(stripped(a))==canon(stripped(b))
assert len(b['cases'])==30
orig=read('master',holder)
updated=read('joint',holder)
assert len(orig['cases'])==23 and canon(orig['cases'])==canon(updated['cases'][:23])
matrix={}
for kind,n in [('v1.cutoff',53),('v1.holder-cutoff-ignored',3),(holder,25),(asof,30),('v2.revocation-order',6)]:
    f=read('joint',kind)
    assert len(f['cases'])==n
    out=[]
    for i,c in enumerate(f['cases']):
        val=decide(f,c)
        exp=c['expected']
        assert canon(select(val,exp))==canon(exp),(kind,i,val,exp)
        out.append(dict(index=i,matched=sorted(exp),result=val))
    matrix[kind]=out
    print(kind,len(out),'all declared expected fields matched')
save(root/'logs/python_results.json',json.dumps(matrix,indent=2)+'\n')
rows=[]
f2=stripped(b,True)
for i,(c,d) in enumerate(zip(a['cases'],b['cases'],strict=True)):
    v1=decide(b,d,'pq_key_binding.v1')
    v2=decide(b,d,'pq_key_binding.v2')
    ann=d['whole_chain_v1']
    assert set(ann)=={'decision','rule','evidence'}==set(c['whole_chain_v1'])
    assert canon(select(v1,ann))==canon(ann)
    assert canon(v2)==canon(decide(a,c))==canon(decide(f2,f2['cases'][i]))
    assert canon(v1)==canon(decide(f2,f2['cases'][i],'pq_key_binding.v1'))
    rows.append(dict(index=i,old=c['whole_chain_v1'],live_v1=ann,live_v2=select(v2,ann),literal=d.get('whole_chain_rule_gives')))
changes=[r['index'] for r in rows if r['old']!=r['live_v1']]
gaps=[r['index'] for r in rows if r['literal'] is None]
profile_diff=[r['index'] for r in rows if r['live_v1']!=r['live_v2']]
literal_diff=[r['index'] for r in rows if r['literal'] is not None and r['literal']!=r['live_v1']]
assert changes==literal_diff==[0,1,4,5,19,20] and gaps==list(range(23,29))
assert profile_diff==[11,12,15,16,23]
pair=updated['cases'][23:25]
for name in ('v1','v2'):
    print(name,[(decide(updated,c,'pq_key_binding.'+name)['decision'],decide(updated,c,'pq_key_binding.'+name)['C_eff']) for c in pair])
assert [decide(updated,c,'pq_key_binding.v1')['decision'] for c in pair]==['ADMIT','ADMIT']
assert [decide(updated,c,'pq_key_binding.v2')['decision'] for c in pair]==['REJECT','ADMIT']
print('changes',changes,'absent literal',gaps,'v1 vs v2 differ',profile_diff)
save(root/'logs/annotation_comparison.json',json.dumps(dict(oracle_sha256=sha(oracle),changed=changes,literal_absent=gaps,profile_differences=profile_diff,annotation_removal_v2_equal=30,rows=rows),indent=2)+'\n')
