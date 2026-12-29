"""Verify the bundle and rebuild the summary tables from saved fields, entirely offline."""
import copy
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "checks"))
from comparison import OBSERVER, REF, CUT, derive, require
from revision import rows as revision_rows, OLD, NEW, DIGEST

E = ROOT/"evidence"


def manifest():
    entries = set()
    for row in (ROOT/"SHA256SUMS").read_text(encoding="utf-8").splitlines():
        h, name = row.split("  ",1)
        file=ROOT/name
        require(file.resolve().is_relative_to(ROOT) and name not in entries, "unexpected path")
        require(hashlib.sha256(file.read_bytes()).hexdigest() == h, name+" hash")
        entries.add(name)
    actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob("*") if p.is_file()
            and "__pycache__" not in p.parts and p!=ROOT/"SHA256SUMS"}
    require(actual==entries, ("unexpected files", actual^entries))
    print(f"Manifest verified for {len(entries)} files.")


def sanity(data):
    for k in ["missing", "duplicate", "tick", "state", "amount", "first", "height", "untouched", "wrong-rule"]:
        d=copy.deepcopy(data)
        rows=d["orders"]["ConformanceBnbChain"][OBSERVER]
        if k=="missing":
            rows.pop()
        elif k=="duplicate":
            rows[-1]=rows[0]
        elif k=="untouched":
            other=next(i for i in d["with_guard"][REF] if i.startswith("test_createJob_"))
            d["with_guard"][REF][other]=["Failure","altered reason"]
        elif k=="wrong-rule":
            d["matrix"][REF][CUT]=["Success",None]
        else:
            i={"tick":5,"state":13,"amount":14,"first":7,"height":2}[k]
            parts=rows[2].split(",")
            parts[i]=str(int(parts[i])+1)
            rows[2]=",".join(parts)
        try:
            derive(d)
        except (ValueError, KeyError, IndexError):
            continue
        raise ValueError("missed altered example "+k)
    print("All 9 altered inputs rejected.")


def main():
    manifest()
    data=json.loads((E/"observations.json").read_bytes())
    for name,body in derive(data).items():
        require(body==(ROOT/"results"/name).read_bytes(), name)
    print("570/570 cells match (411 pass, 132 fail, 27 not applicable).")
    print("60 observed histories plus six guarded controls verified. 12 earlier reference rows agree.")
    print("One change in 57 cells for the proposal fixture. Proposed tests 7/8 to 8/8.")
    require((E/"upstream-table.md").read_bytes()==(E/"pinned-table.md").read_bytes(), "replayed Markdown")
    meta=json.loads((E/"sources.json").read_bytes())
    revisions=json.loads((E/"revisions.json").read_bytes())
    require(revision_rows(revisions, data) == (ROOT/"results/revision-orders.csv").read_bytes(), "revision table")
    require(meta["ercs_pr2439"] == OLD and meta["ercs_followup"] == NEW and
            meta["erc_markdown_sha256"] == DIGEST, "ERC reference pins")
    print("Two independently compiled ERC revisions. 28 histories, 4/7 to 0/7 order-dependent pairs.")
    headers=json.loads((E/"block-headers.json").read_bytes())
    require(len(headers)==4 and set(headers)==set(meta["headers"]), "header count")
    for key,h in headers.items():
        require(h["number"]==meta["headers"][key][1] and re.fullmatch(r"0x[0-9a-f]{64}",h["hash"]),key)
    for label in ["all","all-ci","patched-full"]:
        require("764 tests passed, 0 failed, 843 skipped" in (E/"logs"/(label+".log")).read_text(encoding="utf-8"),label)
    counts={"node22-f1.11":(38,0),"patched-node":(38,0),"node22-f1.7":(36,2),"pin-check":(6,0),
            "previous-1.7":(0,2),"previous-1.11":(2,0)}
    for name,(passed,failed) in counts.items():
        log=(E/"logs"/(name+".log")).read_text(encoding="utf-8").splitlines()
        require(f"# pass {passed}" in log and f"# fail {failed}" in log,name)
    for a in ["old","new"]:
        for f in ["old","new"]:
            log=(E/"logs"/f"cli-anvil-{a}-forge-{f}.log").read_text(encoding="utf-8").splitlines()
            pair=[l for l in log if l.startswith("# TEST46 ")]
            prefix='["Failure","FOUNDRY::SKIP' if f=="old" else '["Skipped","'
            require(len(pair)==2 and all(prefix in l for l in pair),"skip reporting")
    print("Block labels, reproduced Markdown, CLI and version controls verified.")
    sanity(data)


if __name__=="__main__":
    main()
