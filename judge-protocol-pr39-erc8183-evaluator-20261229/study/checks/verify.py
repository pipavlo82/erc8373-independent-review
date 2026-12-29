"""Check the frozen evidence, or compare a fresh offline Foundry run with it."""
import csv
import hashlib
import io
import json
import re
import sys
from pathlib import Path

BUNDLE = Path(__file__).resolve().parents[1]
FROZEN = BUNDLE / "evidence"
ROUTES = {
    # Provider, platform, evaluator retained, immediate onward payment, profile passes
    "JudgeStandard": (990000, 0, 10000, 0, 10),
    "JudgePlatform": (970000, 20000, 10000, 0, 4),
    "JudgePlatformOnly": (980000, 20000, 0, 0, 4),
    "JudgeNoFees": (1000000, 0, 0, 0, 9),
    "Deferred": (990000, 0, 10000, 0, 10),
    "Immediate": (990000, 0, 0, 10000, 4),
}
FEE = "test_theEvaluatorsFeeIsNotStuck"
PAID = {FEE, "test_aForgedYesChangesNothing", "test_aYesSentTooEarlyDoesNotUseUpTheJob",
        "test_control_aYesPaysTheProvider", "test_deadline_aYesSettlesInTheLastSecond",
        "test_theBarIsFixedOnceWorkIsDelivered"}
PROBES = PAID | {"test_control_aNoRefundsTheClient", "test_deadline_aLateNoIsRefused",
                 "test_deadline_aLateYesIsRefused", "test_deadline_theOrderInsideABlockDoesNotMatter"}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def read_log(folder, label, totals):
    raw = (folder / (label + ".log")).read_text(encoding="utf-8").split("Failing tests:")[0]
    summary = re.findall(r": (\d+) tests passed, (\d+) failed, (\d+) skipped \((\d+) total tests\)", raw)
    check(summary == [tuple(map(str, (*totals, sum(totals))))], (label, summary))
    if label in ("upstream-all", "all-proposed"):
        return
    suites = {}
    for line in raw.splitlines():
        m = re.fullmatch(r"Ran \d+ tests? for .+:(\w+)", line)
        if m:
            name = m[1]
            check(name not in suites, name)
            suites[name] = {}
            continue
        m = re.match(r"^\[(PASS|FAIL|SKIP)(?:: ([^\]]+))?\] (test_\w+)\(\)", line)
        if m:
            check(m[3] not in suites[name], (name, m[3]))
            fields = {}
            suites[name][m[3]] = m[1], m[2], fields
            continue
        m = re.fullmatch(r"  (\w+): (\w+)", line)
        if m:
            check(m[1] not in fields, m[1])
            fields[m[1]] = int(m[2]) if m[2].isdecimal() else m[2]
    check(tuple(sum(t[0] == state for s in suites.values() for t in s.values())
                for state in ("PASS", "FAIL", "SKIP")) == totals, label)
    return suites


def fee_matrix(folder):
    table = [["target", "provider", "platform", "evaluator_retained", "immediate",
              "collector_after_collection", "before_pass", "after_pass", "applicable"]]
    runs = [read_log(folder, "fees-recheck", (47, 17, 2)), read_log(folder, "fees-proposed", (64, 0, 2))]
    check(read_log(folder, "fees-default", (47, 17, 2)) == runs[0], "default differs from original")
    for suites in runs:
        check(set(suites) == {"Review" + key for key in ROUTES}, "fee targets")
    for key, (p, t, e, f, before) in ROUTES.items():
        applicable = 9 + int(e + f > 0)
        counts = []
        for patched, suites in enumerate(runs):
            tests = suites["Review" + key]
            check(set(tests) == PROBES | {"test_Review_distribution"}, key)
            fields = dict(provider=p, platform=t, evaluator=e, collector=e + f)
            if key in ("Deferred", "Immediate"):
                fields["immediate"] = f
            check(tests["test_Review_distribution"] == ("PASS", None, fields), (key, fields))
            check(p + t + e + f == 1000000, key)
            for test in PROBES:
                expected = ("PASS", None, {})
                if test == FEE and not e + f:
                    expected = ("SKIP", None, {})
                elif not patched and (t or f) and test in PAID:
                    expected = ("FAIL", f"part of the budget is missing: {p+e} != 1000000", {})
                check(tests[test] == expected, (key, test, tests[test], expected))
            counts.append(sum(tests[test][0] == "PASS" for test in PROBES))
        check(counts == [before, applicable], key)
        table.append([key, p, t, e, f, e + f, *counts, applicable])
    return table


def timing_matrix(folder):
    base = read_log(folder, "dates-recheck", (20, 0, 0))
    check(base == read_log(folder, "dates-proposed", (20, 0, 0)), "time rows changed")
    table = [["platform_bp", "answer", "seconds_from_T", "order", "terminal", "accepted",
              "interim", "final", "client", "provider", "evaluator", "treasury", "escrow"]]
    for name, bp in (("ReviewDatesStandard", 0), ("ReviewDatesPlatform", 200)):
        for answer in ("Yes", "No"):
            for when, delta in (("Before", -1), ("At", 0), ("After", 1)):
                for order in (["DecisionFirst"] if delta == -1 else ["DecisionFirst", "RefundFirst"]):
                    test = f"test_Record_{answer}_{when}_{order}"
                    paid = answer == "Yes" and delta == -1
                    final = 5 if delta >= 0 else (3 if paid else 4)
                    interim = 2 if delta >= 0 and order == "DecisionFirst" else final
                    event = {3: "JobCompleted", 4: "JobRejected", 5: "JobExpired"}[final]
                    fee = bp * 100 if paid else 0
                    row = dict(terminal=event, accepted=int(delta < 0), interim=interim, final=final,
                               client=0 if paid else 1000000, provider=990000-fee if paid else 0,
                               evaluator=10000 if paid else 0, treasury=fee, escrow=0)
                    check(base[name][test] == ("PASS", None, row), (name, test))
                    table.append([bp, answer, delta, order, *row.values()])
    return table



def full_cases(folder, label, totals):
    read_log(folder, label, totals)
    entries = {}
    suite = None
    text = (folder / (label + ".log")).read_text(encoding="utf-8")
    for line in text.splitlines():
        title = re.fullmatch(r"Ran \d+ tests? for (.+:\w+)", line)
        if title:
            suite = title[1]
        case = re.match(r"^\[(PASS|SKIP)\] (\w+\([^)]*\))", line)
        if case:
            key = (suite, case[2])
            check(suite and key not in entries, key)
            entries[key] = case[1]
    counts = tuple(sum(s == state for s in entries.values()) for state in ("PASS", "FAIL", "SKIP"))
    check(counts == totals, (label, counts))
    return entries


PINS = {
    "pr39": ("36c029632e3239602f1596df384bed2963868a0d", (448, 0, 330)),
    "master": ("8c1fd8418a6c19785ffaa6fcc0a6a2a77aa9cba4", (612, 0, 405)),
}


def check_contracts(folder, totals):
    inventory = []
    profiles = []
    for whole, profile in [("upstream-all", "upstream-profile"), ("all-proposed", "profile-proposed")]:
        inventory.append(full_cases(folder, whole, totals))
        suites = read_log(folder, profile, (31, 0, 20))
        profiles.append(suites)
        for name, outcome in [("Judge", "PASS"), ("JudgeOnArcMainnet", "SKIP"), ("ProofEvaluator8183", "SKIP")]:
            check(suites["EvaluatorProfile" + name] == {p: (outcome, None, {}) for p in PROBES}, name)
        harness = suites["EvaluatorProfileCatchesPlantedBugs"]
        check(len(harness) == 21 and all(x[0] == "PASS" for x in harness.values()), "harness")
    check(inventory[0] == inventory[1], "upstream test identities or outcomes changed")
    check(profiles[0] == profiles[1], "profile changed")
    controls = read_log(folder, "controls", (7, 0, 0))["ReviewPlanControls"]
    check(set(controls) == {"test_Plan_" + x for x in ["duplicateRecipient", "missingProvider",
          "positiveInitialBalances", "recipientOrder", "short", "wrongRecipientSameTotal",
          "wrongSplitSameTotal"]}, "controls")
    return {"fees.csv": fee_matrix(folder), "timing.csv": timing_matrix(folder)}


def csv_bytes(rows):
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(rows)
    return out.getvalue().encode()


def verify_manifest():
    names = set()
    for line in (BUNDLE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        path = (BUNDLE / name).resolve(strict=True)
        check(path.is_relative_to(BUNDLE) and path.is_file(), name)
        check(name == path.relative_to(BUNDLE).as_posix() and name not in names, name)
        names.add(name)
        check(hashlib.sha256(path.read_bytes()).hexdigest() == expected, name)
    # Ignore local scratch files at the top level. Evidence and executable inputs are inventoried.
    required = {f.relative_to(BUNDLE).as_posix() for d in [FROZEN, BUNDLE / "checks"]
                for f in d.rglob("*") if f.is_file() and "__pycache__" not in f.parts}
    required.update({".gitattributes", "README.md", "REPRODUCE.md", "UPSTREAM-LICENSE.txt", "UPSTREAM-NOTICE.txt"})
    check(names == required, ("inventory", names ^ required))
    print(f"Verified {len(names)} packaged files.")


def verify_observations(revision, folder):
    pin, totals = PINS[revision]
    check((folder / "commit.txt").read_text(encoding="ascii") == pin + "\n", "commit")
    tables = check_contracts(folder, totals)
    for name, table in tables.items():
        check(csv_bytes(table) == (FROZEN / name).read_bytes(), (revision, name))
    print(f"{revision} {pin[:8]}: full suites unchanged ({totals[0]} passed, {totals[2]} skipped). "
          "Judge 10/10, harness 21/21, fees 41/58 before and with default, 58/58 with plans, "
          "distributions 6/6, timing 20/20, controls 7/7.")


def main():
    check(len(sys.argv) in (1, 3), "Usage: python3 -IB checks/verify.py [pr39|master FRESH_DIR]")
    verify_manifest()
    summary = json.loads((FROZEN / "summary.json").read_bytes())
    for revision, (pin, totals) in PINS.items():
        record = summary["revisions"][revision]
        check(record["commit"] == pin, revision)
        check([record[k] for k in ("passed", "failed", "skipped")] == list(totals), revision)
        verify_observations(revision, FROZEN / revision)
    if len(sys.argv) == 3:
        check(sys.argv[1] in PINS, "unknown revision")
        folder = Path(sys.argv[2]).resolve(strict=True)
        check(not folder.is_relative_to(FROZEN), "fresh run must be separate")
        print("Fresh run")
        verify_observations(sys.argv[1], folder)


if __name__ == "__main__":
    main()
