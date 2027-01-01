"""Issue and replay the three views with the native SHA256_EQUALS v0 profile."""
from numbers_audit import ROOT, OUT, EXTRA, DATA, require, enc, read, emit, sha, digest, derive
from pathlib import Path
import base64, importlib.util, sys, collections
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    spec.loader.exec_module(mod)
    return mod
core,native=[Path(x).resolve() for x in sys.argv[1:3]]
runtime=read(DATA/'runtime.json')
for directory,pin,repo in [(core,'receiptosVerify','receiptos-verify'),(native,'rvrMain','recomputable-verification-receipts')]:
    for f in runtime['pinned']['pipavlo82/'+repo+'@'+runtime[pin]]['files']:
        require(digest(directory/f['path'])==f['sha256'],f['path'])
b=module('bridge',core/'src/adapters/native/rvr-bridge.py')
r=module('rvr_main',native/'conformance/rvr-v0/adapter.py')
p=r.load_json(r.PROFILE_PATH)
m=r.PROFILE_MANIFEST_SCHEMA_PATH.read_bytes()
pd,_,_=r.audit_profile(p,r.parse_json_bytes(m,'manifest schema'),m)
require(pd==runtime['rvrProfileDigest']=='51f79442e96339ca45e9e6cc0c8232833efbee20e7480df00987dbc97da72948','profile')
schema=r.load_json(r.PACKAGE/'rvr.schema.json')
def make(value,target):
    return b.make_case(base64.b64encode(enc(value) if value is not None else b'').decode(),sha(enc(target)),value is None)
def build(c):return r.make_bundle(c,p,pd,schema)
def replay(original,c):
    return r.recompute(original,c,pd,schema)
rows=derive()
inputs={};cases={};controls={}
for row in rows:
    i=row['id']
    inputs[i]={};cases[i]={}
    for axis,v in row['views'].items():
        c=make(v['got'],v['want'])
        original=build(c)
        require(b.native.make_bundle(c,p,pd,schema)==original,i+' core/main producer')
        res=replay(original,c)
        require(res['verificationOutcome']==v['expected'] and res['recomputationStatus']=='REPRODUCED',res)
        inputs[i][axis]={'originalBundle':original,'candidateCase':c}
        cases[i][axis]=res
        if v['expected']=='REFUTED':
            old=build(make(v['want'],v['want']))
            change=replay(old,c)
            require(change['recomputationStatus']=='DIVERGED' and change['verificationOutcome']=='REFUTED',change)
            controls[i+'-'+axis+'-instead-of-perfect-match']=change
x=inputs['LSO2020R' if EXTRA else 'L0']['record']
controls['missing-committed-bytes']=replay(x['originalBundle'],{**x['candidateCase'],'payloadsBase64':{}})
require(controls['missing-committed-bytes']['recomputationStatus']=='CANNOT_RECOMPUTE','missing control')
require(len(controls)==(16 if EXTRA else 10),'control count')
emit(OUT/'rvr-inputs.json',inputs)
emit(OUT/'rvr.json',{'profile':pd,'cases':cases,'controls':controls})
print('RVR Python',collections.Counter(res['verificationOutcome'] for t in cases.values() for res in t.values()),'controls',len(controls))
