"""Optional controls only. Run pinned upstream programs as subprocesses in scratch folders."""
import argparse
from pathlib import Path
import subprocess
import sys
import tempfile
from sources import SOURCES, archive, check, dump


def main(folder, dest):
    runs = {}
    for pin in SOURCES['releases']:
        files,_,_ = archive(folder,pin)
        programs=sorted(k for k in files if k.endswith('.py') and
                        (k.startswith('test-vectors/verify-vectors-') or k.endswith('-signatures.py')))
        check(len(programs)==2,'program names')
        status = {}
        with tempfile.TemporaryDirectory(prefix='va-control-') as path:
            for k in programs + [pin['vectors']]:
                p = Path(path)/k
                p.parent.mkdir(exist_ok=True)
                p.write_bytes(files[k])
            for k in programs:
                cmd=[sys.executable,'-I','-B','-X','utf8']
                if k.startswith('test-vectors/'):
                    cmd.append('-S')
                run=subprocess.run(cmd+[k],cwd=path,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                check(run.returncode==0 and b'OK:' in run.stdout and b'FAILED' not in run.stdout,k+' author control')
                status[k]=dict(exit=run.returncode, OK=True)
                print(pin['tag'],k,'PASS',flush=True)
        runs[pin['tag']]=status
    dump(dest/'upstream-python.json',runs)


if __name__ == '__main__':
    p=argparse.ArgumentParser()
    p.add_argument('inputs',type=Path)
    p.add_argument('results',type=Path)
    args=p.parse_args()
    main(args.inputs,args.results)
