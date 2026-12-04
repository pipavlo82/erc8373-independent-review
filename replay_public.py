import argparse,hashlib,json,os,shutil,subprocess,sys,tarfile,tempfile,urllib.request,zipfile
from pathlib import Path
EXPECTED='1c1c3c9f302318fe1b415df3ec15740547f8cdb95d5b304c4c5d9b028e0eba58'
URL='https://github.com/pipavlo82/erc8373-independent-review/releases/download/evidence-20261204/ERC8373_HOLDER_CUTOFF_EVIDENCE.zip'
p=argparse.ArgumentParser();p.add_argument('--archive',type=Path);p.add_argument('--solidity',action='store_true');a=p.parse_args()
here=Path(__file__).resolve().parent
for line in (here/'SHA256SUMS').read_text().splitlines():
 h,f=line.split('  ',1)
 if hashlib.sha256((here/f).read_bytes()).hexdigest()!=h:raise SystemExit('Publication hash mismatch: '+f)
with tempfile.TemporaryDirectory(prefix='erc8373-public-') as temp:
 d=Path(temp); z=a.archive
 if z is None:
  z=d/'evidence.zip';urllib.request.urlretrieve(URL,z)
 if hashlib.sha256(z.read_bytes()).hexdigest()!=EXPECTED:raise SystemExit('Original ZIP mismatch')
 target=d/'evidence'
 with zipfile.ZipFile(z) as ar:ar.extractall(target)
 subprocess.run([sys.executable,str(target/'verify_manifest.py')],check=True)
 subprocess.run([sys.executable,str(target/'replay.py')],check=True)
 subprocess.run([sys.executable,str(here/'minimal_counterexamples.py'),str(target)],check=True)
 if a.solidity:
  work=d/'solidity';shutil.copytree(target/'source/assets/erc-8373',work)
  (work/'lib').mkdir(exist_ok=True)
  with tarfile.open(target/'forge-std.tar.gz') as ar:ar.extractall(work/'lib',filter='data')
  shutil.copy2(target/'HolderGap.t.sol',work/'test/HolderGap.t.sol')
  subprocess.run(['forge','--version'],check=True)
  subprocess.run(['forge','test'],cwd=work,check=True)
 print('PUBLIC REPLAY PASS; original archive and 3138 payload hashes verified; Solidity '+('executed' if a.solidity else 'NOT_EXECUTED'))
