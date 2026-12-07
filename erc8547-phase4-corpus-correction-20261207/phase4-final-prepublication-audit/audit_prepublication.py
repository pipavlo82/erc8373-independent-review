"""Audit Phase 4's frozen execution evidence without re-running the mutation campaign."""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from difflib import unified_diff
from hashlib import sha256
import importlib
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
from zipfile import ZipFile


ORIGINAL = "ERC8547_ERC8373_PHASE4_INDEPENDENT_ADVERSARIAL_EVIDENCE.zip"
FINAL_CORRECTION = "ERC8547_ERC8373_PHASE4_CONSISTENCY_CORRECTION_FINAL.zip"
EARLY_CORRECTION = "ERC8547_ERC8373_PHASE4_CONSISTENCY_CORRECTION.zip"
V2 = "ERC8547_PHASE4_CORPUS_CORRECTION_V2_LOCAL.zip"
MERLINI = "ERC8547_PHASE4_MERLINI_COMPARATIVE_REPLAY_LOCAL.zip"
PINS = {
    ORIGINAL: ("f2ff7d77d14f54991c027da270b1ce4c2e6883de2fcd281e9a5ce4d61be15cc1", 90),
    FINAL_CORRECTION: ("fea30747ebaf6b874cc24383010a08e25f629c063643a0c6cf74304e8f3e1041", 15),
    EARLY_CORRECTION: ("8c1d4f7db1a0e35385621c05234042c93f1daddfb525d62890affba401192ff4", 16),
    V2: ("6fadb66e39ccde8bdbd815692f5fb5d7d673abd4391cc356ea7d7e989cb3f7cf", 814),
    MERLINI: ("3ca491e0dfa9a13ff319c1e5435c59c762540e2727ddc4be98b92290ad9dde45", 72),
}
COMMIT = "0c054d7ff1b3891ad02dd4c04298e0179008c92b"
SPEC = "erc-8547-f8eb9bd.md"
SPEC_SHA = "2bc4614c9120d2d102e9cc34d350c8da19c3d3507f122914575b857385e651c3"
EXPECTED_FIELD = "anchorTimeAuthority"
EXPECTED_ID = "A-LATE-ANCHOR"
SOURCES = ("run_campaign.py", "mutation_plan.py", "oracle.py", "evaluate_run.py",
           "VECTORS.json", "EXPECTED_FREEZE.sha256", "derive_vectors.py", "keccak_reference.py", SPEC)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()


def save(path, value):
    path.write_bytes(json_bytes(value))


def rows(data):
    return [json.loads(line) for line in data.splitlines()]


def compare(expected, observed):
    result = []
    require([v["id"] for v in expected] == [r["id"] for r in observed], "Evidence ID/order")
    require(len(expected) == len({v["id"] for v in expected}), "Evidence duplicate ID")
    for v, r in zip(expected, observed, strict=True):
        require(set(v["expected"]) == set(r["observed"]), f"Evidence field set at {v['id']}")
        for field, wanted in v["expected"].items():
            actual = r["observed"][field]
            if json.dumps(wanted, sort_keys=True) != json.dumps(actual, sort_keys=True):
                result.append({"fixture": v["id"], "field": field, "expected": wanted, "observed": actual})
    return result


def archives(workspace, repo):
    audited = {}
    for name, (expected, count) in PINS.items():
        path = workspace / name
        content = path.read_bytes()
        require(digest(content) == expected, f"Outer ZIP pin {name}")
        with ZipFile(path) as archive:
            require(archive.testzip() is None, f"CRC {name}")
            members = [m.filename for m in archive.infolist() if not m.is_dir()]
            require(len(members) == len(set(members)), f"Duplicate ZIP members {name}")
            manifest = [line.split("  ", 1) for line in archive.read("SHA256SUMS").decode().splitlines()]
            exclusions = {"SHA256SUMS"}
            if name == ORIGINAL:
                # This historical manifest excludes all nested SHA256SUMS by basename.
                exclusions |= {p for p in members if PurePosixPath(p).name == "SHA256SUMS"}
                require(len(exclusions) == 4, "Original nested manifests")
            recorded = {member for _, member in manifest}
            require(len(manifest) == len(recorded) == count and recorded == set(members) - exclusions, f"Exact manifest {name}")
            for expected_member, member in manifest:
                require(digest(archive.read(member)) == expected_member, f"{name}/{member}")
        record = {"sha256": expected, "size": len(content), "crc": "PASS", "manifest_payloads": count,
                  "historical_nested_manifests_bound_by_zip_digest": sorted(exclusions - {"SHA256SUMS"})}
        if name in {ORIGINAL, FINAL_CORRECTION}:
            git_blob = f"{COMMIT}:erc8547-phase4-independent-review-20261207/{name}"
            published = subprocess.check_output(["git", "-C", str(repo), "show", git_blob])
            require(content == published, f"Different committed artifact {name}")
            record["published_commit"] = COMMIT
            record["same_as_git_blob"] = True
        audited[name] = record
    return audited


def load_runner(path):
    spec = importlib.util.spec_from_file_location("audited_run_campaign", path / "run_campaign.py")
    runner = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(path))
    try:
        spec.loader.exec_module(runner)
    finally:
        sys.path.pop(0)
    return runner


def use_actual_comparator(runner, vectors, observed):
    tests = {}
    for name, expected, actual in [
        ("baseline", vectors, observed),
        ("duplicate_documented_id", [vectors[0], *vectors], observed),
        ("duplicate_executed_id", vectors, [observed[0], *observed]),
        ("missing_executed_id", vectors, observed[1:]),
        ("unexpected_executed_id", vectors, [*observed, observed[0] | {"id": "UNEXPECTED"}]),
        ("renamed_id_same_count", vectors, [observed[0] | {"id": "UNEXPECTED"}, *observed[1:]]),
        ("reordered_ids", vectors, [observed[1], observed[0], *observed[2:]]),
    ]:
        try:
            tests[name] = {"verdict": "ACCEPT", "failures": runner.indicators(expected, actual)}
        except ValueError as exc:
            tests[name] = {"verdict": "REJECT", "diagnostic": str(exc)}
    require(tests["baseline"] == {"verdict": "ACCEPT", "failures": []}, "Baseline comparator")
    require(all(tests[name]["verdict"] == "REJECT" for name in tests if name != "baseline"), "ID gate")
    for scenario, change in [("missing_observed_field", "remove"), ("extra_observed_field", "add")]:
        copy = deepcopy(observed)
        if change == "remove":
            copy[0]["observed"].pop(EXPECTED_FIELD)
        else:
            copy[0]["observed"]["unexpected"] = "true"
        try:
            runner.indicators(vectors, copy)
        except ValueError as exc:
            tests[scenario] = {"verdict": "REJECT", "diagnostic": str(exc)}
        else:
            raise ValueError(scenario)
    return tests


def field_probes(runner, vectors, observed):
    # Corrupt exactly one field's value, preserving type where the input permits it.
    # This calls the frozen runner's actual comparator, without executing any oracle.
    probes = []
    for index, vector in enumerate(vectors):
        for field, expected in vector["expected"].items():
            if type(expected) is bool:
                wrong = not expected
            elif type(expected) is int:
                wrong = expected + 1
            elif isinstance(expected, list):
                wrong = [*expected, "audit-probe"]
            elif isinstance(expected, str):
                wrong = expected + "-audit-probe"
            else:
                wrong = "audit-probe"
            changed = observed.copy()
            changed[index] = observed[index] | {"observed": observed[index]["observed"] | {field: wrong}}
            result = runner.indicators(vectors, changed)
            exact_failure = {"fixture": vector["id"], "field": field, "expected": expected, "observed": wrong}
            probes.append({"fixture": vector["id"], "field": field, "probe_value": wrong,
                           "detected": result == [exact_failure], "actual_comparator_failures": result})
    return probes


def diff_bytes(baseline, changed, name):
    return "".join(unified_diff(baseline.decode().splitlines(keepends=True),
                                changed.decode().splitlines(keepends=True),
                                fromfile="oracle.py", tofile=f"{name}/oracle.py")).encode()


def check_campaign(v2, runner, vectors):
    source = v2.read("oracle.py")
    read_json = lambda path: json.loads(v2.read(f"complete-run/{path}"))
    ledger = read_json("MUTATION_RESULTS.json")
    summary = read_json("RUN_SUMMARY.json")
    trace = read_json("ASSERTION_MATRIX.json")
    outcome = []
    designated_by_field, killed_by_field = defaultdict(list), defaultdict(list)
    expected_ids = [r["id"] for r in vectors]
    require(summary["fixture_sha256"] == digest(v2.read("VECTORS.json")), "Campaign input pin")
    require(summary["documented_ids"] == summary["executed_ids"] == expected_ids, "Summary trace IDs")
    require([row["id"] for row in ledger] == [row[0] for row in runner.MUTATIONS], "Ledger differs from actual plan")
    require(len(ledger) == len({r["id"] for r in ledger}) == 55, "Ledger row count")
    for record, plan in zip(ledger, runner.MUTATIONS, strict=True):
        name, obligation, witness, field, before, after = plan
        prefix = f"complete-run/mutants/{name}/"
        actual_source = v2.read(prefix + "oracle.py")
        stdout = v2.read(prefix + "stdout.jsonl")
        stderr = v2.read(prefix + "stderr.txt")
        delta = v2.read(prefix + "source.diff")
        require(source.count(before.encode()) == 1 and
                actual_source == source.replace(before.encode(), after.encode(), 1) and actual_source != source,
                f"Physical edit {name}")
        require(delta == diff_bytes(source, actual_source, name), f"Diff does not reconstruct {name}")
        require(v2.read(prefix + "evaluate_run.py") == v2.read("evaluate_run.py"), f"Changed evaluator {name}")
        hashes = {"source_sha256": digest(actual_source), "diff_sha256": digest(delta),
                  "stdout_sha256": digest(stdout), "stderr_sha256": digest(stderr)}
        require(all(record[key] == value for key, value in hashes.items()), f"Recorded hashes {name}")
        require(record["command"] == ["python", "-B", "evaluate_run.py", "<frozen VECTORS.json>"]
                and record["exit_code"] == 0 and not stderr, f"Recorded process {name}")
        output = rows(stdout)
        independent = compare(vectors, output)
        require(record["executed_ids"] == expected_ids, f"Recorded vector IDs {name}")
        require(independent == runner.indicators(vectors, output) == record["failures"], f"Actual failure list {name}")
        status = "KILLED" if independent else "SURVIVED"
        require(record["status"] == status and obligation == record["intended_obligation"], f"Ledger verdict {name}")
        if witness is not None:
            label = f"{witness}/{field}"
            require(record["designated_assertion"] == label and record["designated_assertion_detected"]
                    and any(r["fixture"] == witness and r["field"] == field for r in independent), f"Designated witness {name}")
            designated_by_field[label].append(name)
        for failure in independent:
            label = f"{failure['fixture']}/{failure['field']}"
            killed_by_field[label].append(name)
        outcome.append({"id": name, "status": status, "assertion_failures": independent, "verified_hashes": hashes,
                        "designated_assertion": record["designated_assertion"], "source_diff_member": prefix + "source.diff",
                        "stdout_member": prefix + "stdout.jsonl", "recorded_process_exit": record["exit_code"]})
    reconstructed = [
        {"obligation": vector["obligation"], "fixture": vector["id"], "assertion": f"{vector['id']}/{field}",
         "expected": expected, "baseline": "PASS", "designated_mutants": designated_by_field[f"{vector['id']}/{field}"],
         "observed_mutants_detected": killed_by_field[f"{vector['id']}/{field}"]}
        for vector in vectors for field, expected in vector["expected"].items()
    ]
    require(trace == reconstructed, "Assertion trace does not reconstruct")
    counts = dict(Counter(row["status"] for row in outcome))
    require(counts == {"KILLED": 54, "SURVIVED": 1} == summary["mutation_accounting"], "Ledger totals")
    survivors = [row["id"] for row in outcome if row["status"] == "SURVIVED"]
    require(survivors == ["reversed_interval_check"], "Unexpected survivor")
    return {"counts": counts, "survivors": survivors, "matrix_rows_reconstructed": len(trace),
            "mutation_rows": outcome, "validation": "reconciled saved executions without rerunning mutants"}


def snapshot(v2, directory):
    directory.mkdir()
    for name in SOURCES:
        (directory / name).write_bytes(v2.read(name))


def verify_freeze(directory):
    for line in (directory / "EXPECTED_FREEZE.sha256").read_text().splitlines():
        expected, name = line.split("  ", 1)
        require(digest((directory / name).read_bytes()) == expected, f"Frozen dependency mismatch {name}")


def negative_controls(v2, vectors, output, baseline):
    receipts = []
    for id_, delete in (("assertion_removed", True), ("incorrect_expectation", False)):
        directory = output / id_
        snapshot(v2, directory)
        changed = deepcopy(vectors)
        fixture = next(v for v in changed if v["id"] == EXPECTED_ID)
        original = fixture["expected"][EXPECTED_FIELD]
        require(original == "false", "Negative control pin")
        if delete:
            del fixture["expected"][EXPECTED_FIELD]
        else:
            fixture["expected"][EXPECTED_FIELD] = "true"
        original_vectors = (directory / "VECTORS.json").read_bytes()
        new_vectors = json_bytes(changed)
        (directory / "VECTORS.json").write_bytes(new_vectors)
        (directory / "vectors.diff").write_bytes("".join(unified_diff(
            original_vectors.decode().splitlines(keepends=True), new_vectors.decode().splitlines(keepends=True),
            fromfile="frozen/VECTORS.json", tofile=f"{id_}/VECTORS.json")).encode())
        for repin in (False, True):
            name = "scratch-repinned" if repin else "published-freeze"
            if repin:
                freeze = directory / "EXPECTED_FREEZE.sha256"
                original_pin = f"{digest(original_vectors)}  VECTORS.json"
                source = freeze.read_bytes()
                require(source.count(original_pin.encode()) == 1, "Fixture digest in manifest")
                freeze.write_bytes(source.replace(original_pin.encode(), f"{digest(new_vectors)}  VECTORS.json".encode()))
            command = [sys.executable, "-B", "run_campaign.py", name]
            run = subprocess.run(command, cwd=directory, capture_output=True, check=False, timeout=30)
            (directory / f"{name}.stdout").write_bytes(run.stdout)
            (directory / f"{name}.stderr").write_bytes(run.stderr)
            expected_error = ("Prefrozen input changed: VECTORS.json" if not repin else
                              f"{EXPECTED_ID} returned unexpected fields" if delete else
                              f"'fixture': '{EXPECTED_ID}', 'field': '{EXPECTED_FIELD}', 'expected': 'true', 'observed': 'false'")
            require(run.returncode != 0 and expected_error.encode() in run.stderr, f"Undetected {id_}/{name}")
            require(not (directory / name / "mutants").exists(), "Probe should stop before mutations")
            receipts.append({"probe": id_, "gate": name, "command": command[1:], "cwd": id_,
                             "exit_code": run.returncode, "diagnostic": expected_error,
                             "stderr_sha256": digest(run.stderr), "fixture": EXPECTED_ID, "field": EXPECTED_FIELD})

    # Additional source control for the traceability caveat. A planned matrix
    # cannot detect a comparator that silently skips exactly one assertion.
    directory = output / "comparison_skipped_in_runner"
    snapshot(v2, directory)
    source = (directory / "run_campaign.py").read_bytes()
    anchor = b"        for field, expected in expect.items():\n"
    require(source.count(anchor) == 1, "Comparator mutation anchor")
    modified = source.replace(anchor, anchor + (
        f'            if definition["id"] == "{EXPECTED_ID}" and field == "{EXPECTED_FIELD}":\n'
        f'                continue\n').encode(), 1)
    (directory / "run_campaign.py").write_bytes(modified)
    delta = unified_diff(source.decode().splitlines(keepends=True), modified.decode().splitlines(keepends=True),
                         fromfile="frozen/run_campaign.py", tofile="scratch/run_campaign.py")
    (directory / "runner.diff").write_bytes("".join(delta).encode())
    mutated = load_runner(directory)
    require(mutated.indicators(vectors, baseline) == [], "Skipping comparison should not fail clean data")
    missed = [p for p in field_probes(mutated, vectors, baseline) if not p["detected"]]
    require(len(missed) == 1 and missed[0]["fixture"] == EXPECTED_ID and missed[0]["field"] == EXPECTED_FIELD,
            "The independent per-assertion audit did not identify the skipped comparison")
    receipts.append({"probe": "comparison_skipped_in_runner", "ungated_clean_comparison_accepted": True,
                     "independent_comparison_probe_rejected": True, "missed_probes": missed,
                     "scratch_runner_sha256": digest(modified)})
    return receipts


def external_archive_check(v2, comparison):
    prefix = "inputs/independent-v2/"
    for path in ("VECTORS.json", "oracle.py", "EXPECTED_FREEZE.sha256", SPEC,
                 "complete-run/ASSERTION_MATRIX.json", "complete-run/RUN_SUMMARY.json", "complete-run/MUTATION_RESULTS.json"):
        require(v2.read(path) == comparison.read(prefix + path), f"Comparative archived fixture drift {path}")
    corpus = comparison.read("inputs/external-corpus/binding-authority-candidates.json")
    require(digest(corpus) == "ef1f5c7133ff4cacfdc5a029eb232eece069d24aab5982afe4507c342699563a", "Merlini corpus")
    external = json.loads(corpus)["cases"]
    result = json.loads(comparison.read("logs/comparative-baseline.stdout"))
    ids = [case["id"] for case in external]
    require(len(ids) == len(set(ids)) == 17 and result["declared_ids"] == ids == result["executed_ids"], "Comparative trace")
    expected_rows = [(case["id"], field, value) for case in external for field, value in case["expected"].items()]
    actual_rows = [(row["id"], row["field"], row["observed"]) for row in result["assertions"] if row["match"]]
    require(expected_rows == actual_rows and len(expected_rows) == 24, "Comparative pinned field count")
    adapter = comparison.read("compare_external.py")
    require(b'def reference_for(bindings, second, key):' in adapter and b'return max(recorded)[1] if recorded else None' in adapter,
            "Reinspect adapter selection")
    return {"ids": ids, "assertions": 24, "external_corpus_sha256": digest(corpus), "adapter_sha256": digest(adapter),
            "selection_assumption": "latest supplied binding of the tested key anchored by each query timestamp; explicit reference per query",
            "time_projection": "timestamp only; no same-second transaction/log ordering",
            "frozen_independent_baseline_and_matrix_sha_equal": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("publication_repo", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    workspace, output = args.workspace.resolve(), args.output.resolve()
    archive_records = archives(workspace, args.publication_repo)
    output.mkdir()
    with ZipFile(workspace / V2) as v2, ZipFile(workspace / MERLINI) as merlini:
        require(digest(v2.read(SPEC)) == SPEC_SHA, "Pinned draft bytes")
        vectors = json.loads(v2.read("VECTORS.json"))
        observed = rows(v2.read("complete-run/baseline/stdout.jsonl"))
        require(compare(vectors, observed) == [] and v2.read("complete-run/baseline/stdout.jsonl")
                == v2.read("complete-run/optimized/stdout.jsonl"), "Frozen baselines")
        summary = json.loads(v2.read("complete-run/RUN_SUMMARY.json"))
        for lane in ("baseline", "optimized"):
            require(summary[lane]["exit_code"] == 0 and not summary[lane]["failures"]
                    and digest(v2.read(f"complete-run/{lane}/stdout.jsonl")) == summary[lane]["stdout_sha256"]
                    and v2.read(f"complete-run/{lane}/oracle.py") == v2.read("oracle.py")
                    and v2.read(f"complete-run/{lane}/evaluate_run.py") == v2.read("evaluate_run.py"), f"Frozen {lane}")
        directory = output / "archived_runner"
        snapshot(v2, directory)
        verify_freeze(directory)
        runner = load_runner(directory)
        guards = use_actual_comparator(runner, vectors, observed)
        probes = field_probes(runner, vectors, observed)
        require(len(probes) == 250 and all(row["detected"] for row in probes), "Comparison coverage")
        save(output / "COMPARISON_PROBES.json", {"gates": guards, "single_field_probes": probes})
        save(output / "MUTATION_RECONCILIATION.json", check_campaign(v2, runner, vectors))
        controls = negative_controls(v2, vectors, output, observed)
        comparative = external_archive_check(v2, merlini)
    save(output / "AUDIT_SUMMARY.json", {
        "archives": archive_records, "exact_frozen_ids": len(vectors), "actual_comparator_probes_passed": len(probes),
        "runner_source_sha256": digest((directory / "run_campaign.py").read_bytes()),
        "negative_controls": controls, "comparative": comparative,
        "interval": {"draft_sha256": SPEC_SHA, "result": "UNSPECIFIED_MALFORMED_INTERVAL_HANDLING",
                     "classification": "SURVIVED_UNTESTED_LOCAL_POLICY", "mutant": "reversed_interval_check",
                     "draft_source": "ethereum/ERCs f8eb9bd0d43b8a56b39540de5308965097fbc690 ERCS/erc-8547.md"},
        "verdict": "READY_FOR_SCOPED_PUBLICATION_WITH_AUDIT_ADDENDUM", "production": "HOLD",
    })
    print("Archive hashes and manifests: 5/5. Frozen ID equality: 74/74. Actual runner comparisons: 250/250.")
    print("Saved physical mutation evidence: 54 kills and one retained survivor. Campaign was not re-executed.")
    print("Four native negative-control invocations rejected. Independent probe detects a skipped comparison.")


if __name__ == "__main__":
    main()
