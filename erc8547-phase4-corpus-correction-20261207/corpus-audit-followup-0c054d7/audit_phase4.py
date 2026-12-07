"""Reproduce the Phase 4 corpus audit using the frozen Git objects and local copies."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from difflib import unified_diff
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path, PurePosixPath
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


HERE = Path(__file__).resolve().parent
PIN = "0c054d7ff1b3891ad02dd4c04298e0179008c92b"
PREFIX = "erc8547-phase4-independent-review-20261207"
ORIGINAL = "ERC8547_ERC8373_PHASE4_INDEPENDENT_ADVERSARIAL_EVIDENCE.zip"
CORRECTION = "ERC8547_ERC8373_PHASE4_CONSISTENCY_CORRECTION_FINAL.zip"
EXPECTED_ZIPS = {
    ORIGINAL: "f2ff7d77d14f54991c027da270b1ce4c2e6883de2fcd281e9a5ce4d61be15cc1",
    CORRECTION: "fea30747ebaf6b874cc24383010a08e25f629c063643a0c6cf74304e8f3e1041",
}
ORACLE = "independent_authority_oracle.py"
DOCUMENTED = "INDEPENDENT_AUTHORITY_VECTORS.json"
ORIGINAL_RESULT = "results/authority-oracle.json"
SPEC_MEMBER = "raw/revisions/f8eb9bd0d43b8a56b39540de5308965097fbc690-erc-8547.md"
SPEC_SHA = "2bc4614c9120d2d102e9cc34d350c8da19c3d3507f122914575b857385e651c3"
FIELDS = ("anchorTimeAuthority", "currentAuthority")

PROBE = """
import json, runpy, sys
from pathlib import Path
source, inputs_path, output_path = map(Path, sys.argv[1:])
calls = []
def capture(frame, event, arg):
    if event == 'call' and frame.f_code.co_name == 'authority':
        if Path(frame.f_code.co_filename) == source:
            calls.append(frame.f_locals['inp'])
sys.setprofile(capture)
try:
    runpy.run_path(str(source), run_name='__main__')
finally:
    sys.setprofile(None)
authority = runpy.run_path(str(source))['authority']
controls = json.loads(inputs_path.read_bytes())
result = {'calls': calls, 'controls': {c['id']: authority(c['input']) for c in controls}}
output_path.write_bytes(json.dumps(result, sort_keys=True).encode('utf-8'))
"""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def digest(data: bytes) -> str:
    return sha256(data).hexdigest()


def git(repo: Path, *args: str) -> bytes:
    return subprocess.check_output(["git", "-C", str(repo), *args])


def read_manifest(data: bytes) -> dict[str, str]:
    result = {}
    for line in data.decode("utf-8").splitlines():
        value, path = line.split("  ", 1)
        require(path not in result, f"Duplicate manifest entry {path}")
        result[path] = value
    return result


def verified_members(data: bytes, name: str) -> tuple[dict[str, bytes], dict]:
    with ZipFile(BytesIO(data)) as archive:
        require(archive.testzip() is None, f"CRC {name}")
        names = [entry.filename for entry in archive.infolist() if not entry.is_dir()]
        require(len(names) == len(set(names)), f"Duplicate ZIP names in {name}")
        members = {entry: archive.read(entry) for entry in names}
    manifest = read_manifest(members["SHA256SUMS"])
    nested = {}
    if name == ORIGINAL:
        # The historical root manifest excludes three nested manifests by name.
        for path in members:
            if path != "SHA256SUMS" and PurePosixPath(path).name == "SHA256SUMS":
                nested[path] = digest(members[path])
    require(set(manifest) == set(members) - {"SHA256SUMS", *nested}, f"Coverage {name}")
    require(all(digest(members[k]) == v for k, v in manifest.items()), f"Manifest {name}")
    return members, {
        "crc": "PASS",
        "root_manifest_payloads_verified": len(manifest),
        "nested_manifest_files_outside_historical_root_manifest": nested,
        "file_members_including_root_manifest": len(members),
        "sha256": digest(data),
    }


def published_bytes(repo: Path) -> tuple[dict[str, bytes], dict]:
    require(git(repo, "rev-parse", f"{PIN}^{{commit}}").strip().decode() == PIN, "Commit pin")
    manifests = read_manifest(git(repo, "show", f"{PIN}:{PREFIX}/SHA256SUMS"))
    names = git(repo, "ls-tree", "--name-only", f"{PIN}:{PREFIX}").decode().splitlines()
    require(set(names) == set(manifests) | {"SHA256SUMS"}, "Publication manifest coverage")
    verified = {}
    for name, expected in manifests.items():
        data = git(repo, "show", f"{PIN}:{PREFIX}/{name}")
        require(digest(data) == expected, f"Published blob digest {name}")
        if name in EXPECTED_ZIPS:
            require(expected == EXPECTED_ZIPS[name], f"Published ZIP pin {name}")
            verified[name] = verified_members(data, name)
    require(set(verified) == set(EXPECTED_ZIPS), "Missing ZIP")
    members = verified[ORIGINAL][0]
    require(digest(members[SPEC_MEMBER]) == SPEC_SHA, "Draft hash")
    require(digest((HERE / "erc-8547-f8eb9bd.md").read_bytes()) == SPEC_SHA, "Public draft hash")
    return members, {
        "commit": PIN,
        "publication_manifest_payloads_verified": len(manifests),
        "archives": {name: pair[1] for name, pair in verified.items()},
        "oracle_sha256": digest(members[ORACLE]),
        "documented_vectors_sha256": digest(members[DOCUMENTED]),
        "frozen_results_sha256": digest(members[ORIGINAL_RESULT]),
        "draft_sha256": SPEC_SHA,
    }


def replace_once(source: bytes, old: bytes, new: bytes) -> bytes:
    require(source.count(old) == 1, f"Mutation context: {old!r}")
    return source.replace(old, new)


def mutant(source: bytes, field: str) -> bytes:
    changed = replace_once(source, f'"{field}": "unknown",'.encode(), f'"{field}": "true",'.encode())
    if field == "anchorTimeAuthority":
        original = b'out["anchorTimeAuthority"] = live_at(anchor, anchor_ts)'
    elif field == "currentAuthority":
        original = b'out["currentAuthority"] = "true" if inp.get("registration_key_current") else "false"'
    else:
        raise ValueError(field)
    return replace_once(changed, original, f'out["{field}"] = "true"'.encode())


def controls_from_draft() -> list[dict]:
    specification = json.loads((HERE / "INDEPENDENT_EXPECTATIONS.json").read_bytes())
    controls = specification["additional_controls"]
    timeline = specification["timeline"]
    for action in timeline["actions"]:
        for with_transfer in (False, True):
            transfer = {"block": timeline["transfer_block"]} if with_transfer else None
            row = {
                "id": f"activation_t{action['time']}_{'with' if with_transfer else 'without'}_transfer",
                "input": {
                    "binding": {"profile": "pq_key_binding.v2", "owner_at_binding": True},
                    "activation_ts": timeline["activation_time"],
                    "action": {"block": action["block"]},
                    "action_ts": action["time"],
                    "first_transfer": transfer,
                },
                "expected": {"actionTimeAuthority": action["with_transfer" if with_transfer else "without_transfer"]},
            }
            controls.append(row)
    return controls


def run_variant(source: bytes, controls: list[dict], optimized: bool) -> dict:
    with TemporaryDirectory(prefix="erc8547-phase4-corpus-") as temporary:
        root = Path(temporary).resolve()
        script = root / ORACLE
        script.write_bytes(source)
        (root / "results").mkdir()
        inputs = root / "controls.json"
        inputs.write_bytes(json.dumps([{"id": row["id"], "input": row["input"]} for row in controls]).encode())
        trace = root / "trace.json"
        command = [sys.executable, "-B", *(["-O"] if optimized else []), "-c", PROBE]
        call = subprocess.run([*command, str(script), str(inputs), str(trace)], check=True, capture_output=True)
        require(not list(root.rglob("*.pyc")), "Bytecode generated")
        actual_trace = json.loads(trace.read_bytes())
        replay_bytes = (root / ORIGINAL_RESULT).read_bytes()
        replay = json.loads(replay_bytes)
        require(len(actual_trace["calls"]) == len(replay["rows"]), "Trace count")
        return {
            "stdout": call.stdout.decode().strip(),
            "report": replay,
            "report_sha256": digest(replay_bytes),
            "inputs": actual_trace["calls"],
            "controls": actual_trace["controls"],
        }


def compare_ids(documented: dict, executed: list[dict]) -> dict:
    doc = {row["id"]: row for row in documented["cases"]}
    run = {row["id"]: row for row in executed}
    require(len(doc) == len(documented["cases"]) and len(run) == len(executed), "Duplicate row IDs")
    aliases = {
        "action_before_activation": "before_activation",
        "action_exactly_at_activation": "at_activation",
        "action_after_activation": "after_activation",
        "transfer_exactly_at_activation": "transfer_at_activation",
        "stale_registration_with_immutable_binding": "stale_registration_binding_history",
        "A_to_B_to_A_without_rebinding": "A_to_B_to_A_without_rebind",
    }
    related = {
        "missing_ownership_proof": "conflicting_or_missing_ownership_history",
        "conflicting_ownership_evidence": "conflicting_or_missing_ownership_history",
    }
    checks = []
    for key, row in doc.items():
        target = key if key in run else aliases.get(key, related.get(key))
        checks.append({
            "documented_id": key,
            "documented_expected": row["expected"],
            "matched_executed_id": target,
            "mapping": "EXACT" if key in run else "ALIAS" if key in aliases else "COLLAPSED" if key in related else "MISSING",
            "executed_expected_action_only": run[target]["expected_actionTimeAuthority"] if target else None,
        })
    return {
        "documented_count": len(doc),
        "executed_count": len(run),
        "exact_matches": sorted(doc.keys() & run.keys()),
        "documented_only_exact_ids": sorted(doc.keys() - run.keys()),
        "executed_only_exact_ids": sorted(run.keys() - doc.keys()),
        "alias_candidates": aliases,
        "collapsed_documentation": related,
        "rows": checks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True, help="Clone containing the published commit")
    parser.add_argument("--out", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    require(not args.out.exists(), "Choose a new output directory")
    members, provenance = published_bytes(args.repo)
    controls = controls_from_draft()
    source = members[ORACLE]
    variants = {"baseline": source, **{field: mutant(source, field) for field in FIELDS}}
    normal = {key: run_variant(blob, controls, False) for key, blob in variants.items()}
    optimized = {key: run_variant(blob, controls, True) for key, blob in variants.items()}
    require(optimized == normal, "Normal and optimized runs differ")
    baseline = normal["baseline"]
    require(baseline["report"] == json.loads(members[ORIGINAL_RESULT]), "Frozen baseline results differ")
    baseline_rows = baseline["report"]["rows"]
    require(len(baseline_rows) == baseline["report"]["pass_count"] == 18, "Baseline count")
    baseline_by_id = {row["id"]: row for row in baseline_rows}
    inputs = []
    groups = defaultdict(list)
    for row, fixture in zip(baseline_rows, baseline["inputs"], strict=True):
        preimage = json.dumps(fixture, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        groups[preimage].append(row["id"])
        inputs.append({"id": row["id"], "input": fixture, "sha256": digest(preimage)})
    by_id = {row["id"]: row for row in inputs}
    original_pre = by_id["transfer_before_activation"]["input"]
    original_no_transfer = by_id["before_activation"]["input"]
    require({**original_pre, "first_transfer": None} == original_no_transfer, "Original boundary preimage")
    original_masked_observed = {
        label: baseline_by_id[label]["actual"]["actionTimeAuthority"]
        for label in ("transfer_before_activation", "before_activation")
    }
    require(set(original_masked_observed.values()) == {"false"}, "Original masking result")
    outcome_rows = []
    for row in controls:
        expected = row["expected"]
        results = {key: {k: v["controls"][row["id"]][k] for k in expected} for key, v in normal.items()}
        require(results["baseline"] == expected, f"Independent control mismatch {row['id']}")
        outcome_rows.append({**row, "observed": results})
    mutation_rows = []
    for field in FIELDS:
        observed = normal[field]
        raw_rows = observed["report"]["rows"]
        require(observed["inputs"] == baseline["inputs"], f"Mutation changed inputs {field}")
        differences = []
        for ref, changed in zip(baseline_rows, raw_rows, strict=True):
            require(ref["id"] == changed["id"] and ref["pass"] == changed["pass"], "Changed original checks")
            require(changed["actual"][field] == "true", f"Mutation did not force {field}")
            require({k: v for k, v in ref["actual"].items() if k != field} ==
                    {k: v for k, v in changed["actual"].items() if k != field}, "Other output changed")
            if ref["actual"][field] != changed["actual"][field]:
                differences.append({"id": ref["id"], "baseline": ref["actual"][field], "mutant": changed["actual"][field]})
        detection = [r["id"] for r in outcome_rows if r["observed"][field] != r["expected"]]
        require(observed["report"]["pass_count"] == 18 and bool(differences) and bool(detection), f"Mutation verdict {field}")
        mutation_rows.append({
            "forced_field": field,
            "mutant_source_sha256": digest(variants[field]),
            "mutant_replay_sha256": observed["report_sha256"],
            "original_suite": "SURVIVED",
            "original_pass_count": observed["report"]["pass_count"],
            "changed_results": differences,
            "independent_controls_detecting_mutant": detection,
        })
    ids = compare_ids(json.loads(members[DOCUMENTED]), baseline_rows)
    summary = {
        "provenance": provenance,
        "baseline": {
            "action_time_assertions_passed": 18,
            "result_sha256": baseline["report_sha256"],
            "frozen_result_bytes_match": baseline["report_sha256"] == provenance["frozen_results_sha256"],
            "asserted_fields": ["actionTimeAuthority"],
            "normal_optimized_agreement": True,
        },
        "physical_mutants": mutation_rows,
        "fixture_input_hash_encoding": "UTF-8 JSON, recursively sorted keys, compact separators, no newline",
        "exact_inputs": inputs,
        "identical_payload_groups": [
            {"ids": labels, "sha256": digest(payload)} for payload, labels in groups.items() if len(labels) > 1
        ],
        "distinct_fixture_payloads": len(groups),
        "field_presence": dict(sorted(Counter(key for row in inputs for key in row["input"]).items())),
        "original_transfer_before_activation": {
            "with_transfer_id": "transfer_before_activation",
            "without_transfer_id": "before_activation",
            "only_input_difference": "first_transfer",
            "action_ts": original_pre["action_ts"],
            "activation_ts": original_pre["activation_ts"],
            "both_expected_action": "false",
            "observed_action": original_masked_observed,
        },
        "independent_controls": outcome_rows,
        "id_reconciliation": ids,
        "merlini_comparative_replay": "PENDING_HARNESS",
    }
    args.out.mkdir()
    (args.out / "AUDIT_RESULTS.json").write_bytes((json.dumps(summary, sort_keys=True, indent=2) + "\n").encode())
    for key, value in normal.items():
        (args.out / f"{key}.json").write_bytes((json.dumps(value["report"], sort_keys=True, indent=2) + "\n").encode())
    for field in FIELDS:
        patch = "".join(unified_diff(source.decode().splitlines(keepends=True),
                                     variants[field].decode().splitlines(keepends=True),
                                     fromfile=ORACLE, tofile=f"{field}-always-true.py"))
        (args.out / f"{field}-always-true.diff").write_bytes(patch.encode())
    print(f"Baseline 18/18 action-time checks. Two mutants survived. {len(outcome_rows)} independent controls matched.")
    print(f"Vector IDs: {len(ids['exact_matches'])} exact, {len(ids['documented_only_exact_ids'])} documented-only, "
          f"{len(ids['executed_only_exact_ids'])} executed-only.")


if __name__ == "__main__":
    main()
