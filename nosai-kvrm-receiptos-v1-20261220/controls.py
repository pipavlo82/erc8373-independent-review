"""Deliberate changes stay in memory. The three recorded cases stay fixed."""
import importlib.util
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

module = importlib.util.spec_from_file_location('kvrm_replay', Path(__file__).with_name('check.py'))
c = importlib.util.module_from_spec(module)
module.loader.exec_module(c)


class Controls(unittest.TestCase):
    def setUp(self):
        self.p, self.spec, self.claim = c.profile()
        self.data = c.inputs("registry_match.json", True)

    def run_case(self, **kw):
        return c.evaluate(self.spec, self.claim, c.descriptor(self.data), self.data, **kw)

    def test_positive_selector_called(self):
        mock = Mock(wraps=c.selector)
        self.assertEqual(self.run_case(choose=mock)["outcome"], "VERIFIED")
        mock.assert_called_once()

    def test_withheld_even_with_config(self):
        del self.data["runtime"]
        mock = Mock(side_effect=AssertionError)
        result = self.run_case(choose=mock)
        self.assertEqual(result["outcome"], "UNVERIFIABLE")
        self.assertEqual(result["checks"]["selector_scores"], "never_ran")
        mock.assert_not_called()

    def test_missing_previously_present_runtime(self):
        committed = c.descriptor(self.data)
        del self.data["runtime"]
        with self.assertRaisesRegex(ValueError, "PRESENT_PAYLOAD_UNAVAILABLE"):
            c.evaluate(self.spec, self.claim, committed, self.data)

    def test_substituted_present_bytes(self):
        committed = c.descriptor(self.data)
        self.data["receipt"] += b" "
        with self.assertRaisesRegex(ValueError, "GATE_REJECTED"):
            c.evaluate(self.spec, self.claim, committed, self.data)

    def test_runtime_not_admitted_for_unavailable(self):
        omitted = {k:v for k,v in self.data.items() if k != 'runtime'}
        with self.assertRaisesRegex(ValueError, "GATE_REJECTED"):
            c.evaluate(self.spec, self.claim, c.descriptor(omitted), self.data)

    def test_substituted_runtime_even_with_new_descriptor(self):
        self.data["runtime"] += b" "
        with self.assertRaisesRegex(ValueError, "pin mismatch"):
            self.run_case()

    def test_changed_receipt_stops_first(self):
        r = c.parse(self.data["receipt"])
        r["decision"]["input_features"]["amount"] += 1
        self.data["receipt"] = c.kbytes(r)
        with patch.object(c, "registry_id", side_effect=AssertionError):
            self.assertEqual(self.run_case()["reasonCode"], "RECEIPT_MISMATCH")

    def test_registry_short_circuit_and_separate_diagnostic(self):
        self.data = c.inputs("registry_drifted.json", True)
        d = c.parse(self.data["registry"])
        r = c.parse(self.data["receipt"])
        self.assertEqual(d["digest"], r["registry"]["digest"])
        self.assertNotEqual(c.registry_id(d), d["digest"])
        with patch.object(c, "gate", side_effect=AssertionError):
            result = self.run_case(choose=Mock(side_effect=AssertionError))
        self.assertEqual(result["reasonCode"], "REGISTRY_MISMATCH")
        self.assertEqual(result["checks"]["gate_trace"], "never_ran")
        self.assertEqual(result["checks"]["selector_scores"], "never_ran")
        # Not evidence for the primary run. The limit changes from 500 to 100.
        diagnostic = c.gate(d, c.features(r))
        self.assertEqual([x["passed"] for x in diagnostic], [False, True])
        self.assertEqual([x["passed"] for x in r["gate_trace"]["evaluated"]], [True, True])

    def test_distinct_descriptor_same_receipt(self):
        a = c.descriptor(self.data)
        del self.data["runtime"]
        b = c.descriptor(self.data)
        self.assertNotEqual(c.dig(c.canon(a)), c.dig(c.canon(b)))
        self.assertEqual(a["members"][:3], b["members"][:3])

    def test_gate_counterfactual(self):
        with patch.object(c, 'gate', return_value=[]):
            self.assertEqual(self.run_case(choose=Mock(side_effect=AssertionError))["reasonCode"],
                             "GATE_MISMATCH")

    def test_q6_tolerance_and_order(self):
        def shift(delta):
            return lambda f: [("issue_refund",920000+delta), ("request_human_review",450000)]
        for delta in [-1,1]:
            self.assertEqual(self.run_case(choose=shift(delta))["outcome"], "VERIFIED")
        for delta in [-2,2]:
            self.assertEqual(self.run_case(choose=shift(delta))["reasonCode"], "SELECTOR_MISMATCH")
        self.assertEqual(self.run_case(choose=lambda f: c.selector(f)[::-1])["outcome"], "REFUTED")

    def test_selector_boundary(self):
        ft = c.features(c.parse(self.data["receipt"]))
        self.assertEqual(c.selector(dict(ft, amount=500))[0], ("issue_refund",920000))
        self.assertEqual(c.selector(dict(ft, amount=501))[0], ("request_human_review",850000))
        self.assertEqual(c.selector(dict(ft, account_verified=False))[0][0], "request_human_review")

    def test_identity_ingress(self):
        for raw in (b'{"a":1,"\\u0061":2}', b'"\\ud800"', b'\xef\xbb\xbf{}', b'"\xff"',
                    b'NaN', b'1e20000', b'{"size":1}'):
            with self.assertRaises(ValueError):
                c.parse(raw, True)
        self.assertEqual(c.parse(b'{"size":"1"}', True), {"size":"1"})

    def test_duplicate_member_in_descriptor(self):
        desc = c.descriptor(self.data)
        desc["members"].append(desc["members"][0])
        with self.assertRaisesRegex(ValueError, "GATE_REJECTED"):
            c.admit(desc, self.data)

    def test_no_oracle_during_issue(self):
        real = Path.read_bytes
        def guarded(path):
            if path.name in ("expected_kvrm_results.json", "vectors.json") or "records" in path.parts:
                raise AssertionError("answer file read while deriving")
            return real(path)
        with patch.object(Path, "read_bytes", guarded):
            self.assertEqual(len(c.generate()[1]), 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
