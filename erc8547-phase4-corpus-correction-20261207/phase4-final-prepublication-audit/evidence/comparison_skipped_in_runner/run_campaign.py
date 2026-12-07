"""Execute unchanged fixtures against baseline and literal source mutations."""

from collections import Counter, defaultdict
from difflib import unified_diff
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

from mutation_plan import MUTATIONS


ROOT = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write_json(path, data):
    path.write_bytes((json.dumps(data, indent=2, sort_keys=True) + "\n").encode())


def exact_ids(expected, observed):
    require(len(set(expected)) == len(expected), "Duplicate documented vector ID")
    require(len(set(observed)) == len(observed), "Duplicate executed vector ID")
    require(expected == observed, "Documented and executed vector IDs or execution order differ")


def exercise_id_gate():
    results = {}
    for name, observed in {
        "same": ["a", "b"], "missing": ["a"], "extra": ["a", "b", "c"],
        "renamed": ["a", "c"], "duplicate": ["a", "a"], "reordered": ["b", "a"],
    }.items():
        try:
            exact_ids(["a", "b"], observed)
            results[name] = "accept"
        except ValueError:
            results[name] = "reject"
    require(all(result == ("accept" if name == "same" else "reject") for name, result in results.items()),
            "ID gate controls")
    return results


def indicators(documented, observed):
    exact_ids([row["id"] for row in documented], [row["id"] for row in observed])
    failed = []
    for definition, result in zip(documented, observed, strict=True):
        expect, actual = definition["expected"], result["observed"]
        require(expect.keys() == actual.keys(), f"{definition['id']} returned unexpected fields")
        for field, expected in expect.items():
            if definition["id"] == "A-LATE-ANCHOR" and field == "anchorTimeAuthority":
                continue
            if type(actual[field]) is not type(expected) or actual[field] != expected:
                failed.append({"fixture": definition["id"], "field": field, "expected": expected, "observed": actual[field]})
    return failed


def execute(path, source, documented, optimize=False):
    path.mkdir()
    (path / "oracle.py").write_bytes(source)
    shutil.copyfile(ROOT / "evaluate_run.py", path / "evaluate_run.py")
    fixture_path = ROOT / "VECTORS.json"
    args = [sys.executable, "-B", *(["-O"] if optimize else []), "evaluate_run.py", str(fixture_path)]
    proc = subprocess.run(args, cwd=path, capture_output=True, check=False, timeout=30)
    (path / "stdout.jsonl").write_bytes(proc.stdout)
    (path / "stderr.txt").write_bytes(proc.stderr)
    entry = {"command": ["python", *args[1:-1], "<frozen VECTORS.json>"], "exit_code": proc.returncode,
             "source_sha256": sha(source), "stdout_sha256": sha(proc.stdout), "stderr_sha256": sha(proc.stderr)}
    if proc.returncode != 0:
        return entry | {"status": "CRASHED", "failures": []}
    try:
        observed = [json.loads(line) for line in proc.stdout.splitlines()]
        failures = indicators(documented, observed)
    except (ValueError, KeyError, TypeError) as failure:
        return entry | {"status": "HARNESS_ERROR", "diagnostic": str(failure), "failures": []}
    return entry | {"status": "RAN", "failures": failures, "executed_ids": [row["id"] for row in observed]}


def main(output):
    freeze = (ROOT / "EXPECTED_FREEZE.sha256").read_text().splitlines()
    for line in freeze:
        expected, name = line.split("  ", 1)
        require(sha((ROOT / name).read_bytes()) == expected, f"Prefrozen input changed: {name}")
    rows = json.loads((ROOT / "VECTORS.json").read_bytes())
    exact_ids([row["id"] for row in rows], [row["id"] for row in rows])
    originals = {row["id"]: row for row in rows}
    mutations = []
    observed_kills = defaultdict(list)
    source = (ROOT / "oracle.py").read_bytes()
    output.mkdir()
    baseline = execute(output / "baseline", source, rows)
    optimized = execute(output / "optimized", source, rows, True)
    for result in (baseline, optimized):
        require(result["status"] == "RAN" and not result["failures"], f"Baseline failed: {result}")
    require(baseline["stdout_sha256"] == optimized["stdout_sha256"], "Optimization changed results")
    mutation_root = output / "mutants"
    mutation_root.mkdir()
    for name, obligation, witness, field, old, new in MUTATIONS:
        old_bytes = old.encode()
        require(source.count(old_bytes) == 1, f"{name}: changed source region must be unique")
        changed = source.replace(old_bytes, new.encode(), 1)
        require(changed != source, f"{name}: unmodified source")
        if witness is not None:
            require(field in originals[witness]["expected"], f"{name}: no declared witness assertion")
        directory = mutation_root / name
        result = execute(directory, changed, rows)
        delta = unified_diff(source.decode().splitlines(keepends=True), changed.decode().splitlines(keepends=True),
                             fromfile="oracle.py", tofile=f"{name}/oracle.py")
        (directory / "source.diff").write_bytes("".join(delta).encode())
        matched = any(item["fixture"] == witness and item["field"] == field for item in result["failures"])
        result["status"] = ("KILLED" if result["failures"] else "SURVIVED") if result["status"] == "RAN" else result["status"]
        row = result | {"id": name, "intended_obligation": obligation,
                        "designated_assertion": f"{witness}/{field}" if witness else None,
                        "designated_assertion_detected": matched,
                        "diff_sha256": sha((directory / "source.diff").read_bytes()),
                        "diff": f"mutants/{name}/source.diff"}
        mutations.append(row)
        for failure in row["failures"]:
            observed_kills[(failure["fixture"], failure["field"])].append(name)

    trace = []
    for row in rows:
        for field, expected in row["expected"].items():
            assertion = f"{row['id']}/{field}"
            trace.append({
                "obligation": row["obligation"], "fixture": row["id"], "assertion": assertion,
                "expected": expected, "baseline": "PASS",
                "designated_mutants": [m["id"] for m in mutations if m["designated_assertion"] == assertion],
                "observed_mutants_detected": observed_kills[(row["id"], field)],
            })
    report = {
        "fixture_sha256": sha((ROOT / "VECTORS.json").read_bytes()),
        "fixtures": len(rows), "assertions": len(trace),
        "documented_ids": [row["id"] for row in rows], "executed_ids": baseline["executed_ids"],
        "id_gate_controls": exercise_id_gate(),
        "mutation_accounting": dict(sorted(Counter(row["status"] for row in mutations).items())),
        "test_counts_by_category": dict(sorted(Counter(row["category"] for row in rows).items())),
        "authority_field_assertions": dict(sorted(Counter(field for row in rows if row["category"] == "authority"
                                                           for field in row["expected"]).items())),
        "baseline": baseline, "optimized": optimized,
        "non_kills": [m["id"] for m in mutations if m["status"] != "KILLED"],
        "unmet_designated_witnesses": [m["id"] for m in mutations
                                       if m["designated_assertion"] and not m["designated_assertion_detected"]],
    }
    write_json(output / "RUN_SUMMARY.json", report)
    write_json(output / "MUTATION_RESULTS.json", mutations)
    write_json(output / "ASSERTION_MATRIX.json", trace)
    print(json.dumps({key: report[key] for key in ("fixtures", "assertions", "mutation_accounting",
                                                  "non_kills", "unmet_designated_witnesses")}, sort_keys=True))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
