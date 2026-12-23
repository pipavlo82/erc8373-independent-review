"""Exercise each captured layer, including common transcript-copy mistakes."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from verify import validate

DOC = json.loads((Path(__file__).resolve().parent.parent / "data" / "capture.json").read_bytes())


class Evidence(unittest.TestCase):
    def test_archive(self):
        self.assertEqual(validate(DOC), (3, 15))

    def test_event_word(self):
        d = deepcopy(DOC)
        e = d['events']['collision'][1]
        e['data'] = e['data'][:66] + format(8, '064x') + e['data'][130:]
        with self.assertRaises(ValueError):
            validate(d)

    def test_event_projection(self):
        d = deepcopy(DOC)
        d['events']['collision'][1]['paymentLogIndex'] = 8
        with self.assertRaises(ValueError):
            validate(d)

    def test_reversed_order_metadata(self):
        d = deepcopy(DOC)
        a, b = d['events']['collision']
        a['order'], b['order'] = b['order'], a['order']
        with self.assertRaises(ValueError):
            validate(d)

    def test_document_mismatch(self):
        d = deepcopy(DOC)
        d['invoices']['B']['message']['invoiceId'] = 'SYNTHETIC-C'
        with self.assertRaises(ValueError):
            validate(d)

    def test_registration_inventory(self):
        d = deepcopy(DOC)
        d['events']['missing'].append(d['events']['distinct'][0])
        with self.assertRaises(ValueError):
            validate(d)

    def test_other_reference(self):
        d = deepcopy(DOC)
        d['events']['distinct'][1]['paymentTxRef'] = '0x' + '00' * 32
        with self.assertRaises(ValueError):
            validate(d)


if __name__ == '__main__':
    unittest.main()
