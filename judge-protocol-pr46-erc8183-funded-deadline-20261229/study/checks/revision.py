"""Compile the two published ERC-8183 reference blocks and exercise the same Judge fixtures offline."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from comparison import require, OBSERVER, REF, EVIDENCE, STATE, BUDGET, csvdata
from measure import load_result
from replay import extract, capture, PINS

OLD = "ba3ec88fc267618bbb06c9b055c230bd56bdf1bd"
NEW = "9c6e8dd3594362ca961bfdc5cb839ea4527f2f2e"
DIGEST = {OLD: "d486be30b29b0ea28a63bc071aacfdc3c256a29e40a7d1d27506833f52221e6c",
          NEW: "56e55a2324525320825f774cf0e5233d6c490c68517e7f31664ac61d638733c8"}


def once(text, old, new):
    require(text.count(old) == 1, "reference anchor " + old[:32])
    return text.replace(old, new)


def contracts(md, revision):
    data = md.read_bytes()
    require(hashlib.sha256(data).hexdigest() == DIGEST[revision], "wrong ERC Markdown " + revision)
    blocks = re.findall(r"^### (IACPHook|AgenticCommerce)\.sol\n\n[\x60]{3}solidity\n(.*?)^[\x60]{3}",
                        data.decode(), re.M | re.S)
    require(len(blocks) == 2, "two reference sources")
    return dict(blocks)


def rows(results, reference):
    require(set(results) == {OLD, NEW}, "expected two exact revisions")
    table = [["revision", "time_minus_E", "first", "first_ok", "first_state", "client1", "provider1",
              "escrow1", "second_ok", "terminal", "client2", "provider2", "escrow2"]]
    for revision, key in ((OLD, "reference"), (NEW, "with_guard")):
        loaded = dict(results[revision])
        logged = dict(reference[key][REF])
        lines = loaded.pop(OBSERVER)
        using_three_ticks = logged.pop(OBSERVER)
        require(len(loaded) == 57 and loaded == logged, "57 status and reason fields for " + revision)
        require(len(lines) == 14 and lines[4:10] == using_three_ticks, "central six histories")
        for i, line in enumerate(lines):
            parts = line.split(",")
            require(len(parts) == 17 and parts[0] == "ROW46", "row size")
            dt = i // 2 - 3
            act = ("reject", "claimRefund")[i % 2]
            require(parts[1:5] == lines[0].split(",")[1:5] and parts[1:3] == ["31337", "1"], "same local job")
            require(int(parts[5]) - int(parts[4]) == dt and parts[6] == act, "time and first call")
            ok, s, c, p, e, ok2, t, c2, p2, e2 = map(int, parts[7:])
            can_reject = dt < 0 or revision == OLD
            expect_ok = can_reject if act == "reject" else dt >= 0
            terminal = "Rejected" if dt < 0 or (act == "reject" and can_reject) else "Expired"
            require(ok == int(expect_ok) and ok2 == 1-ok, "exactly one permitted transition")
            require(STATE[s] == (terminal if ok else "Funded") and STATE[t] == terminal, "status")
            require((c,p,e) == (ok*BUDGET,0,-ok*BUDGET) and (c2,p2,e2) == (BUDGET,0,-BUDGET), "token deltas")
            table.append([revision, dt, act, ok, STATE[s], c, p, e, ok2, STATE[t], c2, p2, e2])
    for start, mismatch in ((1, 4), (15, 0)):
        require(sum(table[i][9] != table[i+1][9] for i in range(start, start+14, 2)) == mismatch, "pairs")
    return csvdata(table)


def run(repo, work, first, second):
    forge = shutil.which("forge")
    solc = shutil.which(os.environ.get("SOLC", "solc"))
    require(forge and solc and PINS["forge_ci"].split()[1] in capture(forge, "--version", cwd=repo), "Forge pin")
    require(PINS["solc"] in capture(solc, "--version", cwd=repo), "solc pin")
    require(capture("git","rev-parse",PINS["head"]+"^{tree}",cwd=repo) == PINS["tree"], "Judge source")
    old, new = contracts(first, OLD), contracts(second, NEW)
    require(old["IACPHook"] == new["IACPHook"], "unchanged hook interface")
    require(once(old["AgenticCommerce"], "job.status == JobStatus.Submitted && block.timestamp >= job.expiredAt",
                 "block.timestamp >= job.expiredAt") == new["AgenticCommerce"], "single Solidity change")
    work.mkdir(parents=True, exist_ok=False)
    src = work / "source"
    home = work / "home"
    home.mkdir()
    extract(repo, PINS["head"], src, ["contracts"])
    for lib, commit in PINS["dependencies"].items():
        target = "contracts/lib/" + lib
        require(capture("git","rev-parse",PINS["head"]+":"+target,cwd=repo) == commit, lib)
        extract(repo/target, commit, src/target)
    suite = src/"contracts/test/conformance"
    hook = suite/"reference/IACPHook.sol"
    contract = suite/"reference/AgenticCommercePR2439.sol"
    require(hook.read_text().endswith(old["IACPHook"]), "hook source matches Judge")
    observer = once((HERE/"observe.sol.inc").read_text(), "i != 3", "i != 7")
    require(observer.count("p.deadline - 1 + i") == 2, "both orders use the same time")
    observer = observer.replace("p.deadline - 1 + i", "p.deadline - 3 + i")
    path = suite/"ERC8183Conformance.sol"
    code = path.read_text()
    anchor = "    function test_proposed_reject_ofAFundedJobRevertsFromExpiredAt()"
    end = code.index("\n    }", code.index(anchor)) + 6
    path.write_bytes((code[:end] + "\n\n" + observer + code[end:]).encode())
    env = dict(PATH=os.environ["PATH"], HOME=str(home), LANG="C.UTF-8", NO_COLOR="1",
               ERC8183_CONFORMANCE="1", ERC8183_HOOKS="1", ERC8183_PROPOSED="1")
    outputs = {}
    for revision, blocks in ((OLD, old), (NEW, new)):
        body = once(blocks["AgenticCommerce"], "contract AgenticCommerce is", "contract AgenticCommercePR2439 is")
        if revision == OLD:
            require(contract.read_text().endswith(body), "Judge fixture matches ba3ec88")
        header = "// SPDX-License-Identifier: CC0-1.0\n// ethereum/ERCs " + revision + "\n"
        contract.write_bytes((header + body).encode())
        hook.write_bytes((header + blocks["IACPHook"]).encode())
        cmd = [forge,"test","--offline","--use",solc,"--threads","4","--match-contract","^"+REF+"$","-vv","--json"]
        p = subprocess.run(cmd,cwd=src/"contracts",env=env,capture_output=True,timeout=600)
        raw = work/(revision+".json")
        raw.write_bytes(p.stdout)
        (work/(revision+".log")).write_bytes(p.stderr)
        require(p.returncode == 1, "expected draft differences, inspect the Forge log")
        suites = load_result(raw)
        require(set(suites) == {REF}, "single reference")
        outputs[revision] = suites[REF]
        print("Compiled and measured " + revision, flush=True)
    csv = rows(outputs, json.loads((EVIDENCE/"observations.json").read_bytes()))
    (work/"revision-orders.csv").write_bytes(csv)
    (work/"revisions.json").write_bytes((json.dumps(outputs, sort_keys=True, indent=2)+"\n").encode())
    expected = HERE.parent/"results/revision-orders.csv"
    if expected.exists():
        require(expected.read_bytes() == csv, "different revision results")
    print("Both 57-cell comparisons agree. Different final states in 4/7 pairs before and 0/7 after.")


if __name__ == "__main__":
    if len(sys.argv) != 5:
        sys.exit("Usage: revision.py CHECKOUT NEW_SCRATCH OLD_MARKDOWN NEW_MARKDOWN")
    run(*(Path(x).resolve() for x in sys.argv[1:]))
