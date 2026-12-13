import copy
import json
import os
from pathlib import Path
import unittest

from verify import ROOT, enc, match, pinned, run, scope, unique


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.raw = Path(os.environ['QUEUE']).read_bytes()
        self.rows = scope(self.raw)
        self.e = pinned()

    def test_exact_bytes(self):
        q, a, _ = run(self.raw)
        self.assertEqual(len(q), 484)
        self.assertEqual([x['frozen']['roll'] for x in a],
                         ['2026145', '2026147', '2026148', '2026151', '2026152'])
        for file, data in [('queue', q), ('accepted', a)]:
            self.assertEqual((ROOT/(file+'.ndjson')).read_bytes(), b''.join(map(enc, data)))
            self.assertTrue(all(x['proposal_credit'] == x['review_credit'] == 0 for x in data))
        self.assertEqual(sum(x['status']=='discovery' for x in q), 478)

    def test_absence_is_not_conflict(self):
        q, a, _ = run(self.raw, {})
        self.assertEqual(sum(x['status']=='no_match' for x in q), 6)
        self.assertFalse(a)

    def test_scope(self):
        for raw, packets in [(self.raw+b' ', {}), (self.raw, {'2026144': {}})]:
            with self.assertRaises(ValueError):
                run(raw, packets)
        with self.assertRaises(ValueError):
            json.loads('{"test":1,"test":2}', object_pairs_hook=unique)

    def test_same_section_and_designee(self):
        e = self.e['2026145']
        e['offer']['text_sha256'] = self.e['2026151']['offer']['text_sha256']
        with self.assertRaisesRegex(ValueError, 'operative'):
            match(self.rows['2026145'], e)
        proxy = self.e['2026147']
        self.assertEqual(proxy['offer']['designee_for'], 'Hageman')
        proxy['offer']['designee_for'] = None
        with self.assertRaisesRegex(ValueError, 'role'):
            match(self.rows['2026147'], proxy)

    def test_quotation_hold(self):
        e = self.e['2026149']
        self.assertNotEqual(e['offer']['text_sha256'], e['report']['text_sha256'])
        with self.assertRaisesRegex(ValueError, 'spacing'):
            match(self.rows['2026149'], e)

    def test_wrong_metadata(self):
        for stage, field, val in [('offer','midnight',None), ('offer','page','H3281'),
                                  ('question','voice','ayes'), ('question','number','22'),
                                  ('clerk','question','On Passage'), ('clerk','day','2026-04-29'),
                                  ('clerk','roll','147'), ('report','part','A'),
                                  ('urls','clerk_url','https://clerk.house.gov/Votes/2026147')]:
            with self.subTest(field=field):
                e = copy.deepcopy(self.e['2026148'])
                e[stage][field] = val
                with self.assertRaises(ValueError):
                    match(self.rows['2026148'], e)

    def test_neighbor(self):
        with self.assertRaises(ValueError):
            match(self.rows['2026152'], self.e['2026151'])


@unittest.skipUnless(os.getenv('SPANS'), 'requires fresh bounded official passages')
class Fresh(unittest.TestCase):
    def setUp(self):
        self.raw = Path(os.environ['QUEUE']).read_bytes()
        self.packets = json.loads(Path(os.environ['SPANS']).read_bytes())

    def test_exact(self):
        self.assertEqual(run(self.raw, self.packets), run(self.raw))

    def test_independent_failures(self):
        for key, old, new in [('report','4114','4115'), ('floor','4114','4115'),
                              ('floor','amendment at the desk','amendment as modified'),
                              ('question','145]', '146]'), ('clerk','384','385'),
                              ('result','agreed to','rejected'), ('report_heading','PART B','PART A')]:
            with self.subTest(key=key):
                parts = copy.deepcopy(self.packets)
                self.assertIn(old, parts['2026145'][key])
                parts['2026145'][key] = parts['2026145'][key].replace(old,new)
                q, a, _ = run(self.raw, parts)
                self.assertEqual(len(a), 4)
                self.assertEqual(next(x['status'] for x in q if x['roll']=='2026145'), 'unresolved')

    def test_no_fallback(self):
        del self.packets['2026147']['clerk']
        del self.packets['2026152']
        q, a, _ = run(self.raw, self.packets)
        self.assertEqual(len(a), 3)
        self.assertEqual([x['roll'] for x in q if x['status']=='no_match'], ['2026147','2026152'])

    def test_same_presenter_wrong_offer(self):
        p = self.packets['2026147']
        p['floor'] = p['floor'].replace('No. 22','No. 20')
        q, a, _ = run(self.raw, self.packets)
        self.assertEqual(len(a), 4)
        self.assertIn('printed number', next(x['reason'] for x in q if x['roll']=='2026147'))
