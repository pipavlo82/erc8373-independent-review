from __future__ import annotations

import difflib
import hashlib
import importlib.util
import json
import shutil
import tempfile
from pathlib import Path

import targeted_replay as oracle


ROOT = Path(__file__).resolve().parent
TARGETED_IDS = oracle.EVENT_IDS + oracle.SIGNING_IDS
CYCLE_ROWS = [row for row in oracle.CASES if row["id"].startswith("cycle_")]
TARGETED_ROWS = oracle.selected_rows(TARGETED_IDS)


def expected_for(row, actual_row):
    if "events" in row["input"]:
        return oracle.independent_announcement(row["input"], oracle.actual_crypto(actual_row))
    return oracle.independent_signing(row["input"])


def check_targeted():
    actual = oracle.run_actual(TARGETED_ROWS)
    actual_by_id = {row["id"]: row for row in actual["rows"]}
    mismatches = []
    for row in TARGETED_ROWS:
        expected = expected_for(row, actual_by_id[row["id"]])
        observed = actual_by_id[row["id"]]["actual"]
        for field in ("decision", "selected", "key0", "reason"):
            if observed.get(field) != expected.get(field):
                mismatches.append({"id": row["id"], "field": field,
                                   "expected": expected.get(field),
                                   "observed": observed.get(field)})
    return {
        "cases": len(TARGETED_ROWS),
        "pq_companion_calls": actual["call_count"],
        "oracle_mismatches": mismatches,
        "status": "PASS" if not mismatches and actual["exit"] == 0 else "FAIL",
    }


def check_cycles():
    actual = oracle.run_actual(CYCLE_ROWS)
    actual_by_id = {row["id"]: row for row in actual["rows"]}
    rows = []
    mismatches = []
    for row in CYCLE_ROWS:
        event = row["input"]["events"][0]
        expected_state, expected_binding, expected_reason = oracle.independent_resolution(row["input"], event)
        observed_event = actual_by_id[row["id"]]["actual"]["events"][0]
        observed = {
            "state": observed_event.get("state"),
            "binding": observed_event.get("binding"),
            "reason": observed_event.get("reason"),
        }
        expected = {
            "state": expected_state,
            "binding": expected_binding and expected_binding["id"],
            "reason": "valid_companion" if expected_state == "in_force" else expected_reason,
        }
        if observed != expected:
            mismatches.append({"id": row["id"], "expected": expected, "observed": observed})
        rows.append({"id": row["id"], "time": event["time"], "expected": expected,
                     "observed": observed})
    return {
        "cases": len(CYCLE_ROWS),
        "pq_companion_calls": actual["call_count"],
        "rows": rows,
        "mismatches": mismatches,
        "status": "PASS" if not mismatches and actual["exit"] == 0 else "FAIL",
    }


def load_mutant(mutated_source):
    with tempfile.TemporaryDirectory(prefix="erc8553-premature-lift-") as tmp:
        root = Path(tmp)
        source_path = root / "targeted_replay.py"
        source_path.write_text(mutated_source, encoding="utf-8")
        shutil.copytree(oracle.SUPPORT, root / "support")
        spec = importlib.util.spec_from_file_location("premature_lift_mutant", source_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return [
            {
                "id": row["id"],
                "expected": module.independent_resolution(row["input"], row["input"]["events"][0]),
            }
            for row in CYCLE_ROWS
        ]


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def original_defect_record():
    original_path = ROOT.parent / "original_extracted" / "targeted_replay.py"
    if not original_path.exists():
        return json.loads((ROOT / "ORIGINAL_ORACLE_DEFECT.json").read_text(encoding="utf-8"))
    original = load_module(original_path, "original_targeted_replay")
    original_cases = {row["id"]: row["input"] for row in original.CASES}
    rows = []
    for case_id in ("cycle_two_250", "cycle_two_260", "cycle_two_279", "cycle_two_280"):
        state = original_cases[case_id]
        rows.append({"id": case_id,
                     "original_oracle": original.independent_resolution(state, state["events"][0])})
    return {
        "source_sha256": hashlib.sha256(original_path.read_bytes()).hexdigest(),
        "rows": rows,
        "finding": "The original independent oracle returned in_force B before the concrete recovery successor activation at B=280 for the first three cases."
    }


def check_mutation():
    source = (ROOT / "targeted_replay.py").read_text(encoding="utf-8")
    old = 'if successor["B"] <= time), default=-1)'
    new = '), default=-1)'
    if source.count(old) != 1:
        raise AssertionError(f"unexpected mutation anchor count {source.count(old)}")
    mutated = source.replace(old, new, 1)
    baseline = {row["id"]: row["expected"]
                for row in load_mutant(source)}
    mutant = {row["id"]: row["expected"]
              for row in load_mutant(mutated)}
    witnesses = []
    for case_id in ("cycle_two_250", "cycle_two_260", "cycle_two_279", "cycle_two_280"):
        if baseline[case_id] != mutant[case_id]:
            witnesses.append({"id": case_id, "baseline": baseline[case_id],
                              "mutant": mutant[case_id]})
    diff = "".join(difflib.unified_diff(source.splitlines(True), mutated.splitlines(True),
                                        fromfile="targeted_replay.py",
                                        tofile="premature_lift_mutant/targeted_replay.py",
                                        n=3))
    return {
        "mutation_id": "O2_PREMATURE_RECOVERY_LIFT_BEFORE_ACTIVATION",
        "source_diff": diff,
        "healthy_positive_control": {
            "id": "cycle_two_280",
            "baseline": baseline["cycle_two_280"],
            "mutant": mutant["cycle_two_280"],
            "unchanged": baseline["cycle_two_280"] == mutant["cycle_two_280"],
        },
        "semantic_witnesses": witnesses,
        "classification": "SEMANTIC_KILL" if len(witnesses) == 3 else "SURVIVED",
        "crash": False,
    }


def main():
    targeted = check_targeted()
    cycles = check_cycles()
    mutation = check_mutation()
    original_defect = original_defect_record()
    support_cases = oracle.SUPPORT / "CASES.json"
    output = {
        "scope": "additive acceptance repair for independent_resolution recovery-lift activation binding",
        "original_zip_sha256": "e257ec9ed919d3fa2d90c112c5109c2ce5c76ce0aed3b4e17a3bbce82162e2cd",
        "support_cases_sha256": hashlib.sha256(support_cases.read_bytes()).hexdigest(),
        "targeted_40": targeted,
        "cycle_42": cycles,
        "premature_lift_mutation": mutation,
        "original_oracle_defect": original_defect,
        "overall": "PASS" if targeted["status"] == "PASS" and cycles["status"] == "PASS" and mutation["classification"] == "SEMANTIC_KILL" else "FAIL",
    }
    (ROOT / "ACCEPTANCE_REPAIR_RESULTS.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "CYCLE_REGRESSION_RESULTS.json").write_text(json.dumps(cycles, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "PREMATURE_LIFT_MUTATION.json").write_text(json.dumps(mutation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (ROOT / "ORIGINAL_ORACLE_DEFECT.json").write_text(json.dumps(original_defect, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"overall": output["overall"], "targeted": targeted["status"],
                      "cycles": cycles["status"], "mutation": mutation["classification"]}))


if __name__ == "__main__":
    main()
