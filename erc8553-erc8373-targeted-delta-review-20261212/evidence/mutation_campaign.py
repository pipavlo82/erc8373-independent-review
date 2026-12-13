from __future__ import annotations

import difflib
import json
from pathlib import Path

from targeted_replay import SUPPORT, EVENT_IDS, SIGNING_IDS, CASES, independent_announcement
from targeted_replay import independent_signing, run_actual, selected_rows


ROOT = Path(__file__).resolve().parent
SOURCE = (SUPPORT / "model.py").read_text(encoding="utf-8")
ROWS = selected_rows(EVENT_IDS + SIGNING_IDS)


def replace_once(source, old, new):
    if source.count(old) != 1:
        raise AssertionError(f"replacement count for {old!r}: {source.count(old)}")
    return source.replace(old, new, 1)


MUTATIONS = [
    {
        "id": "O1_IGNORE_UNRESOLVED_ANNOUNCEMENT",
        "obligation": "O1",
        "old": "if choice and any(p is None or p[1:]<tuple(choice['position'][1:]) for p in unknown) and mode=='hold':",
        "new": "if choice and any(p is None or p[1:]<tuple(choice['position'][1:]) for p in unknown) and False and mode=='hold':",
        "witness": ["early_unknown", "pending_before_known"],
        "expected_kill": "semantic",
    },
    {
        "id": "O2_EXCLUDE_INCLUSIVE_TERMINAL_BOUNDARY",
        "obligation": "O2",
        "old": "terminal=[v for v in x['terminal'] if v['at']<=t and v['authority']!='refuted']",
        "new": "terminal=[v for v in x['terminal'] if v['at']<t and v['authority']!='refuted']",
        "witness": ["terminal_equal", "same_time_terminal_later_log"],
        "expected_kill": "semantic",
    },
    {
        "id": "O3_BYPASS_HISTORY_COMPLETENESS",
        "obligation": "O3",
        "old": "if not x['history']:return None,None,'terminal_history_unverifiable',None",
        "new": "if False and not x['history']:return None,None,'terminal_history_unverifiable',None",
        "witness": ["terminal_history"],
        "expected_kill": "semantic",
    },
    {
        "id": "O3_ACCEPT_CONFLICTING_POSITION",
        "obligation": "O3",
        "old": "if pos in records and records[pos]!=e:block='inconsistent_positions'",
        "new": "if False and pos in records and records[pos]!=e:block='inconsistent_positions'",
        "witness": ["position_conflict"],
        "expected_kill": "semantic",
    },
    {
        "id": "O4_ALLOW_PREDECESSOR_KEY_REUSE",
        "obligation": "O4",
        "old": "if b['key']==prior['key']:rec='refused_predecessor_key';continue",
        "new": "if False and b['key']==prior['key']:rec='refused_predecessor_key';continue",
        "witness": ["same_material"],
        "expected_kill": "semantic",
    },
    {
        "id": "O5_SIGN_CHANGED_DIGEST",
        "obligation": "O5",
        "old": "elif op in ('change_fee','different_digest'):msg='replaced'",
        "new": "elif op in ('change_fee','different_digest'):msg='call'",
        "witness": ["sign_fee_replacement", "sign_double_request"],
        "expected_kill": "semantic",
    },
    {
        "id": "O5_ALLOW_TWO_RESERVATIONS",
        "obligation": "O5",
        "old": "race=op=='race'",
        "new": "race=False",
        "witness": ["sign_concurrent"],
        "expected_kill": "semantic",
    },
]


def expected_fields(case, actual_row):
    if "events" in case["input"]:
        valid = {item["event"]: item["valid"] for item in actual_row.get("crypto", [])}
        return independent_announcement(case["input"], valid)
    return independent_signing(case["input"])


def changed_fields(observed, expected):
    return [field for field in ("decision", "selected", "key0", "reason")
            if observed.get(field) != expected.get(field)]


def main():
    baseline = run_actual(ROWS)
    if baseline["exit"]:
        raise SystemExit(baseline)
    baseline_by_id = {row["id"]: row for row in baseline["rows"]}
    ledger = []
    for mutation in MUTATIONS:
        mutated = replace_once(SOURCE, mutation["old"], mutation["new"])
        actual = run_actual(ROWS, mutated.encode())
        record = {
            "id": mutation["id"],
            "obligation": mutation["obligation"],
            "witness": mutation["witness"],
            "expected_kill": mutation["expected_kill"],
            "source_diff": "".join(difflib.unified_diff(
                SOURCE.splitlines(True), mutated.splitlines(True),
                fromfile="model.py", tofile=f"{mutation['id']}/model.py", n=3)),
            "exit": actual["exit"],
            "actual": {},
            "changed_fields": {},
        }
        if actual["exit"]:
            record["classification"] = "CRASH"
            record["stderr"] = actual["stderr"]
        else:
            actual_by_id = {row["id"]: row for row in actual["rows"]}
            for case_id in mutation["witness"]:
                observed = actual_by_id[case_id]["actual"]
                expected = expected_fields(
                    next(row for row in ROWS if row["id"] == case_id),
                    baseline_by_id[case_id],
                )
                record["actual"][case_id] = {
                    "decision": observed.get("decision"),
                    "selected": observed.get("selected"),
                    "reason": observed.get("reason"),
                }
                record["changed_fields"][case_id] = changed_fields(observed, expected)
            all_changed = False
            for row in ROWS:
                expected = expected_fields(row, baseline_by_id[row["id"]])
                observed = {x["id"]: x for x in actual["rows"]}[row["id"]]["actual"]
                if changed_fields(observed, expected):
                    all_changed = True
                    break
            record["classification"] = "SEMANTIC_KILL" if all_changed else "SURVIVED"
        ledger.append(record)
    # The new-seed obligation cannot be physically replayed against the frozen
    # model because the corpus exposes only key labels, not seed identity.
    ledger.append({
        "id": "O4_REUSED_SEED_WITH_NEW_KEY",
        "obligation": "O4",
        "witness": ["old_material_return"],
        "classification": "NOT_RUN",
        "reason": "The frozen input schema has priorCompromise/key labels but no seed identity or derivation context. A physical mutation would test a different input contract.",
    })
    out = {
        "campaign": "targeted O1-O5 physical mutations against the frozen implementation model",
        "baseline_rows": len(ROWS),
        "results": ledger,
        "counts": {k: sum(1 for row in ledger if row["classification"] == k)
                   for k in ("SEMANTIC_KILL", "DIAGNOSTIC_ONLY", "SURVIVED", "CRASH", "EQUIVALENT", "NOT_RUN")},
    }
    (ROOT / "MUTATION_REPORT.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out["counts"]))


if __name__ == "__main__":
    main()
