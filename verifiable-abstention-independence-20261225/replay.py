"""Read-only replay for this study. Network access is unnecessary once inputs are present."""
import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
PEER = "0f5582d04bd053b0fc413cb97bf1a56ac3df954ee4fa749513b00bd0add19f25"


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def check_files(home):
    names = set()
    for row in (home/"MANIFEST.sha256").read_text("ascii").splitlines():
        digest, name = row.split("  ", 1)
        ensure(re.fullmatch(r"[a-zA-Z0-9_./-]+", name) and name not in names, "duplicate or bad path")
        path = (home/name).resolve()
        ensure(path.is_relative_to(home.resolve()),"outside folder")
        ensure(sha256(path.read_bytes()).hexdigest() == digest,"bytes differ for "+name)
        names.add(name)
    ensure(names,"empty manifest")
    print("MATCH",len(names),"file hashes in",home.name)


def run(argv, cwd=ROOT, stdin=None):
    proc = subprocess.run(argv,cwd=cwd,input=stdin,capture_output=True,timeout=240,
                          env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1",
                               "STUDY_PYTHON":sys.executable, "PYTHONUTF8":"1"})
    if proc.returncode:
        sys.stderr.buffer.write(proc.stdout + proc.stderr)
        raise SystemExit(proc.returncode)
    return proc.stdout


def py(*arg, cwd=ROOT):
    return run([sys.executable,"-B",*arg],cwd=cwd)


def compare_peer(path):
    blob = path.read_bytes()
    ensure(sha256(blob).hexdigest() == PEER,"peer report differs from the pinned output")
    peer = {}
    for line in blob.decode().splitlines():
        if not line.startswith("rule off "):
            continue
        label = line.split()[2]
        ensure(label not in peer,"duplicate peer label")
        peer[label] = sorted(set(re.findall(r"\bV[0-9]{2}\b",line)))
    rows = json.loads((ROOT/"results/source-v2.json").read_bytes())["sensitivity"]
    local = {label:sorted({s.split(".")[0] for s in row["original"]}) for label,row in rows.items()}
    ensure(peer == local and len(peer) == 21,"different top-level witness sets")
    print("MATCH 21 peer rule labels and witness sets, 11 detected by the original inputs")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--v1",type=Path,help="the original 10-vector ZIP, optional")
    p.add_argument("--v2",type=Path,help="the pinned public 18-vector release ZIP")
    p.add_argument("--solc",type=Path,help="native solc 0.8.24, with forge 1.7.1 on PATH")
    p.add_argument("--js",action="store_true",help="also run the independent ethers reader")
    p.add_argument("--peer",type=Path,help="pinned public output.txt linked by post 14")
    p.add_argument("--receiptos",type=Path,help="clean ReceiptOS Verify clone at the recorded pin")
    p.add_argument("--rvr",type=Path,help="clean RVR clone at the recorded pin")
    args = p.parse_args()
    if bool(args.receiptos) != bool(args.rvr):
        p.error("supply --receiptos and --rvr together")
    if args.solc and not (args.v1 or args.v2):
        p.error("supply an archive with --solc")
    if args.peer and not args.v2:
        p.error("supply --v2 to recompute before comparing with --peer")
    check_files(ROOT)
    check_files(ROOT/"pair")
    out = py("check.py",cwd=ROOT/"pair")
    ensure(json.loads(out)==json.loads((ROOT/"pair/results.json").read_bytes()),"A/B outcomes")
    ensure(out==py("-O","check.py",cwd=ROOT/"pair"),"optimized replay differs")
    py("-m","unittest","test_cases",cwd=ROOT/"pair")
    py("-m","unittest","test_study")
    print("MATCH Python signed pairs, 26 signed controls and unit tests")
    for opts in ([],["--witnesses"]):
        print(py("study.py",*opts).decode().strip())
    if args.js:
        print(run(["node","js/reader.mjs"]).decode().strip())
    for version,path in [("v1",args.v1),("v2",args.v2)]:
        if not path:
            print("SKIP",version,"archive and registry")
            continue
        path = path.resolve()
        audit = json.loads(py("audit_packages.py",path,cwd=ROOT/"pair"))
        ensure(audit["version"] == version,"wrong version for argument")
        print(py("study.py",path).decode().strip())
        if args.js:
            raw = path.read_bytes()
            ensure(sha256(raw).hexdigest()==audit["zip_sha256"], "archive changed during replay")
            with ZipFile(io.BytesIO(raw)) as z:
                vec = z.read(next(i for i in z.namelist() if i.endswith("/verdict-vectors.json")))
            js = json.loads(run(["node","js/reader.mjs","--source"],stdin=vec))
            data = json.loads((ROOT/"results"/("source-"+version+".json")).read_bytes())
            digests = {i:v["digest"] for i,v in data["addressDisclosureProjection"].items()}
            ensure(js["v"]==version and js["digests"]==digests,"JS digest comparison")
            print("MATCH ethers",version,len(digests),"source digests")
        if args.solc:
            outcome = json.loads(py("registry.py",path,args.solc.resolve()))
            print("MATCH",version,len(outcome["tests"]),"local EVM tests")
        else:
            print("SKIP",version,"registry")
    if args.peer:
        compare_peer(args.peer.resolve())
    if args.receiptos:
        print(run(["node","receipts.mjs",args.receiptos.resolve(),args.rvr.resolve()]).decode().strip())
    print("PASS all requested checks")


if __name__ == "__main__":
    main()
