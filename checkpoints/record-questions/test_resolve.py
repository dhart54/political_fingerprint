import json
import os
from pathlib import Path
import unittest

from resolve import HERE, resolve


class Snapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.queue = Path(os.environ['QUEUE']).read_bytes()
        cls.pins = (HERE / 'evidence.json').read_bytes()
        cls.items = list(resolve(cls.queue, cls.pins))

    def test_receipt(self):
        self.assertEqual(self.items, [json.loads(line) for line in
                                     (HERE / 'questions.ndjson').read_bytes().splitlines()])
        self.assertEqual(len(self.items), 4)
        for item in self.items:
            self.assertEqual(item['proposal_credit'], 0)
            self.assertEqual(item['review_credit'], 0)
            self.assertEqual(item['frozen']['verification'], 'unreviewed')
            self.assertTrue(set(item['evidence_keys']) <= json.loads(self.pins).keys())

    def test_de_novo(self):
        a, b = self.items[:2]
        self.assertEqual(a['operative_sha256'], b['operative_sha256'])
        self.assertEqual(a['superseded_by'], b['frozen']['roll'])
        self.assertEqual(b['supersedes'], a['frozen']['roll'])
        self.assertEqual(a['ayes'], a['noes'])
        self.assertEqual((b['ayes'], b['noes']), (214, 213))
        self.assertNotEqual(a['forum'], b['forum'])

    def test_negative_controls(self):
        m, s = self.items[2:]
        self.assertNotIn('page', m['frozen'])
        self.assertEqual(m['offer_page'], 'H4180')
        self.assertNotEqual(s['record_issue'], s['frozen']['offered'])
        self.assertNotEqual(s['operative_sha256'], json.loads(self.pins)['scholten']['sha256'])
        self.assertEqual(s['voice_before_postponement'], 'noes')

    def test_drift(self):
        for raw, pins in [(self.queue.replace(b'2023311', b'2023312'), self.pins),
                          (self.queue, self.pins.replace(b'H3524', b'H3525'))]:
            with self.assertRaises(ValueError):
                list(resolve(raw, pins))


@unittest.skipUnless(os.getenv('SPANS'), 'requires separate official passages')
class Official(unittest.TestCase):
    def test_passages_and_faults(self):
        queue = Path(os.environ['QUEUE']).read_bytes()
        pins = (HERE / 'evidence.json').read_bytes()
        raw = Path(os.environ['SPANS']).read_bytes()
        self.assertEqual(list(resolve(queue, pins, json.loads(raw))), list(resolve(queue, pins)))
        for key, old, new in [('q311', '311]', '312]'), ('q312', 'de novo', 'again'),
                              ('change', '431', '430'), ('mace', 'No. 15', 'No. 14'),
                              ('clerk150', ', as Modified', ''), ('end311', 'rejected', 'agreed to'),
                              ('scholten', 'designee', 'sponsor'), ('mace_eh', '347', '348')]:
            with self.subTest(key=key):
                spans = json.loads(raw)
                self.assertIn(old, spans[key]['s'])
                spans[key]['s'] = spans[key]['s'].replace(old, new)
                with self.assertRaises(ValueError):
                    list(resolve(queue, pins, spans))
        spans = json.loads(raw)
        del spans['mace']
        with self.assertRaisesRegex(ValueError, 'no match'):
            list(resolve(queue, pins, spans))
