"""Check the archived evidence with Python 3.10+ and the standard library."""
from pathlib import Path
from xml.etree import ElementTree as ET
import hashlib
import json
import sys

D = Path(__file__).resolve().parent

def read(path):
    return json.loads((D / path).read_text(encoding="utf-8"))

def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def check_hashes():
    listed = set()
    for row in (D / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, rel = row.split("  ", 1)
        path = (D / rel).resolve()
        check(D in path.parents and rel not in listed, "invalid listed path " + rel)
        check(sha(path) == expected, "hash mismatch " + rel)
        listed.add(rel)
    files = {p.relative_to(D).as_posix() for p in D.rglob("*")
             if p.is_file() and p.name != "SHA256SUMS" and "__pycache__" not in p.parts}
    check(listed == files, "package file set has changed")
    print("SHA-256", len(listed), "files matched")

def main():
    cases = read("source/cases.json")
    check([x["id"] for x in cases] == ["C"+str(i) for i in range(1,7)], "case IDs")
    check(len({x["node"] for x in cases}) == 6, "unique cases")
    meta = read("source/metadata.json")
    check(meta["PR"]["parents"] == [meta["BASE"]["sha"]], "base")
    check(meta["lanes"]["current-pr"]["tree"] == meta["integrated_tree"], "integration tree")
    check(meta["lanes"]["up"]["generated_pyspec_sha256"] ==
          meta["lanes"]["current-pr"]["generated_pyspec_sha256"], "integrated code changed")
    tests = []
    for preset in ("minimal", "mainnet"):
        for lane in ("up", "pr", "current-pr", "two-modules"):
            selected = [c for c in cases if lane in ("current-pr", "two-modules", c["source"])]
            expected = {c["node"].split("::")[1] + "[" + preset + "]" for c in selected}
            for kind in ([""] if lane == "two-modules" else ["", "-vectors"]):
                name = lane + kind + "-" + preset
                file = D / "results" / (name + ".xml")
                suite = ET.parse(file).getroot().find("testsuite")
                n = 17 if lane == "two-modules" else len(expected)
                check(int(suite.get("tests")) == n, name)
                check(all(suite.get(x) == "0" for x in ["skipped","failures","errors"]),name)
                rows = suite.findall("testcase")
                seen = {r.get("name") for r in rows}
                check(n == len(seen) == len(rows) and expected <= seen, name + " coverage")
                check(all(r.find(x) is None for r in rows for x in ("skipped","failure","error")),name)
                if not kind:
                    receipt = read("results/" + name + ".json")
                    orig = "current-pr" if lane == "two-modules" else lane
                    check(receipt["exit_code"] == 0 and receipt["tree"] == meta["lanes"][orig]["tree"], name)
                    check(receipt["tracked_worktree_clean"] and receipt["lane"] == orig, name)
                tests.append(dict(run=name,passed=n,failed=0,skipped=0,seconds=float(suite.get("time"))))
    captures = read("results/state-checks.json")
    check(len(captures) == 12 and len({(r["id"],r["preset"]) for r in captures}) == 12, "states")
    for row in captures:
        case = next(c for c in cases if c["id"] == row["id"])
        preset = row["preset"]
        check(preset in ["minimal","mainnet"] and row["original"] == case["source"], "case source")
        check(row["observed"]["all_balances_match"] is True, "balances")
        for field in ["pre","post"]:
            def path(lane):
                return D / "states" / lane / preset / case["id"] / (field + ".ssz_snappy")
            a, b = path(case["source"]), path("current-pr")
            check(sha(a) == row[field]["compressed_sha256"] and a.read_bytes() == b.read_bytes(), str(b))
    print("14 JUnit reports matched. Original 2+4, integrated 6, both modules 17 in each preset.")
    print("24/24 pre/post byte comparisons matched. No skipped or failed cases.")
    return tests

if __name__ == "__main__":
    if len(sys.argv) == 1:
        check_hashes()
        check(main() == read("results/summary.json"), "summary")
    elif sys.argv[1:] == ["--summarize"]:
        print(json.dumps(main(), indent=2))
    else:
        raise SystemExit("usage: python verify.py")
