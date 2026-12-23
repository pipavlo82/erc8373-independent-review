"""Acceptance checks for the two-invoice, one-registrar experiment."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
from check import evaluate, read_all, inputs

ROOT = Path(__file__).resolve().parent
PLAN = json.loads((ROOT / 'plan.json').read_text(encoding='utf8'))


class Binding(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = inputs()
        cls.rows = read_all(cls.doc)

    def test_scenario_order(self):
        self.assertEqual(set(PLAN), set(self.rows))
        for name, calls in PLAN.items():
            row = self.rows[name]
            self.assertEqual(row['matches'], [7, 8])
            self.assertEqual(row['matching_units'], 10)
            self.assertEqual(row['recorded'], sum(i is not None for _, i in calls))

    def test_distinct(self):
        self.assertEqual(self.rows['distinct']['credited'], {'A': 7, 'B': 8})

    def test_missing(self):
        row = self.rows['missing']
        self.assertEqual(row['reason'], {'A': 'NO_INDEX', 'B': 'NO_INDEX'})
        self.assertEqual(row['free'], [7, 8])
        self.assertEqual(row['recorded'], 0)

    def test_same_log(self):
        row = self.rows['collision']
        self.assertEqual(row['credited'], {'A': 7})
        self.assertEqual(row['reason']['B'], 'EARLIER_COMMITMENT')
        self.assertEqual(row['free'], [8])

    def test_chain_order(self):
        self.assertEqual(self.rows['reverse']['credited'], {'B': 7})
        self.assertEqual(self.rows['reverse']['reason']['A'], 'EARLIER_COMMITMENT')
        self.assertEqual(self.rows['reverse']['free'], [8])

    def test_input_permutation(self):
        doc = deepcopy(self.doc)
        for events in doc['events'].values():
            events.reverse()
        self.assertEqual(read_all(doc), self.rows)

    def test_swapped(self):
        self.assertEqual(self.rows['swapped']['credited'], {'A': 8, 'B': 7})

    def test_zero_is_present(self):
        row = self.rows['zero']
        self.assertEqual(row['reason']['A'], 'NOT_MATCHING')
        self.assertEqual(row['credited'], {'B': 8})

    def test_namespace(self):
        logs = self.doc['payment']['logs']
        self.assertEqual([logs[i]['logIndex'] for i in (7, 8)], [8, 9])
        self.assertEqual(self.rows['rpc']['credited'], {'A': 8})
        self.assertEqual(self.rows['rpc']['reason']['B'], 'OUT_OF_RANGE')

    def test_correction(self):
        self.assertEqual(self.rows['reissue']['credited'], {'A': 7, 'B2': 8})
        self.assertEqual(self.rows['reissue']['reason']['B'], 'EARLIER_COMMITMENT')
        self.assertEqual(self.doc['duplicate'], 'InvoiceAlreadyCommitted')
        old, new = [self.doc['invoices'][s]['message'].copy() for s in ('B', 'B2')]
        self.assertNotEqual(old.pop('nonce'), new.pop('nonce'))
        self.assertEqual(old, new)

    def test_tx_identity(self):
        d = deepcopy(self.doc)
        d['events']['distinct'][0]['paymentTxRef'] = '0x' + '03' * 32
        self.assertEqual(evaluate(d, 'distinct')['reason']['A'], 'OTHER_TRANSACTION')

    def test_receipt_status(self):
        d = deepcopy(self.doc)
        d['payment']['status'] = 0
        self.assertEqual(evaluate(d, 'distinct')['matches'], [])
        self.assertEqual(evaluate(d, 'distinct')['credited'], {})

    def test_amount_or_token_changes(self):
        for key, value in [('data', '0x' + format(4, '064x')), ('address', '0x' + '04' * 20)]:
            d = deepcopy(self.doc)
            d['payment']['logs'][7][key] = value
            self.assertEqual(evaluate(d, 'distinct')['matches'], [8])
            self.assertEqual(evaluate(d, 'distinct')['credited'], {'B': 8})

    def test_bad_position_type(self):
        for pos in [False, -1, '7', 7.0, None]:
            d = deepcopy(self.doc)
            d['events']['distinct'][0]['paymentLogIndex'] = pos
            with self.assertRaises(ValueError):
                evaluate(d, 'distinct')

    def test_missing_event_is_not_omitted_index(self):
        d = deepcopy(self.doc)
        d['events']['distinct'].pop()
        with self.assertRaises(ValueError):
            evaluate(d, 'distinct')

    def test_no_fabricated_chain_order(self):
        d = deepcopy(self.doc)
        a, b = d['events']['collision']
        b['order'] = a['order']
        with self.assertRaises(ValueError):
            evaluate(d, 'collision')


if __name__ == '__main__':
    unittest.main()
