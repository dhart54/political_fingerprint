import json
import unittest
from audit import HERE, inputs, audit


class Accounts(unittest.TestCase):
    def setUp(self):
        self.packet, self.actions, self.proof = inputs()
        self.entries = self.packet['entries']

    def check(self):
        return audit(self.packet, self.actions, self.proof)

    def test_replay(self):
        rows = self.check()
        self.assertEqual(rows, json.loads((HERE / 'audit.json').read_bytes()))
        self.assertEqual(len(rows), 4)
        self.assertFalse(any(row['reader_context'] for row in rows))
        self.assertEqual([r['proposed_reduction'] for r in rows],
                         [35000000, 13319727, 2063381, 16003526])

    def test_bill_version_year(self):
        for before, after in [('4553', '3838'), ('rh', 'eh'), ('2026', '2025')]:
            p, actions, proof = inputs()
            for key in ['reported', 'identity']:
                p[key] = p[key].replace(before, after)
            with self.assertRaisesRegex(ValueError, 'bill version'):
                audit(p, actions, proof)

    def test_adjacent_same_base_and_same_delta(self):
        # No. 31 is a negative control only. Both dollar figures coincide.
        southwest, great_lakes = self.entries[2], self.entries[4]
        for amount, key in [('$4,063,381', 'clause'), ('$2,063,381', 'amendment')]:
            for entry in [southwest, great_lakes]:
                self.assertIn(amount, entry[key])
        southwest.update(heading=great_lakes['heading'], clause=great_lakes['clause'])
        with self.assertRaisesRegex(ValueError, 'account'):
            self.check()

    def test_nearby_line(self):
        self.entries[2]['amendment'] = self.entries[4]['amendment']
        with self.assertRaisesRegex(ValueError, 'House report'):
            self.check()

    def test_other_commission(self):
        self.entries[1]['clause'] = self.entries[3]['clause']
        with self.assertRaisesRegex(ValueError, 'account'):
            self.check()

    def test_offset_direction_and_amount(self):
        for old, new in [('increased', 'reduced'), ('line 5', 'line 6'), ('35,000', '35,001')]:
            p, actions, proof = inputs()
            e = p['entries'][0]
            e['amendment'] = e['amendment'].replace(old, new)
            with self.assertRaisesRegex(ValueError, 'House report'):
                audit(p, actions, proof)

    def test_joint_line_change_fails_record(self):
        self.entries[2]['amendment'] = self.entries[4]['amendment']
        self.proof['2025233']['reduce_at'] = [63, 14]
        with self.assertRaisesRegex(ValueError, 'Record'):
            self.check()

    def test_title_17_fees(self):
        self.entries[0]['clause'] = 'up to $35,000,000 of fees collected in fiscal year 2026'
        with self.assertRaisesRegex(ValueError, 'Title 17'):
            self.check()

    def test_pending(self):
        self.actions['2025231']['recorded_result'] = 'pending'
        with self.assertRaisesRegex(ValueError, 'action'):
            self.check()
