"""Read-only replay. Python and Node are sufficient for a portable check.
--native RUNTIME [--bun PATH] additionally runs the pinned public runtimes.
"""
from pathlib import Path
import argparse, hashlib, json, os, subprocess, sys
sys.dont_write_bytecode=True
from numbers_audit import ROOT, read, digest, require
CODE=ROOT/'code'
def manifest():
    entries={}
    for line in (ROOT/'SHA256SUMS').read_text(encoding='utf8').splitlines():
        h,s=line.split('  ',1)
        p=(ROOT/s).resolve()
        require(p.is_relative_to(ROOT) and s not in entries and p.is_file(),s)
        require(digest(p)==h,s)
        entries[s]=h
    actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts}
    require(set(entries)==actual,'manifest coverage')
    print('SHA-256 verified',len(entries),'files',flush=True)
def exec_cmd(cmd,wd=ROOT):
    p=subprocess.run(cmd,cwd=wd,capture_output=True,timeout=240,
                env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',NO_COLOR='1'))
    if p.returncode: raise RuntimeError((p.stdout+p.stderr)[-2048:].decode('utf8','replace'))
    print(Path(str(cmd[2] if cmd[1]=='-B' else cmd[1])).name,'OK',flush=True)
    return p.stdout
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--native',type=Path)
    ap.add_argument('--bun',default='bun')
    args=ap.parse_args()
    py=[sys.executable,'-B']
    manifest()
    for options in ([],['--extension']):
        exec_cmd(py+[CODE/'numbers_audit.py']+options)
    exec_cmd(py+[ROOT/'pairs.py'])
    independent=json.loads(exec_cmd(['node',CODE/'offline.mjs']))
    require(independent==read(ROOT/'results/independent.json'),'independent replay')
    print(json.dumps(independent,ensure_ascii=False),flush=True)
    if args.native:
        root=args.native.resolve()
        core=root/'core'
        rvr=root/'standalone-rvr'
        for ext,cmd in [('py',py),('ts',[args.bun])]:
            actual=json.loads(exec_cmd(cmd+['conformance/rvr-v0/adapter.'+ext,'--check'],rvr))
            require(actual==read(ROOT/'results'/('rvr-gate-'+ext+'.txt')),ext+' baseline')
        for options in ([],['--extension']):
            exec_cmd(['node',CODE/'semantic.mjs',core]+options,core)
            exec_cmd(py+[CODE/'replay_rvr.py',core,rvr]+options)
            exec_cmd(py+[CODE/'cross_bun.py',rvr,args.bun]+options)
            exec_cmd(['node',CODE/'verify.mjs',core]+options,core)
        manifest()
    print('PASS: frozen observations, local receipts and scoped replay. No outbound requests.')
if __name__=='__main__':main()
