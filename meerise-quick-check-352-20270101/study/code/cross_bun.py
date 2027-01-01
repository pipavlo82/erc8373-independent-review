"""Expose non-exported functions to a local driver in a disposable copy. No edits to the pinned adapter."""
import subprocess, sys, tempfile, shutil, json
from pathlib import Path
from numbers_audit import ROOT, OUT, EXTRA, DATA, digest, read, require, emit
src=Path(sys.argv[1]).resolve()
bun=sys.argv[2] if len(sys.argv)>2 else 'bun'
pins=read(DATA/'runtime.json')
suffix=r"""
// Local launch code after the unmodified function bodies.
const met = readBytes(PROFILE_MANIFEST_SCHEMA_PATH)
const prof = loadJson(PROFILE_PATH)
const [pd, , prim] = auditProfile(prof, parseJsonBytes(met), met)
const schm = parseJsonBytes(prim.get("rvr-schema")!)
const input = JSON.parse(readFileSync(process.argv[2], "utf8"))
const outs: RecordJson = {}
for(const [id,xx] of Object.entries(input as RecordJson)){
  outs[id]={}
  for(const [view,t] of Object.entries(xx as RecordJson)){
    const {originalBundle,candidateCase}=t
    outs[id][view]={bundle: makeBundle(candidateCase, prof, pd, schm),
                    result: recompute(originalBundle, candidateCase, pd, schm)}
  }
}
console.log(JSON.stringify({pd,outs}))
"""
with tempfile.TemporaryDirectory(prefix='rvr-cross-') as scratch:
    target=Path(scratch)
    for f in pins['pinned']['pipavlo82/recomputable-verification-receipts@'+pins['rvrMain']]['files']:
        old=src/f['path']; new=target/f['path']
        require(digest(old)==f['sha256'],f['path'])
        new.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(old,new)
    adapter=target/'conformance/rvr-v0/adapter.ts'
    body,sep,_=adapter.read_bytes().partition(b'if (import.meta.main) {')
    require(sep and b'function recompute(' in body,'entry point')
    entry=adapter.with_name('measure.ts')
    entry.write_bytes(body+suffix.encode())
    ret=json.loads(subprocess.check_output([bun,entry,OUT/'rvr-inputs.json'],cwd=target,timeout=40))
cases=read(OUT/'rvr-inputs.json')
oracle=read(OUT/'rvr.json')
require(ret['pd']==oracle['profile'] and ret['outs'].keys()==cases.keys(),'case list and profile')
output={}
for i,views in cases.items():
    output[i]={}
    require(views.keys()==ret['outs'][i].keys(),'axes')
    for view,t in views.items():
        observed=ret['outs'][i][view]
        require(observed['bundle']==t['originalBundle'] and observed['result']==oracle['cases'][i][view],(i,view))
        output[i][view]=observed['result']['canonicalResultDigest']
emit(OUT/'cross-bun.json',{'profile':ret['pd'],'exactBundleAndReplayDigests':output})
print('Bun vs Python, identical RVR bundle and full replay',sum(map(len,output.values())))
