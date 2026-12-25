"""Offline tests of a narrow, stricter consumer profile. No chain interaction."""
import copy
import unittest
from pathlib import Path
from check import judge, digest, scan, read_json, VERSIONS

HERE = Path(__file__).resolve().parent

class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = read_json(HERE / 'policy.json')
        cls.inputs = {v: read_json(HERE / (v + '.json')) for v in VERSIONS}

    def test_only_external_evidence_varies(self):
        for v, data in self.inputs.items():
            with self.subTest(version=v):
                before = copy.deepcopy((self.p, data))
                a = judge(v, self.p, data['receipt'], None)
                b = judge(v, self.p, data['receipt'], data['confirmation'])
                self.assertEqual(before, (self.p, data))
                self.assertEqual(a['result'], 'NOT_ESTABLISHED')
                self.assertEqual(a['reason'], 'NO_ATTESTATION')
                self.assertEqual(b['result'], 'SATISFIED')
                self.assertTrue(b['attester_signature_valid'])
                for key in ('receipt_digest','signed_receipt_sha256','policy_sha256',
                            'evaluation_time','address_distinct','signature_valid'):
                    self.assertEqual(a[key], b[key])
                self.assertTrue(a['signature_valid'] and a['address_distinct'])
                self.assertEqual(a, judge(v, self.p, data['receipt'], None))

    def test_signed_but_inapplicable_attestations(self):
        reasons = {'wrong_job':'SUBJECT', 'wrong_receipt':'RECEIPT', 'wrong_policy':'POLICY',
                   'wrong_evaluator':'EVALUATOR', 'expired':'ATTESTATION_WINDOW',
                   'future':'ATTESTATION_WINDOW', 'client_controls':'CONTROL_CLAIM',
                   'provider_controls':'CONTROL_CLAIM', 'untrusted':'ATTESTER',
                   'evaluator_self_attests':'ATTESTER'}
        for v, data in self.inputs.items():
            for case, reason in reasons.items():
                with self.subTest(version=v, case=case):
                    res = judge(v,self.p,data['receipt'],data['controls'][case])
                    self.assertTrue(res['signature_valid'])
                    self.assertEqual(res['result'], 'NOT_ESTABLISHED')
                    self.assertEqual(res['reason'], reason)
                    if reason != 'ATTESTER':
                        self.assertTrue(res['attester_signature_valid'])

    def test_wrong_profile_and_unsupported_claims(self):
        for v, data in self.inputs.items():
            other = self.inputs['v1' if v == 'v2' else 'v2']
            with self.subTest(version=v):
                self.assertEqual(judge(v,self.p,data['receipt'],other['confirmation'])['reason'],'RECEIPT')
                profile = dict(self.p, id='different-policy')
                self.assertEqual(judge(v,profile,data['receipt'],data['confirmation'])['reason'],'POLICY')
                for k,reason in [('self_reported','DISCLOSURE'),('wrong_binding','BINDING'),
                                 ('stale','RECEIPT_WINDOW')]:
                    result = judge(v,self.p,data['controls'][k],data['confirmation'])
                    self.assertTrue(result['signature_valid'])
                    self.assertEqual(result['reason'],reason)
                    self.assertNotEqual(result['result'],'SATISFIED')

    def test_reject_signature_or_content_changes(self):
        for v, data in self.inputs.items():
            with self.subTest(version=v):
                x = copy.deepcopy(data['receipt'])
                x['message']['evidenceRoot'] = '0x' + 'ab' * 32
                self.assertFalse(judge(v,self.p,x,data['confirmation'])['signature_valid'])
                z = dict(data['receipt'], signature='0x')
                self.assertEqual(judge(v,self.p,z,data['confirmation'])['reason'],'RECEIPT_SIGNATURE')
                a = dict(data['confirmation'], signature='0x')
                self.assertEqual(judge(v,self.p,data['receipt'],a)['reason'],'ATTESTER')
                x = copy.deepcopy(data['confirmation'])
                x['message']['validUntil'] += 1
                self.assertEqual(judge(v,self.p,data['receipt'],x)['reason'],'ATTESTER')

    def test_schema_separation(self):
        for v, data in self.inputs.items():
            other = 'v1' if v == 'v2' else 'v2'
            with self.assertRaises(ValueError):
                digest(other, self.p['domain'], data['receipt']['message'])
        m = copy.deepcopy(self.inputs['v2']['receipt'])
        m['message']['criteriaHash'] = '0x' + 'cc' * 32
        self.assertFalse(judge('v2', self.p, m, None)['signature_valid'])

    def test_replay_matches_recorded_results(self):
        self.assertEqual(scan(), read_json(HERE / 'results.json'))

if __name__ == '__main__':
    unittest.main()
