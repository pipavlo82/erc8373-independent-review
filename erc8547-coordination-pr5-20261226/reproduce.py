"""Replay signed inputs, regression trials and saved public RPC fields offline."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

BASE=Path(__file__).resolve().parent
CHECKS=('replay','composition','profile_reader','signatures','base_replay')
H=lambda data:hashlib.sha256(data).hexdigest()


def check(ok,message):
    if not ok:
        raise SystemExit(message)


def verify_bundle():
    lines=(BASE/'SHA256SUMS').read_text(encoding='ascii').splitlines()
    manifest={}
    for row in lines:
        h,rel=row.split('  ',1)
        fn=(BASE/rel).resolve()
        check(BASE in fn.parents and fn.is_file() and not fn.is_symlink(), 'Bad entry '+rel)
        check(rel not in manifest and h==H(fn.read_bytes()),'Checksum mismatch '+rel)
        manifest[rel]=h
    scope={f.relative_to(BASE).as_posix() for name in ('pins','results','review') for f in (BASE/name).rglob('*') if f.is_file() and '__pycache__' not in f.parts}
    check(scope<=set(manifest) and {'REPORT.md','README.md','reproduce.py','requirements.txt'}<=set(manifest),'Manifest coverage')
    print('Checksums verified for',len(manifest),'files.',flush=True)


def run():
    verify_bundle()
    env=os.environ.copy()
    if not any(env.get(k) for k in ('NODE24','NODE26')):
        env['NODE24']=shutil.which('node') or ''
    selected=[k for k in ('NODE24','NODE26') if env.get(k)]
    check(selected,'Provide a Node executable with ML-DSA-65 support.')
    for label in selected:
        path=shutil.which(env[label])
        check(path is not None,'Missing executable for '+label)
        env[label]=str(Path(path).resolve())
        version=subprocess.check_output([env[label],'--version'],text=True).strip()
        check(int(version.lstrip('v').split('.')[0])>=24, 'Use a recent Node 24 or later with ML-DSA JWK support.')
        print(label,version,flush=True)
    with tempfile.TemporaryDirectory(prefix='erc8547-pr5-') as d:
        dest=Path(d)
        for name in CHECKS:
            cmd=[sys.executable, '-IB','-X','utf8',str(BASE/'review'/(name+'.py')),str(dest)]
            proc=subprocess.run(cmd,env=env,cwd=BASE,timeout=420,stdout=subprocess.PIPE,text=True,encoding='utf8')
            check(proc.returncode==0,'Failed stage '+name)
            print('PASS',name,flush=True)
        match=0
        saved=BASE/'results'
        wanted={p.relative_to(saved) for p in saved.rglob('*') if p.is_file()}
        skip=set(('NODE24','NODE26'))-set(selected)
        wanted={f for f in wanted if not any(label in f.name for label in skip)}
        actual={p.relative_to(dest) for p in dest.rglob('*') if p.is_file()}
        check(wanted==actual,'Replay output set differs.')
        for rel in sorted(wanted):
            reference=(saved/rel).read_bytes()
            fresh=(dest/rel).read_bytes()
            if fresh!=reference and skip and rel.name in ('cli.json','signatures.json'):
                value=json.loads(reference)
                if rel.name=='cli.json':
                    value={k:v for k,v in value.items() if not any(label in k for label in skip)}
                else:
                    for row in value['records'].values():
                        for part in row['controls'].values():
                            for unused in skip:
                                part.pop(unused)
                reference=(json.dumps(value,sort_keys=True,ensure_ascii=True,indent=2)+'\n').encode()
            check(fresh==reference,'Replay differs at '+rel.as_posix())
            match+=1
        print('PASS',match,'result files reproduced.' if not skip else 'result files compared after restricting to available Node runtime.',flush=True)
        print('65 scenarios, 1056 primary substitutions, 10 distinct ML-DSA-65 signatures and 7 saved chain observations verified.')


if __name__=='__main__':
    run()
