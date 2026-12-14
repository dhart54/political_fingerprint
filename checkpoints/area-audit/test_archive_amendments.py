"""Offline 119th discovery crosswalk. No owner data or display decisions."""
import base64
from collections import Counter
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / 'docs/editorial/shared_candidates'
BATCH = ARCHIVE / 'house_119_infrastructure_batch154_20260916'
QUESTION = 'On Agreeing to the Amendment'


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':')).encode()).hexdigest()


def discovery():
    fields = {'candidate_dispositions', 'action_id', 'session', 'roll', 'date',
              'measure', 'question', 'disposition'}
    file = ARCHIVE / 'house_119_infrastructure_20260916/universe_proposal.json'
    data = json.loads(file.read_bytes(), object_pairs_hook=lambda pairs:
                      {k: v for k, v in pairs if k in fields})
    return [r for r in data['candidate_dispositions']
            if r['question'] == QUESTION and r['disposition'] == 'source_unresolved']


def match(row, routes, clerk):
    session, roll = row['session'], row['roll']
    day = date.fromisoformat(row['date'])
    key = f'{day.year}{roll}'
    raw = re.fullmatch(r'bill_119_(hr|hres)_(\d+)', row['measure'])
    if raw:
        measure = '119' + ''.join(raw.groups())
    elif re.fullmatch(r'H R \d+', row['measure']):
        measure = '119hr' + row['measure'][4:]
    else:
        return 'conflict'
    if (row['action_id'] != f'house:119:{session}:{roll}' or session not in (1, 2)
            or day.year != 2024 + session or row['question'] != QUESTION):
        return 'conflict'
    hits = [r for r in routes if r['roll'] == key]
    if len(hits) > 1:
        return 'ambiguous'
    if not hits and key not in clerk:
        return 'uncovered'
    if not hits or key not in clerk:
        return 'conflict'
    r, c = hits[0], clerk[key]
    if (r['recorded'] != row['date'] or r['session'] != str(session)
            or r['measure'] != measure or c['roll_key'] != f'119-{session}:{roll}'
            or '119' + c['official_xml_measure'].lower().replace(' ', '') != measure
            or not r['question'] == c['official_question'] == QUESTION
            or r['descriptor'] != c['amendment_author']
            or not r['xml'] == c['url'] == f'https://clerk.house.gov/evs/{day.year}/roll{roll:03}.xml'
            or not r['xml_sha'] == c['xml_sha256'] or not r['xml_sha']):
        return 'conflict'
    return 'unique'


class ArchiveAmendments(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        data = base64.b64decode((ROOT / 'checkpoints/bootstrap/amendment-index-public.zip.base64').read_bytes())
        if hashlib.sha256(data).hexdigest() != 'cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e':
            raise ValueError('index changed')
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            cls.routes = json.loads(z.read('official_routes.json'))
            cls.clerk = json.loads(z.read('clerk.json'))
        cls.rows = discovery()

    def test_reconcile(self):
        self.assertEqual(digest(self.rows), '163bf6d9d5798bd1a777b597aa25f2e77c6be34db7e3d971295cdd71c7786d88')
        results = {r['action_id']: match(r, self.routes, self.clerk) for r in self.rows}
        self.assertEqual(len(results), len(self.rows))
        self.assertEqual(Counter(results.values()), {'unique': 83, 'uncovered': 6})
        self.assertEqual({k for k in results if results[k] == 'uncovered'},
                         {f'house:119:1:{n}' for n in (32, 79, 80, 81, 82, 150)})
        review = json.loads((BATCH / 'membership_review.json').read_bytes())
        self.assertEqual(review.pop('review_sha256'), digest(review))
        self.assertEqual(digest(review), '30c26d76abb0ad6c12037482d9d50b73379da06c6f7469bed4392f9fe2f76623')
        self.assertTrue(review['member_neutral'])
        subset = [x for x in review['records'] if x['action_id'] in results]
        self.assertEqual(Counter(x['action_id'] for x in subset), Counter(results.keys()))
        self.assertEqual(Counter(x['disposition'] for x in subset), {
            'interpreted_substantive_directional': 15, 'exact_action_ineligible': 26,
            'procedural_context': 1, 'pending_interpretation': 44, 'source_unresolved': 3})
        self.assertTrue(all(results[x['action_id']] == 'unique' for x in subset
                            if x['disposition'] == 'interpreted_substantive_directional'))

        self.assertEqual(sum(bool(x['flags']) for x in self.routes
                             if x['measure'].startswith('119') and x['question'] == QUESTION
                             and x['roll'] in {t['date'][:4] + str(t['roll']) for t in self.rows}), 16)

    def test_no_adjacent_or_modified_substitution(self):
        row, = [x for x in self.rows if x['action_id'] == 'house:119:1:254']
        target, = [x for x in self.routes if x['roll'] == '2025254']
        self.assertEqual(match(row, [target, target], self.clerk), 'ambiguous')
        for wrong in [dict(row, measure='bill_119_hr_27'), dict(row, date='2025-09-11'),
                      dict(row, session=2), dict(row, question=QUESTION + ', as Modified')]:
            self.assertEqual(match(wrong, self.routes, self.clerk), 'conflict')
        self.assertEqual(match(dict(row, roll=150, session=2, date='2026-04-30',
                                    measure='bill_119_hr_7567', action_id='house:119:2:150'),
                               self.routes, self.clerk), 'conflict')

    def test_designee_and_scope(self):
        actions = json.loads((BATCH / 'generated/shared_action_core.json').read_bytes())['actions']
        self.assertEqual(digest(actions), 'bc0e2480a85dafb5329cc399b41f665b683af8f48a4a3157fa3368c66ea6e196')
        item, = [x for x in actions if x['action_id'] == 'house:119:1:254']
        record, report = [x['passage'] for x in item['claim_source_map']]
        self.assertIn('Representative Davidson of Ohio or His Designee', report)
        self.assertIn('AMENDMENT NO. 20 OFFERED BY MS . GREENE OF', record)
        self.assertIn('as the designee of Mr. DAVIDSON', record.replace('D\nAVIDSON', 'DAVIDSON'))
        self.assertIn('[Roll No. 254]', record)
        self.assertIn('So the amendment was rejected.', record)
        clause = report[report.index('None of the funds'):].strip()
        self.assertIn('or otherwise made available for fiscal year 2026', clause)
        self.assertIn(clause, ' '.join(record.replace('-\n', '').split()))
