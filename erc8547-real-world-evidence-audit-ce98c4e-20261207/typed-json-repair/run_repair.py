"""Run only the typed repair lanes and compare against historical denominators."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from run_offline import execute  # noqa: E402

NAMES = {
    "repaired-baseline": ["independent_verify.py", "/evidence"],
    "repaired-historical-mutations": ["replay_mutations.py"],
    "numeric-controls": ["numeric_controls.py"],
}


def require(condition, name):
    if not condition:
        raise RuntimeError(name)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def normalized_mutations(raw):
    rows = json.loads(raw)
    for item in rows["mutants"]:
        if item["id"] == "ots_trailing_byte":
            item["publisher_stderr"] = re.sub(r"/tmp/tmp[a-z0-9_]+/evidence/verify\.py",
                                               "/tmp/<scratch>/evidence/verify.py", item["publisher_stderr"])
    return rows


def structured_bytes(rows):
    return json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()


def reconcile(logs):
    baseline = (logs / "repaired-baseline.stdout").read_bytes()
    require(baseline == (ROOT / "logs/independent-exact.stdout").read_bytes(), "repaired baseline differs")
    decoded = json.loads(baseline)
    require(decoded["summary"] == {"executed": 164, "failed": [], "missing": [], "unexpected": []},
            "baseline assertion counts")
    old = normalized_mutations((ROOT / "logs/mutation-run.stdout").read_bytes())
    new = normalized_mutations((logs / "repaired-historical-mutations.stdout").read_bytes())
    require(structured_bytes(old) == structured_bytes(new), "historical mutant rows differ")
    require(len(new["mutants"]) == len({row["id"] for row in new["mutants"]}) == 26, "mutation identities")
    counts = Counter(row["classification"] for row in new["mutants"])
    require(counts == {"DETECTED_BY_ASSERTIONS": 25, "EXPECTED_SURVIVOR_NOT_COMMITTED": 1}, "historical mutation counts")
    survivor = next(row for row in new["mutants"] if row["classification"] == "EXPECTED_SURVIVOR_NOT_COMMITTED")
    require(survivor["id"] == "unordered_signed_record_rows" and survivor["independent_exit"] == 0, "row-order survivor")
    controls = json.loads((logs / "numeric-controls.stdout").read_bytes())
    require(len(controls["paired_controls"]) == 4 and len(controls["physical_controls"]) == 2, "numeric control counts")
    return {
        "baseline": {"executed": 164, "byte_identical": True, "stdout_sha256": digest(baseline)},
        "historical_mutations": {"detected": 25, "crashes": 0, "survivor": survivor["id"],
                                 "row_values_match": True, "normalized_field": "publisher OTS traceback anonymous scratch directory"},
        "numeric": {"paired_controls": len(controls["paired_controls"]),
                    "physical_controls": [{key: row[key] for key in ("id", "witness", "source_sha256", "mutant_sha256",
                                                                    "original_assertion", "repaired_assertion")} |
                                          {"original_exit": row["original"]["exit"], "repaired_exit": row["repaired"]["exit"]}
                                          for row in controls["physical_controls"]]},
        "source": {"original_sha256": digest((ROOT / "independent_verify.py").read_bytes()),
                   "repaired_sha256": digest((HERE / "independent_verify.py").read_bytes())},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--deps", type=Path, default=ROOT / "deps")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compare-frozen-repair", action="store_true")
    args = parser.parse_args()
    logs = args.output.resolve()
    logs.mkdir(parents=True, exist_ok=False)
    for name, (script, *parameters) in NAMES.items():
        command = ["env", "PYTHONPATH=/deps:/audit", "python", "-B", "/audit/typed-json-repair/" + script, *parameters]
        result = execute(name, command, ROOT / "source", args.deps.resolve(), logs)
        require(result["exit"] == 0 and not (logs / (name + ".stderr")).read_bytes(), f"{name}: runner failure")
        placeholders = {"/evidence,readonly": "$EVIDENCE_INPUT", "/deps,readonly": "$PYTHON_DEPENDENCIES", "/audit,readonly": "$AUDIT_ROOT"}
        argv = []
        for arg in result["argv"]:
            if arg.startswith("type=bind,source="):
                target = arg.split(",target=", 1)[1]
                arg = f"type=bind,source={placeholders[target]},target={target}"
            argv.append(arg)
        result["argv"] = argv
        (logs / (name + ".command.json")).write_bytes((json.dumps(result, indent=2) + "\n").encode())
    summary = reconcile(logs)
    serialized = (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode()
    (logs / "REPAIR_REPLAY_RESULTS.json").write_bytes(serialized)
    if args.compare_frozen_repair:
        previous = HERE / "replay"
        require((previous / "REPAIR_REPLAY_RESULTS.json").read_bytes() == serialized, "repair reconciliation differs")
        for name in NAMES:
            if name == "repaired-historical-mutations":
                require(structured_bytes(normalized_mutations((logs / (name + ".stdout")).read_bytes())) ==
                        structured_bytes(normalized_mutations((previous / (name + ".stdout")).read_bytes())), "historical mutation replay differs")
            else:
                require((logs / (name + ".stdout")).read_bytes() ==
                        (previous / (name + ".stdout")).read_bytes(), name + " replay differs")
    print(serialized.decode(), end="")


if __name__ == "__main__":
    main()
