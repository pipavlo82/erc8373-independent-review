"""Run against an extracted, unmodified historical evidence archive."""
import importlib.util,json,sys
from pathlib import Path
r=Path(sys.argv[1]);s=r/'source/assets/erc-8373'
def load(n,p):
 spec=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
e=load('current',s/'cutoff_enforce.py'); old=load('prior',r/'provenance/prior-cutoff_enforce.py')
c=load('canon',s/'canonicalization_check.py'); m=load('member',s/'member_format_check.py')
facet=json.loads((s/'pq-key-binding-v1.canonicalization.json').read_text())
statement={'secp256k1_pubkey':'0x'+'11'*20,'algorithm':'SLH-DSA-SHA2-128s','pq_pubkey':'22'*32,'holder_cutoff':'500'}
raw=json.dumps(statement,sort_keys=True,separators=(',',':')).encode()
wire={'raw_utf8':raw.decode(),'canonical':c.check(raw,facet),'member':m.check(statement)}
assert wire['canonical']==wire['member']=='admit'
def strict_member(st):
 if 'holder_cutoff' in st and type(st['holder_cutoff']) is not int:return 'reject:malformed_member:holder_cutoff'
 return m.check(st)
assert strict_member(statement)=='reject:malformed_member:holder_cutoff'
for value in [True,None,{},1.5,'500']:
 assert strict_member(dict(statement,holder_cutoff=value))=='reject:malformed_member:holder_cutoff'
assert strict_member(dict(statement,holder_cutoff=500))=='admit'
b={'name':'g','pq_pubkey':'key','binding_anchor_time':100,'holder_cutoff':500}
a={'anchored':True,'anchor_time':600}
opaque={'prior':old.admit([b],1000,a),'reviewed':e.decide([b],1000,a)}
assert opaque['prior']['decision']=='ADMIT' and opaque['reviewed']['decision']=='REJECT'
without={k:v for k,v in b.items() if k!='holder_cutoff'}
posthoc=[e.decide([without],C,a) for C in [500,1000]]
assert [x['decision'] for x in posthoc]==['REJECT','ADMIT']
print(json.dumps({'string_holder_cutoff':wire,'opaque_member':opaque,'posthoc_C':posthoc,'strict_member_candidate':'PASS','scope':'Synthetic inputs; no real signature, prior configuration commitment or anchor proof claimed.'},indent=2))
