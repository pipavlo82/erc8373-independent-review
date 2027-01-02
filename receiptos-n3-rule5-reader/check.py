"""Offline black-box checks. The reader receives only five unnamed file paths."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "nosai-kvrm-receiptos-n3-review-20261227" / "packet"
EXTENSION = HERE.parent / "nosai-kvrm-receiptos-n3-rule5-draft2"
ORDER = ("claim", "config", "evidence", "receipt", "registry")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def packet(letter):
    folder = ORIGINAL if letter in ("A", "B") else EXTENSION
    files = {key: folder / "inputs" / letter / (key + ".json") for key in ORDER}
    if folder == ORIGINAL:
        files["claim"] = ORIGINAL / "claim.json"
    return {k: v.read_bytes() for k, v in files.items()}


def describe(parts):
    evidence = json.loads(parts["evidence"])
    for member in evidence["members"]:
        if member["id"] != "runtime":
            data = parts[member["id"]]
            member.update(byteLength=str(len(data)), digest=sha(data))
    return dict(parts, evidence=encode(evidence))


def reseal(config):
    """Change the embedded object and bind that change to a fresh claim."""
    parts = packet("C")
    receipt = json.loads(parts["receipt"])
    receipt["runtime_config"] = config
    keys = ("receipt_version decision state_snapshot registry runtime_config "
            "candidates gate_trace verdict execution").split()
    selected = {k: receipt[k] for k in keys if receipt.get(k) is not None}
    rid = "kvrx-" + sha(encode(selected))
    parts["claim"] = encode(dict(json.loads(parts["claim"]), receiptId=rid))
    parts["receipt"] = encode(dict(receipt, receipt_id=rid))
    return describe(parts)


class Checks(unittest.TestCase):
    def invoke(self, parts, code=0):
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / str(i) for i in range(5)]
            for key, path in zip(ORDER, paths):
                path.write_bytes(parts[key])
            cmd = [sys.executable, "-IB", str(HERE / "read_n3.py"), *map(str, paths)]
            proc = subprocess.run(cmd, cwd=tmp, capture_output=True, timeout=10)
        self.assertEqual(proc.returncode, code, proc.stderr)
        if code == 2:
            self.assertEqual(proc.stdout, b"")
            return
        result = json.loads(proc.stdout)
        self.assertEqual(proc.stdout, encode(result))
        if code == 0:
            self.assertIs(result["selectorInvoked"], False)
            self.assertIsNone(result["computedRegistryDigest"])
            self.assertEqual(result["evidenceSetDigest"], sha(parts["evidence"]))
            for k in ("registry_binding", "gate_trace", "selector_scores"):
                self.assertEqual(result["checks"][k], "never_ran")
        return result

    def test_sources(self):
        for path, pin in (
            (ORIGINAL, "0942caacbb86936287b54efe6246d8a0e1712781f0fbe1a57d5911eb200be0be"),
            (EXTENSION, "2e7c239bd3b761e40bd1c67ad99de52c56df8c8a9cfbb88f31df594ac740577b"),
        ):
            raw = (path / "SHA256SUMS").read_bytes()
            self.assertEqual(sha(raw), pin)
            for line in raw.decode().splitlines():
                digest, name = line.split("  ", 1)
                self.assertEqual(sha((path / name).read_bytes()), digest, name)

    def test_published_bytes(self):
        for name in "CDEFGH":
            with self.subTest(name=name):
                answer = self.invoke(packet(name))
                self.assertEqual(encode(answer), (EXTENSION / "expected" / (name + ".json")).read_bytes())

    def check_early(self, parts, outcome, reason, cell):
        record = self.invoke(parts)
        self.assertEqual((record["outcome"], record["reasonCode"]), (outcome, reason))
        self.assertEqual(record["checks"]["receipt_digest"], cell)
        self.assertIs(record["computedReceiptId"] is None, cell == "never_ran")
        self.assertEqual(record["configurationBinding"],
                         {"embeddedEqualsPinned": None, "storedDigestEqualsRecomputed": None})

    def test_early_stops(self):
        self.check_early(packet("A"), "UNVERIFIABLE", "CONFIG_PIN_MISMATCH", "never_ran")
        self.check_early(packet("B"), "REFUTED", "RECEIPT_MISMATCH", "failed")

    def test_same_receipt_three_stops(self):
        f = packet("F")
        b = packet("B")
        self.assertEqual(len(f["receipt"]), len(b["receipt"]))
        bad = self.invoke(dict(b, receipt=f["receipt"]), 3)
        self.assertEqual(bad, {"transfer": "damaged", "member": "receipt", "differs": ["digest"]})
        self.check_early(dict(f, claim=b["claim"]), "REFUTED", "RECEIPT_MISMATCH", "failed")
        self.assertEqual(self.invoke(f)["reasonCode"], "CONFIG_BINDING_MISMATCH")

    def test_evidence_fields_individually(self):
        p = packet("C")
        for member in ("config", "receipt", "registry"):
            for key in ("digest", "byteLength"):
                with self.subTest(member=member, key=key):
                    descriptor = json.loads(p["evidence"])
                    row = next(x for x in descriptor["members"] if x["id"] == member)
                    row[key] = "0" * 64 if key == "digest" else str(len(p[member]) + 1)
                    report = self.invoke(dict(p, evidence=encode(descriptor)), 3)
                    self.assertEqual(report, {"transfer": "damaged", "member": member, "differs": [key]})

    def test_raw_config_pin(self):
        p = packet("C")
        self.check_early(describe(dict(p, config=p["config"] + b" ")),
                         "UNVERIFIABLE", "CONFIG_PIN_MISMATCH", "never_ran")

    def test_nested_digest_is_data(self):
        cfg = json.loads(packet("C")["config"])
        cfg["calibrator"]["config_digest"] = "nested"
        answer = self.invoke(reseal(dict(cfg, config_digest=sha(encode(cfg)))))
        self.assertEqual(answer["reasonCode"], "CONFIG_BINDING_MISMATCH")
        self.assertEqual(answer["configurationBinding"],
                         {"embeddedEqualsPinned": False, "storedDigestEqualsRecomputed": True})

    def test_duplicate_member_and_ambiguous_numbers(self):
        p = packet("C")
        for extra in (b'"receipt_id":"other"', b'"n":1.0', b'"n":0.60',
                      b'"n":1e-07', b'"n":NaN', b'"n":-0', b'"n":9007199254740992'):
            with self.subTest(extra=extra):
                self.invoke(describe(dict(p, receipt=b"{" + extra + b"," + p["receipt"][1:])), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
