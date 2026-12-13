import json
import os
from pathlib import Path
import unittest

from offers import ROOT, match, observe, replay, selected


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.raw = Path(os.environ['QUEUE']).read_bytes()
        self.receipt = (ROOT/'evidence.json').read_bytes()
        self.e = json.loads(self.receipt)
        self.rows = selected(self.raw)

    def test_replay(self):
        actual = replay(self.raw, self.receipt)
        self.assertEqual(actual, list(map(json.loads, (ROOT/'questions.ndjson').read_bytes().splitlines())))
        a, b = actual
        self.assertEqual((a['offer']['page'], a['postponement']['page']), ('H3269', 'H3270'))
        self.assertNotEqual(a['offer']['day_et'], a['postponement']['day_et'])
        self.assertNotEqual(b['offer_issue'], b['offer']['day_et'])
        self.assertEqual((b['offer']['page'], b['postponement']['page']), ('H3277', 'H3278'))
        self.assertEqual((a['recorded_result'], b['recorded_result']), ('Failed', 'Agreed to'))
        for item in actual:
            self.assertEqual(item['review_credit'], 0)
            self.assertEqual(item['proposal_credit'], 0)
            self.assertNotIn('page', item['frozen'])

    def test_same_presenter(self):
        self.e['offers']['20'] = self.e['offers']['22']
        with self.assertRaisesRegex(ValueError, 'wrong printed'):
            match(self.rows, self.e)

    def test_designee(self):
        self.e['offers']['20']['designee'] = True
        with self.assertRaisesRegex(ValueError, 'role mismatch'):
            match(self.rows, self.e)

    def test_other_question(self):
        self.e['questions']['146'] = self.e['questions']['147']
        with self.assertRaisesRegex(ValueError, 'wrong printed'):
            match(self.rows, self.e)

    def test_same_section_number(self):
        self.e['sources']['eh4115'] = self.e['sources']['eh4114']
        with self.assertRaisesRegex(ValueError, 'substituted section'):
            match(self.rows, self.e)

    def test_wrong_date(self):
        self.rows['146']['offered'] = '2026-04-29'
        with self.assertRaisesRegex(ValueError, 'Eastern day'):
            match(self.rows, self.e)

    def test_swapped(self):
        self.e['clerks']['144'] = self.e['clerks']['146']
        with self.assertRaisesRegex(ValueError, 'disagree'):
            match(self.rows, self.e)

    def test_drift(self):
        for raw, receipt in [(self.raw+b' ', self.receipt), (self.raw, self.receipt+b' ')]:
            with self.assertRaises(ValueError):
                replay(raw, receipt)


@unittest.skipUnless(os.getenv('SPANS'), 'requires official passages')
class Sources(unittest.TestCase):
    def test_verified(self):
        raw = Path(os.environ['QUEUE']).read_bytes()
        pins = (ROOT/'evidence.json').read_bytes()
        parts = json.loads(Path(os.environ['SPANS']).read_bytes())
        self.assertEqual(replay(raw, pins, parts), replay(raw, pins))

    def test_incomplete(self):
        parts = json.loads(Path(os.environ['SPANS']).read_bytes())
        del parts['offer2']
        with self.assertRaisesRegex(ValueError, 'incomplete'):
            observe(parts)

    def test_mutations(self):
        raw = Path(os.environ['QUEUE']).read_bytes()
        pins = (ROOT/'evidence.json').read_bytes()
        for key, old, new in [('offer2', '(vi) Trees', '(iv) Trees'),
                              ('printed20', '120 days', '90 days'),
                              ('anchor22424', '0000', '2359'),
                              ('post2', 'ayes', 'noes'),
                              ('roll146', '146]', '147]'),
                              ('end144', 'rejected', 'agreed to')]:
            with self.subTest(key=key):
                parts = json.loads(Path(os.environ['SPANS']).read_bytes())
                self.assertIn(old, parts[key]['s'])
                parts[key]['s'] = parts[key]['s'].replace(old, new)
                with self.assertRaises(ValueError):
                    replay(raw, pins, parts)
