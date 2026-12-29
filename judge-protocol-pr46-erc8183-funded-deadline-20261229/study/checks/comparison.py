"""Reconstruct the comparison and every state/balance row. No network or chain calls."""
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
EVIDENCE = HERE / "evidence"
OBSERVER = "test_Review46_recordBothOrders()"
REF = "ConformanceReferencePR2439"
CUT = "test_proposed_reject_ofAFundedJobRevertsFromExpiredAt()"
STATE = {1: "Funded", 4: "Rejected", 5: "Expired"}
BUDGET = 1_000_000


def require(ok, tag):
    if not ok:
        raise ValueError(tag)


def csvdata(rows):
    f = io.StringIO()
    csv.writer(f, lineterminator="\n").writerows(rows)
    return f.getvalue().encode()


def reported(result):
    status, reason = result
    if status == "Success":
        return "pass"
    if status == "Skipped":
        require(reason in ("this escrow has no hooks", "the hook is not called here"), str(reason))
        return "n/a"
    require(status == "Failure" and reason, "no result")
    prefix = "this call must succeed: "
    if reason.startswith(prefix):
        reason = reason[len(prefix):] + " reverts"
    return "FAIL: " + reason


def compare_matrix(suites, guarded, index):
    published = (EVIDENCE / "upstream-table.md").read_bytes()
    require(hashlib.sha256(published).hexdigest() ==
            "36ccf93e9f108cdf49cb773d0d8ce748fbaa590f8e216076d137dba00af471c0", "table pin")
    table = [l[2:-2].split(" | ") for l in published.decode().splitlines() if l.startswith("| ")]
    targets = [t[0] for t in index["TARGETS"]]
    require(len(targets) == 10 and set(suites) == set(targets), "ten unambiguous targets")
    require(table[0][2:] == [x[1] for x in index["TARGETS"]] == table[33][2:] == table[54][1:], "columns")
    groups = [("RULES", 2, 30), ("HOOKS", 35, 19), ("PROPOSED", 57, 8)]
    rows = [["target", "category", "test", "published", "measured"]]
    per_target = [["target", "required", "recommended", "hook_pass", "hook_fail", "hook_na", "proposed"]]
    control = [["category", "test", "original", "with_guard"]]
    counts = Counter()
    for i, target in enumerate(targets):
        tests = suites[target]
        checked = set()
        summary = Counter()
        for group, offset, length in groups:
            require(len(index[group]) == length, group)
            for number, meta in enumerate(index[group]):
                name = meta[0] + "()"
                require(name not in checked, "duplicate test")
                checked.add(name)
                cells = table[offset + number]
                require(cells[0] == meta[1] and len(cells) == 10 + len(meta) - 1, name + " label")
                expected = cells[i - 10]
                actual = reported(tests[name])
                require(expected == actual, (target, name, expected, actual))
                category = meta[2] if group == "RULES" else group
                rows.append([target, category, name[:-2], expected, actual])
                mark = "fail" if actual.startswith("FAIL") else actual
                counts[mark] += 1
                summary[category, mark] += 1
                if target == REF:
                    control.append([category, name[:-2], actual, reported(guarded[name])])
        require(set(tests) == checked, target + " names")
        require(reported(tests[CUT]) == "FAIL: a job without work was rejected although the refund was open",
                target + " deadline")
        shall = str(summary["SHALL", "pass"]) + "/29"
        require(shall == table[32][i+2], target + " required")
        per_target.append([target, shall, summary["RECOMMENDED", "pass"],
                           summary["HOOKS", "pass"], summary["HOOKS", "fail"], summary["HOOKS", "n/a"],
                           str(summary["PROPOSED", "pass"]) + "/8"])
    require(counts == {"pass": 411, "fail": 132, "n/a": 27}, counts)
    require([r[1] for r in control[1:] if r[2] != r[3]] == [CUT[:-2]], "single effect")
    for col, correct in [(2,7), (3,8)]:
        require(sum(r[0] == "PROPOSED" and r[col] == "pass" for r in control[1:]) == correct, "cutoff score")
    return {"matrix.csv": csvdata(rows), "by-target.csv": csvdata(per_target),
            "reference-change.csv": csvdata(control)}


def orders(data, idx, sources):
    columns = ["variant","target","chain","block","job","deadline","dt","first","ok1","state1",
               "client1","provider1","escrow1","ok2","terminal","client2","provider2","escrow2"]
    rows = [columns]
    prior = {}
    with (EVIDENCE/"previous-reference.csv").open(encoding="utf-8") as f:
        for old in csv.DictReader(f):
            first = {"Reject":"reject", "Refund":"claimRefund"}[old["first"]]
            key = (old["variant"], int(old["time_minus_E"]), first)
            require(key not in prior and old["initial"] == "Funded" and old["grace"] == "0", "old traces")
            prior[key] = old
    require(len(prior) == 12, "old trace count")
    names = {x[0] for x in idx["TARGETS"]}
    require(set(data["orders"]) == names, "missing order target")
    pairs = [["variant","target","dt","reject_first_terminal","refund_first_terminal","same_final_balances"]]
    for name, _, endpoint in idx["TARGETS"]:
        for guarded in ([False, True] if name == REF else [False]):
            variant = "reference_guard" if guarded else "reference"
            records = data["with_guard" if guarded else "orders"][name][OBSERVER]
            observed = {}
            common = set()
            for line in records:
                fields = line.split(",")
                require(len(fields)==17 and fields[0]=="ROW46", "record size")
                chain, height, job, deadline, tick = map(int,fields[1:6])
                dt = tick - deadline
                common.add((chain,height,job,deadline))
                require((chain,height) == ((sources["chain_id"][endpoint],sources["headers"][endpoint][1])
                         if endpoint else (31337,1)), name + " fork height")
                act = fields[6]
                require(dt in (-1,0,1) and act in ("reject","claimRefund") and (dt,act) not in observed, "order")
                ok1, s1, c1, p1, e1, ok2, s2, c2, p2, e2 = map(int,fields[7:])
                expect1 = (dt < 0 or not guarded) if act=="reject" else dt>=0
                ending = "Rejected" if dt<0 or (act=="reject" and not guarded) else "Expired"
                require((ok1,ok2) == (int(expect1),int(not expect1)), "accepted calls")
                require(STATE[s1] == (ending if expect1 else "Funded") and STATE[s2]==ending, "state")
                require((c1,p1,e1) == (ok1*BUDGET,0,-ok1*BUDGET), "first balance deltas")
                require((c2,p2,e2) == (BUDGET,0,-BUDGET), "final balance deltas")
                observed[dt,act] = (STATE[s2],(c2,p2,e2))
                tag = "guard" if guarded else "original"
                rows.append([tag,name,chain,height,job,deadline,dt,act,ok1,STATE[s1],c1,p1,e1,ok2,
                             STATE[s2],c2,p2,e2])
                if name == REF:
                    old = prior.pop((variant,dt,act))
                    require((old["first_ok"],old["second_ok"],old["final"],old["client"],old["provider"],old["escrow"])
                            == (str(ok1),str(ok2),ending,"100","0","0"), "earlier 100-unit reference")
            require(len(common)==1 and len(observed)==6, name+" same starting fixture")
            for dt in (-1,0,1):
                a,b=observed[dt,"reject"],observed[dt,"claimRefund"]
                pairs.append([tag,name,dt,a[0],b[0],a[1]==b[1]])
    require(not prior and len(rows)==67 and len(pairs)==34, "coverage")
    require(sum(r[3]!=r[4] for r in pairs[1:])==20, "20 order-sensitive comparisons")
    return {"orders.csv": csvdata(rows), "pairs.csv": csvdata(pairs)}


def derive(data):
    index=json.loads((EVIDENCE/"test-index.json").read_bytes())
    src=json.loads((EVIDENCE/"sources.json").read_bytes())
    require(set(data["reference"])==set(data["with_guard"])=={REF}, "one control target")
    original = dict(data["reference"][REF])
    require(original.pop(OBSERVER) == data["orders"][REF][OBSERVER], "repeated reference")
    require(original==data["matrix"][REF], "instrumentation must preserve reference test outcomes")
    result = compare_matrix(data["matrix"],data["with_guard"][REF],index)
    result.update(orders(data,index,src))
    return result
