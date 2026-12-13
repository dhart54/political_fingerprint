from copy import deepcopy
import json
import os
from pathlib import Path
import unittest
import triage as t


class Questions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(os.environ['INDEX_DIR'])
        cls.rows, cls.prior = t.baseline(cls.directory)
        cls.row = cls.rows['2023206']
        cls.packet = json.loads(t.pinned(t.HERE/'roy.json', t.PROOF))

    def test_partition(self):
        self.assertEqual(sum(self.prior.values()), 34)
        self.assertEqual(self.prior['2025247'], 2)
        result = t.replay(self.directory)
        self.assertEqual(set(result['pending']) | set(self.prior) | {'2023206'}, set(self.rows))
        self.assertEqual(result['remaining']['resolution amendment'], 4)
        self.assertIsNone(result['formal_role'])
        self.assertEqual(result['flags_preserved'], ['roll-conflict', 'missing-printed-key'])

    def test_swaps(self):
        for index in [0, 2, 3]:
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, 'Clerk stage'):
                packet = deepcopy(self.packet)
                packet['clerk'][1] = packet['clerk'][index]
                t.verify(self.row, packet)
        for roll in ['2023293', '2025188', '202640', '2026123']:
            with self.subTest(roll=roll), self.assertRaisesRegex(ValueError, 'wrong action'):
                t.verify(self.rows[roll], self.packet)

    def test_conflicts(self):
        p = self.packet
        for section, field, value in [
            ('record', 'H2192', p['record']['adjacent']),
            ('record', 'H2193', p['record']['resumed']),
            ('record', 'H2194', 'The ayes appeared to have it.'),
            ('digest', 'D436', p['digest']['D436'].replace('Roy', 'Scanlon')),
            ('adopted', 'section1', p['reported']['section1']),
            ('adopted', 'url', p['reported']['url']),
            ('engrossed', 'A123', p['engrossed']['A123'].replace('whether', 'that')),
            ('engrossed', 'B815', p['engrossed']['B815'].replace('sense of Congress', 'requirement')),
            ('engrossed', 'next', 'SEC. 815. REPEALING REGULATIONS.'),
            ('engrossed', 'stamp', 'Passed the House of Representatives May 10, 2023.'),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                packet = deepcopy(p)
                packet[section][field] = value
                t.verify(self.row, packet)

    def test_header_binding(self):
        header = json.loads(t.pinned(self.directory/'clerk.json', t.CLERK))['2023206']
        for field in header:
            with self.subTest(field=field), self.assertRaises(ValueError):
                t.bind(self.row, dict(header, **{field: ''}))
