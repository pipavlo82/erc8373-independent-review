"""Compare both verifiers on nested values and on two on-disk edits."""
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from independent_verify import Ledger

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SOURCE = Path("/evidence")
FROZEN = ROOT / "independent_verify.py"
REPAIRED = HERE / "independent_verify.py"

PAIRS = (
    ("nested_boolean_integer", '{"event":[{"removed":false,"chain":"l2"}]}',
     '{"event":[{"chain":"l2","removed":false}]}', '{"event":[{"chain":"l2","removed":0}]}'),
    ("nested_integer_float", '{"call":[{"chainId":4663}]}',
     '{"call":[{"chainId":4663}]}', '{"call":[{"chainId":4663.0}]}'),
)
MUTATIONS = (
    ("event_removed_numeric_zero", "anchor/receipt.json", rb'("removed"\s*:\s*)(false)(?=[,}\s])', b"0", "event.position", -1,
     "cfc50172825bfd78f4c79beccc2e3cae4810b33aa47e3c51ee9d053bb2a2c7ab"),
    ("call_chain_id_float", "anchor/rootOf-call.json", rb'("chainId"\s*:\s*)(4663)(?=[,}\s])', b"4663.0", "state.call_binding", 1,
     "fe00d745e424e7e69d80d1320220c1609085e315ee0c8aae8fed37d2a00dd7e8"),
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def frozen_ledger():
    spec = spec_from_file_location("frozen_verifier", FROZEN)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Ledger()


def paired_controls():
    original, repaired = frozen_ledger(), Ledger()
    expected_results = {}
    for case, expected, same_type, coerced in PAIRS:
        for arm, value in (("positive", same_type), ("negative", coerced)):
            name = f"{case}.{arm}"
            original.same(name, json.loads(expected), json.loads(value))
            repaired.same(name, json.loads(expected), json.loads(value))
            expected_results[name] = arm == "positive"
    require(set(original.rows) == set(repaired.rows) == set(expected_results), "paired control IDs")
    results = {}
    for name, expected in expected_results.items():
        require(original.rows[name]["pass"] is True and repaired.rows[name]["pass"] is expected, f"paired control {name}")
        results[name] = {"expected_pass_after_repair": expected, "original": original.rows[name], "repaired": repaired.rows[name]}
    return results


def run_mutation(variant, verifier, inputs, expected_ids, expected_failures):
    proc = subprocess.run([sys.executable, "-B", str(verifier), str(inputs)], check=False, capture_output=True)
    require(not proc.stderr and proc.returncode == int(bool(expected_failures)), f"{variant}: not a controlled exit")
    out = json.loads(proc.stdout)
    require(set(out["assertions"]) == expected_ids, f"{variant}: executed ID mismatch")
    require(out["summary"] == {"executed": len(expected_ids), "failed": expected_failures, "missing": [], "unexpected": []},
            f"{variant}: exact failure list mismatch")
    return out, {"exit": proc.returncode, "stdout": proc.stdout.decode(), "stderr": proc.stderr.decode()}


def physical_controls(expected_ids):
    rows = []
    for name, relative, pattern, replacement, witness, index, prior_digest in MUTATIONS:
        with tempfile.TemporaryDirectory() as tmp:
            inputs = Path(tmp) / "evidence"
            shutil.copytree(SOURCE, inputs)
            item = inputs / relative
            before = item.read_bytes()
            edits = list(re.finditer(pattern, before))
            require(len(edits) == 1, f"{name}: expected exactly one matching token")
            start, end = edits[0].span(2)
            modified = json.loads(before[:start] + replacement + before[end:])
            # Reproduce the pre-publication audit's on-disk serialization.
            after = (json.dumps(modified, separators=(",", ":")) + "\n").encode()
            require(before != after and sha256(after).hexdigest() == prior_digest, f"{name}: prior mutant byte mismatch")
            item.write_bytes(after)
            old, old_log = run_mutation("original", FROZEN, inputs, expected_ids, [])
            changed, changed_log = run_mutation("repaired", REPAIRED, inputs, expected_ids, [witness])
        original_row = old["assertions"][witness]
        repaired_row = changed["assertions"][witness]
        require(original_row["pass"] is True and repaired_row["pass"] is False, f"{name}: missing witness")
        require(type(repaired_row["expected"][index]) is not type(repaired_row["observed"][index]), f"{name}: witness type")
        rows.append({"id": name, "source_file": relative, "source_token_byte_range": [start, end],
                     "original_token": before[start:end].decode(), "mutant_token": replacement.decode(),
                     "source_sha256": sha256(before).hexdigest(), "mutant_sha256": sha256(after).hexdigest(),
                     "witness": witness, "original_assertion": original_row, "repaired_assertion": repaired_row,
                     "original": old_log, "repaired": changed_log})
    return rows


if __name__ == "__main__":
    matrix = json.loads((ROOT / "ASSERTION_MATRIX.json").read_bytes())
    ids = set(matrix["independent"]["matrix"])
    require(len(ids) == 164, "frozen ID count")
    print(json.dumps({"paired_controls": paired_controls(), "physical_controls": physical_controls(ids)}, indent=2, sort_keys=True))
