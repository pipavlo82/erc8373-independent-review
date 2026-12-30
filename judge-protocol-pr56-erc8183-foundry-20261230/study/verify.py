"""Read and check the saved counts. Does not run Forge or contact a network."""
from pathlib import Path
import re, json, hashlib, sys
root=Path(__file__).resolve().parent
revision="57d5a636a10228b69bf2a7b8f7d9e2833f92d079"
def need(ok, what):
    if not ok: raise SystemExit("Mismatch in "+what)
def load(name):
    return json.loads((root/"results"/name).read_text(encoding="utf-8"))
def testlog(name,n,expected):
    text=(root/"results"/(name+".tap")).read_text(encoding="utf-8")
    for key,amount in [('tests',n),('pass',n-len(expected)),('fail',len(expected)),('skipped',0),('cancelled',0)]:
        need(re.findall('^# '+key+r' (\d+)$',text,re.M)==[str(amount)],name+' '+key)
    failed=[int(i) for i in re.findall(r'^not ok (\d+) - ',text,re.M)]
    need(failed==expected,name+' failing tests')
    need(len(re.findall(r'^(?:not )?ok \d+ - ',text,re.M))==n,name+' test count')
    return text
def check():
    manifest=(root/"SHA256SUMS").read_text(encoding="utf-8").splitlines()
    known=set()
    for line in manifest:
        sha,name=line.split("  ",1)
        f=(root/name).resolve()
        need(root in f.parents and f.is_file() and name not in known,name)
        need(hashlib.sha256(f.read_bytes()).hexdigest()==sha,name)
        known.add(name)
    need(known=={f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file() and f.name!="SHA256SUMS"},"file list")
    testlog("b-171",38,[17,18])
    testlog("b-1110",38,[])
    for v in ("151","171","1101","1110"):
        log=testlog("h-"+v,42,[33])
        need("eth_getBlockByNumber: HTTP 500 limited" in log and "eth_getStorageAt: HTTP 500 limited" in log,"method comparison "+v)
        need("ok 33 - a forge" in testlog("p-"+v,42,[]),"fixture "+v)
        data=load("one-read-"+v+".json")
        need(data["rev"]==revision and data["platform"]=="win32" and data["forge"].split()[2].split("-")[0].replace(".","")==v,"runtime "+v)
        rows=data["rows"]
        need([r["scenario"] for r in rows]==["clean","difference","deaf","refusedHook","one500","oneNull","oneBusy","one500OnDifference"],"case list "+v)
        need([r["exit"] for r in rows]==[0,1,0,2,2,2,0,2],"exit codes "+v)
        need([r["changed"] for r in rows]==[0,0,0,0,1,1,1,1],"one read "+v)
        need([r["measured"] for r in rows]==[True,True,True,True,False,False,True,False],"measured "+v)
        for i in (4,5,7):
            need("eth_getStorageAt" in rows[i]["rpcReason"] and rows[i]["shall"] is None,"missing read "+v)
        for i in (0,1,2,3,6):
            need(rows[i]["shall"]==dict(passed=25 if i==1 else 29,of=29),"count "+v)
        need("never called" in rows[2]["hook"] and "not measured" in rows[3]["hook"],"hooks "+v)
    for run in ("ubuntu-h-171","ubuntu-p-171"):
        testlog(run,42,[])
    need("HTTP 500 limited" in testlog("control-ignore",1,[1]),"negative control")
    testlog("control-restored",1,[])
    lookup=load("lookup-win.json")
    need(len(lookup)==4 and all(x["original"]["kind"]=="home" and "1.7.1" in x["original"]["version"] and x["platform"]["version"]==x["foundry"] for x in lookup),"Windows lookup")
    need(load("lookup-linux.json")["original"]["version"].endswith("-fixture"),"Linux lookup")
    print(f"{len(known)} file hashes OK. Windows baseline, PR and patch, Ubuntu pair, 32 local controls and regression control OK.")
if __name__=="__main__":check()

