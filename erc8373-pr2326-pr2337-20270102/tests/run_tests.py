from pathlib import Path
import hashlib,json,subprocess,os,shutil,sys,re
root=Path(__file__).resolve().parent
forge=Path.home()/'.foundry/bin/forge.exe'
std=root/'forge-std'
solc=Path(os.environ['APPDATA'])/'svm/0.8.30/solc-0.8.30'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,txt):
    p.parent.mkdir(exist_ok=True,parents=True)
    p.write_text(txt,encoding='utf-8',newline='\n')
def manifest():
    info={'forge':subprocess.check_output([forge,'--version'],text=True).splitlines(),'forge_sha256':sha(forge),'forge_std':'77041d2ce690e692d6e03cc812b57d1ddaa4d505','solc':subprocess.check_output([solc,'--version'],text=True).splitlines(),'solc_sha256':sha(solc),'python':sys.version}
    assert info['forge_std']=='77041d2ce690e692d6e03cc812b57d1ddaa4d505'
    # Pinned forge-std sources and license files are verified by replay.py.
    save(root/'logs/toolchain.json',json.dumps(info,indent=2)+'\n')
    print(info,flush=True)
def prepare(label,source):
    dest=root/'runs'/label
    if not dest.exists():
        shutil.copytree(root/'inputs'/source/'assets/erc-8373',dest)
        shutil.copytree(std/'src',dest/'lib/forge-std/src')
    pins=json.loads((root/'pins.json').read_text())[source]['files']
    for name,h in pins.items():
        if not name.startswith('assets/erc-8373/'):continue
        b=(dest/Path(name).relative_to('assets/erc-8373')).read_bytes()
        assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==h,name
    return dest
def run(dest,label,extra=None):
    cmd=[str(forge),'test','--offline','--use','0.8.30','--color','never','--fuzz-seed','0x8373','-vv']+(extra or [])
    env={k:v for k,v in os.environ.items() if not k.startswith(('FOUNDRY_','DAPP_','ETH_','SOLC_'))}
    result=subprocess.run(cmd,cwd=dest,env=env,capture_output=True,timeout=180)
    log=(result.stdout+result.stderr).decode('utf-8','replace').replace('\r\n','\n')
    save(root/f'logs/{label}.txt','$ forge '+' '.join(cmd[1:])+'\n'+log.replace(str(root),'.'))
    final=[ln for ln in log.splitlines() if ' tests passed' in ln or re.search(r'\btest passed,',ln)]
    print(label,result.returncode,final[-1:] or log[-650:],flush=True)
    return result.returncode, log
if __name__=='__main__':
    manifest()
    for label in (sys.argv[1:] or ['p2326','joint','master','m2337','p2337']):
        if not (root/'inputs'/label/'assets/erc-8373/foundry.toml').exists():
            print(label,'no foundry.toml');continue
        dest=prepare(label,label)
        rc,log=run(dest,label)
        if rc!=0:raise SystemExit(log[-950:])
