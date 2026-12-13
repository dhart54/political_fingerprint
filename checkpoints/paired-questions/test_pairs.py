import json
import os
from pathlib import Path
import unittest

from pairs import ROOT, SCOPE, digest, resolve, select, verify


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.raw = Path(os.environ['QUEUE']).read_bytes()
        self.receipt = (ROOT / 'evidence.json').read_bytes()
        self.rows = resolve(self.raw, self.receipt)

    def test_replay(self):
        self.assertEqual(self.rows, list(map(json.loads, (ROOT / 'questions.ndjson').read_bytes().splitlines())))
        self.assertEqual(len(self.rows), 6)
        self.assertEqual(len({x['operative_sha256'] for x in self.rows}), 3)
        for x in self.rows:
            self.assertEqual((x['review_credit'], x['proposal_credit']), (0, 0))
            self.assertEqual(x['frozen']['verification'], 'unreviewed')

    def test_pairs(self):
        for left, right in zip(self.rows[::2], self.rows[1::2]):
            self.assertEqual(left['superseded_by'], right['stage']['roll'])
            self.assertEqual(right['supersedes'], left['stage']['roll'])
            self.assertEqual(left['operative_sha256'], right['operative_sha256'])
            self.assertEqual(left['stage']['result'], 'rejected')
            self.assertEqual(right['stage']['result'], 'agreed to')
        self.assertEqual(self.rows[1]['stage']['procedure'], 'Yea-And-Nay')
        self.assertTrue(self.rows[0]['recap_ambiguous'])
        self.assertEqual(self.rows[5]['preliminary_voice'], 'noes')

    def test_drift(self):
        for raw, receipt in [(self.raw.replace(b'2023550', b'2023549'), self.receipt),
                             (self.raw, self.receipt.replace(b'true', b'false'))]:
            with self.assertRaises(ValueError):
                resolve(raw, receipt)


@unittest.skipUnless(os.getenv('SPANS'), 'requires bounded public passages')
class Official(unittest.TestCase):
    def setUp(self):
        self.raw = Path(os.environ['QUEUE']).read_bytes()
        self.receipt = (ROOT / 'evidence.json').read_bytes()
        self.parts = Path(os.environ['SPANS']).read_bytes()
        self.rows = select(self.raw)

    def test_checked(self):
        self.assertEqual(resolve(self.raw, self.receipt, json.loads(self.parts)),
                         resolve(self.raw, self.receipt))

    def test_no_bridge(self):
        for roll in SCOPE:
            for key, phrase in [('house', 'de novo'), ('house', 'were decisive'),
                                ('recap', 'rejected by the House')]:
                with self.subTest(roll=roll, phrase=phrase):
                    data = json.loads(self.parts)
                    part = data[roll[4:]][key]
                    part['s'] = part['s'].replace(phrase, 'unknown')
                    with self.assertRaises(ValueError):
                        verify(self.rows, data)

    def test_wrong_stage(self):
        for roll in SCOPE:
            for x, y in [('first', 'second'), ('committee', 'house'), ('agreement', 'rejection')]:
                with self.subTest(roll=roll, x=x):
                    data = json.loads(self.parts)
                    pair = data[roll[4:]]
                    pair[x]['s'], pair[y]['s'] = pair[y]['s'], pair[x]['s']
                    with self.assertRaises(ValueError):
                        verify(self.rows, data)

    def test_prior_year_control(self):
        data = json.loads(self.parts)
        offer = data['266']['offer']
        body = 'Every office' + offer['s'].split('Every office')[1]
        previous = body.replace('each such office', 'such offices')
        control = json.loads((ROOT.parent / 'record-questions/evidence.json').read_bytes())
        self.assertEqual(digest(previous.encode()), control['norman_body']['sha256'])
        self.assertNotEqual(body, previous)
        offer['s'] = offer['s'].replace(body, previous)
        with self.assertRaisesRegex(ValueError, 'sections disagree'):
            verify(self.rows, data)
        data['266']['engrossed']['s'] = data['266']['engrossed']['s'].replace(body, previous)
        with self.assertRaisesRegex(ValueError, 'changed passage'):
            resolve(self.raw, self.receipt, data)

    def test_missing_or_contradictory(self):
        data = json.loads(self.parts)
        del data['290']['offer']
        with self.assertRaisesRegex(ValueError, 'missing'):
            verify(self.rows, data)
        data = json.loads(self.parts)
        header = data['549']['second']
        header['s'] = header['s'].replace('Yea-And-Nay', 'Recorded Vote')
        with self.assertRaisesRegex(ValueError, 'Clerk'):
            verify(self.rows, data)
