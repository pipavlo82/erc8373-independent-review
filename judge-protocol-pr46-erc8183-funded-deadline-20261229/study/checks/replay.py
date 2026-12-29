"""Replay on disposable copies with Forge, native solc, Node and Python 3.11+ on Linux."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from comparison import derive, require, EVIDENCE, REF, OBSERVER
from measure import bundle

ROOT = HERE.parent
PINS = json.loads((EVIDENCE / "sources.json").read_bytes())


def capture(*args, cwd):
    return subprocess.check_output(args, cwd=cwd, timeout=120).decode().strip()


def extract(git_repo, revision, dest, paths=()):
    with tempfile.TemporaryDirectory() as td:
        archive = Path(td) / "git.tar"
        subprocess.run(["git","archive","--format=tar","--output="+str(archive),revision,*paths],
                       cwd=git_repo, timeout=90, check=True)
        with tarfile.open(archive) as data:
            data.extractall(dest, filter="data")


def replay(repo, work):
    node, forge = shutil.which("node"), shutil.which("forge")
    compiler = shutil.which(os.environ.get("SOLC","solc"))
    require(compiler and forge and node, "Need solc, forge and node")
    require("0.8.28+commit.7893614a" in capture(compiler,"--version",cwd=repo), "solc version")
    require(PINS["forge_ci"].split()[1] in capture(forge,"--version",cwd=repo), "use Forge 1.11.0")
    rev = PINS["head"]
    require(capture("git","rev-parse",rev+"^{tree}",cwd=repo)==PINS["tree"], "Judge source tree")
    work.mkdir(parents=True,exist_ok=False)
    src = work / "source"
    home = work / "home"
    home.mkdir()
    extract(repo,rev,src,["contracts","conformance","docs","README.md"])
    for lib, commit in PINS["dependencies"].items():
        target="contracts/lib/"+lib
        require(capture("git","rev-parse",rev+":"+target,cwd=repo)==commit,lib)
        extract(repo/target,commit,src/target)
    private_env = {"PATH": os.environ["PATH"], "HOME": str(home), "LANG":"C.UTF-8",
                   "FOUNDRY_SOLC":compiler, "FOUNDRY_OFFLINE":"true", "NO_COLOR":"1"}
    index = json.loads((EVIDENCE / "test-index.json").read_bytes())
    targets = "^(" + "|".join(x[0] for x in index["TARGETS"]) + ")$"
    forks = {key:os.environ.get(key, val[0]) for key,val in PINS["headers"].items()}
    forks["BSC_RPC"] = os.environ.get("BSC_RPC",PINS["bsc_replay_url"])
    require(all(url.startswith("https://") for url in forks.values()),"use public HTTPS data endpoints")
    def run_tests(root, label, pattern=targets, observe=False, network=True):
        print("Recording "+label, flush=True)
        command=[forge,"test","--offline","--use",compiler,"--threads","4","--match-path",
                 "test/conformance/*","--match-contract",pattern,"-vv","--json"]
        if observe:
            command+=["--match-test","test_Review46_"]
        env=dict(private_env,ERC8183_CONFORMANCE="1",ERC8183_PROPOSED="1",ERC8183_HOOKS="1")
        if network:
            env.update(forks)
        p=subprocess.run(command,cwd=root/"contracts",env=env,capture_output=True,timeout=600)
        (work/(label+".json")).write_bytes(p.stdout)
        (work/(label+".log")).write_bytes(p.stderr)
        # Nonconformance produces a nonzero status. Inspect all individual results in derive().
        require(p.returncode==(0 if observe else 1),"unexpected status, inspect "+label+".log")
        require(p.stdout.lstrip().startswith(b"{"),"Forge JSON missing")
    # Baseline measurement changes only fork selection. No edits to the checked escrow implementations.
    subprocess.run([sys.executable,"-IB",HERE/"pin.py",src],check=True)
    run_tests(src,"replica-ci")
    file=src/"contracts/test/conformance/ERC8183Conformance.sol"
    anchor="    function test_proposed_reject_ofAFundedJobRevertsFromExpiredAt()"
    s=file.read_text(encoding="utf-8")
    require(s.count(anchor)==1,"observer position")
    end=s.index("\n    }",s.index(anchor))+6
    file.write_bytes((s[:end]+"\n\n"+(HERE/"observe.sol.inc").read_text()+s[end:]).encode())
    run_tests(src,"observed",observe=True)
    run_tests(src,"observation-ref","^"+REF+"$",network=False)
    subprocess.run([sys.executable,"-IB",HERE/"guard.py",src],check=True)
    run_tests(src,"guarded-ref","^"+REF+"$",network=False)
    fresh=bundle(work)
    (work/"observations.json").write_text(json.dumps(fresh,sort_keys=True,indent=2)+"\n")
    for name,data in derive(fresh).items():
        (work/name).write_bytes(data)
        require(data==(ROOT/"results"/name).read_bytes(), "different measured rows for "+name)
    print("All five derived tables match. No live transactions.")
    # Separately check the optional generator change on unmodified upstream fixtures.
    test=work/"pinning"
    extract(repo,rev,test,["contracts","conformance","docs","README.md"])
    for lib, commit in PINS["dependencies"].items():
        target="contracts/lib/"+lib
        extract(repo/target,commit,test/target)
    patch=ROOT/"patches/pin-fork-heights.patch"
    subprocess.run(["git","apply","--check",patch],cwd=test,check=True)
    subprocess.run(["git","apply",patch],cwd=test,check=True)
    subprocess.run([node,HERE/"pin-check.mjs",test],env=private_env,cwd=test,check=True)
    env={**private_env,**forks,**{key+"_BLOCK":str(value[1]) for key,value in PINS["headers"].items()}}
    table=subprocess.check_output([node,"contracts/script/conformance-matrix.mjs"],cwd=test,env=env,timeout=650)
    (work/"pinned-table.md").write_bytes(table)
    require(table.splitlines()[0].split(b" on forks of ")[1] ==
            (EVIDENCE/"upstream-table.md").read_bytes().splitlines()[0].split(b" on forks of ")[1],"block labels")
    require(table.splitlines()[1:]==(EVIDENCE/"upstream-table.md").read_bytes().splitlines()[1:],
            "replayed matrix differs")
    print("The patched generator also matches, apart from the date on a later rerun.")


if __name__ == "__main__":
    if len(sys.argv)!=3:
        sys.exit("Usage: python3 -I -B checks/replay.py PATH_TO_JUDGE_CHECKOUT NEW_SCRATCH_DIR")
    replay(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
