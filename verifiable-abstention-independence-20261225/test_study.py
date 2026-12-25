"""Public, offline regression checks for the supplemental consumer model."""
import copy
import unittest
from pathlib import Path

from pair import check as ab
from study import (decide, compare_policy, read_vector_data, make_controls,
                   witness_sheet, case_context, RULES)

HOME = Path(__file__).resolve().parent
P = ab.read_json(HOME / "pair/policy.json")
FIX = ab.read_json(HOME / "pair/v2.json")


class StudyTests(unittest.TestCase):
    def setUp(self):
        self.r = copy.deepcopy(FIX["receipt"]["message"])
        self.c = {"now": P["now"], "expectedChainId": P["domain"]["chainId"],
                  "policy": {"requireIndependentForAction": True},
                  "state": {"stored": False, "consumed": False}}
        for name in ("targetContract", "subjectId", "deliverableHash", "criteriaHash"):
            self.c["expected"+name[0].upper()+name[1:]] = self.r[name]

    def run_case(self, **kwargs):
        return decide("v2", P["domain"], self.r, self.c, **kwargs)

    def test_policy_split(self):
        self.assertEqual(self.run_case()["disposition"], "EXECUTE")
        self.assertEqual(self.run_case(attested=False)["disposition"], "HOLD")
        for v in ab.VERSIONS:
            x = compare_policy(v)
            self.assertEqual([x[k]["disposition"] for k in "AB"], ["HOLD","EXECUTE"])
            self.assertEqual([x[k]["countsAsIndependentQualitySignal"] for k in "AB"],
                             [False,True])

    def test_half_open(self):
        for when, verdict in ((self.r["observedAt"]-1, "UNKNOWN"),
                              (self.r["observedAt"], "PASS"),
                              (self.r["validUntil"]-1, "PASS"),
                              (self.r["validUntil"], "STALE")):
            self.c["now"] = when
            self.assertEqual(self.run_case()["effectiveVerdict"], verdict)
        self.c["now"] = P["now"]
        self.c["firstSeenAt"] = self.r["observedAt"]-1
        self.assertEqual(self.run_case()["effectiveReasonCode"], "NOT_YET_OBSERVED")

    def test_criteria_and_disclosure(self):
        self.r["verdict"] = 6
        self.r["reasonCode"] = 12
        self.r["criteriaHash"] = "0x" + "00"*32
        self.assertEqual(self.run_case()["disposition"], "REJECT")
        self.c["expectedCriteriaHash"] = self.r["criteriaHash"]
        self.assertEqual(self.run_case()["disposition"], "HOLD")

    def test_retry_is_not_fresh_authority(self):
        token = self.run_case()["digest"]
        self.c["state"] = {"stored": True, "storedDigest": token, "consumed": True,
                           "consumedDigest": token, "consumedAttemptId": self.r["attemptId"]}
        self.assertEqual(self.run_case()["disposition"], "ALREADY_CONSUMED")
        self.r["verdict"] = 2
        self.r["reasonCode"] = 2
        self.assertEqual(self.run_case()["disposition"], "REJECT")
        self.assertIsNone(self.run_case()["effectiveVerdict"])

    def test_controls_are_exercised(self):
        tests = make_controls()
        self.assertEqual(len(tests), 41)
        self.assertTrue(all(t["observed"] == t["expected"] for t in tests))

    def test_none_and_missing_attestation(self):
        self.r["verdict"] = 0
        state = self.run_case()
        self.assertFalse(state["structuralValid"])
        self.assertEqual(state["effectiveVerdict"],"UNKNOWN")
        self.assertEqual(state["disposition"],"HOLD")
        self.r["verdict"] = 1
        self.assertFalse(self.run_case(attested=False)["countsAsIndependentQualitySignal"])

    def test_published_control_patches(self):
        rows = ab.read_json(HOME / "results/consumer.json")["controls"]
        self.assertEqual(len({row["name"] for row in rows}),41)
        for row in rows:
            with self.subTest(row["name"]):
                receipt = dict(self.r, **row["receiptPatch"])
                ctx = dict(case_context(self.r), **row["contextPatch"])
                actual = decide("v2",P["domain"],receipt,ctx,attested=row["attested"])
                self.assertEqual(actual[row["field"]],row["expected"])

    def test_witness_sheet(self):
        sheet = witness_sheet()
        self.assertEqual(sheet,ab.read_json(HOME / "results/witnesses.json"))
        m = ab.read_json(HOME / "results/source-v2.json")["sensitivity"]
        self.assertEqual(set(m),set(RULES))
        self.assertEqual(len(m),21)
        self.assertEqual({k for k,row in m.items() if not row["original"]},set(sheet["cases"]))
        self.assertEqual(len(sheet["cases"]),10)
        self.assertTrue(all(row["additional"] for row in m.values()))
        for label,row in sheet["cases"].items():
            with self.subTest(label):
                self.assertIn(row["field"],m[label]["additional"][row["name"]])
                self.assertNotEqual(row["expected"],row["withoutRule"])

    def test_consumer_views_in_saved_table(self):
        data = ab.read_json(HOME / "results/source-v2.json")
        self.assertTrue(data["pairedV11"]["sameAsV01"])
        self.assertEqual(set(data["additionalAttestationRequiredButAbsent"]),{"V01"})
        self.assertEqual(data["addressDisclosureProjection"]["V11"]["disposition"],"BLOCK")
        self.assertEqual(data["pairedV11"]["missingAttestation"]["disposition"],"HOLD")
        self.assertEqual(data["pairedV11"]["tableProjection"]["disposition"],"EXECUTE")

    def test_wrong_source_fails_before_parsing(self):
        with self.assertRaises(ValueError):
            read_vector_data(b"not a package")


if __name__ == "__main__":
    unittest.main()
