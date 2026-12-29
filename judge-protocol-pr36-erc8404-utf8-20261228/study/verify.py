"""Check the saved PR 36 results. Optionally replay the small request twice."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CASE = HERE / "generated-3.json"
ADAPTER = "rvr/profiles/judge-protocol-rvr-v0/adapter.py"
ADAPTER_SHA = "43e520b675e2fd2da06f633fb58a8abde0986f8997622b69cd4d91470b5b5f21"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check(condition, error):
    if not condition:
        raise SystemExit(error)


def verify():
    for line in (HERE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, name = line.split("  ", 1)
        check(sha(HERE / name) == expected, f"File mismatch: {name}")
    report = json.loads((HERE / "results.json").read_bytes())
    runs = report["test_runs"]
    patched = [r for r in runs if r["tested_child_utf8_patch"]]
    check(len(runs) == 14 and len(patched) == 5, "Matrix size changed")
    check(all(r["tests"] == r["pass"] + r["fail"] == 4 and
              r["cancelled"] == r["skipped"] == r["todo"] == 0 for r in runs),
          "Unexpected test counts")
    check(all(r["pass"] == 4 for r in patched), "Unexpected patched result")
    check({r["system"] for r in patched} == {"Windows", "Ubuntu WSL"},
          "Missing patched platform")
    differences = [r for r in runs if r["first_observed_failure"] == "generated 3"]
    check({(r["system"], r["revision"]) for r in differences} == {
        ("Windows", report["parent"]), ("Windows", report["head"]),
        ("Ubuntu WSL", report["head"])}, "Unexpected first difference")
    probe = report["single_request_probe"]
    check(sha(CASE) == probe["input_sha256"], "Request bytes changed")
    request = json.loads(CASE.read_bytes())
    check(request["description"] == probe["description"] and
          "\u216b" in request["description"], "Unexpected description")
    a, b = (probe["outputs"][key] for key in ("cp1251", "utf-8"))
    check(a.keys() == b.keys() and {k for k in a if a[k] != b[k]} ==
          {"criteriaHash", "evidenceHash"}, "Unexpected field differences")
    check(a["score"] == 50 and a["threshold"] == 100 and a["pass"] is False,
          "Unexpected decision")
    print("Verified package, 14 recorded runs, 5 patched passes and request bytes.")
    return report


def replay(source, report):
    adapter = source.resolve() / ADAPTER
    check(sha(adapter) == ADAPTER_SHA, "Expected the adapter at " + report["head"])
    for encoding, expected in report["single_request_probe"]["outputs"].items():
        env = dict(os.environ, PYTHONIOENCODING=encoding)
        with CASE.open("rb") as data:
            response = subprocess.run(
                [sys.executable, "-B", str(adapter), "--evaluate"], stdin=data,
                cwd=source, env=env, stdout=subprocess.PIPE, timeout=60, check=True)
        actual = json.loads(response.stdout.decode(encoding))
        check(actual == expected, f"Adapter output mismatch for {encoding}")
        print(f"{encoding} matched the complete saved adapter output.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judge", type=Path, help="Path to a trusted Judge Protocol checkout")
    args = parser.parse_args()
    saved = verify()
    if args.judge:
        replay(args.judge, saved)
