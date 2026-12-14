"""Offline source metadata only. A header match never clears a byte hold."""
from collections import Counter
from datetime import date
import json
import re
import unittest

import test_archive_amendments as archive


def headers():
    # Decode only the Clerk source prefix through metadata, never member arrays.
    pattern = re.compile(r'^    \{\n      "source_id": "clerk:119:[12]:\d+",\n'
                         r'      "source_type": "house_clerk_roll_call",\n'
                         r'      "url": "[^"]+",\n      "text_version": (?:null|"119:[12]"),\n'
                         r'      "raw_sha256": "[a-f0-9]{64}",\n'
                         r'      "metadata": \{\n(?:        "[^\n]+\n)+      \}', re.M)
    return [json.loads(m[0] + '}') for m in pattern.finditer(
        (archive.BATCH / 'sources.json').read_text(encoding='utf8'))]


def classify(row, source, routes, clerk):
    if archive.match(row, routes, clerk) != 'unique':
        return 'index hold'
    key = row['date'][:4] + str(row['roll'])
    pin = clerk[key]
    m = source['metadata']
    day = date.fromisoformat(row['date'])
    month = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[day.month - 1]
    expected = {
        'congress': '119', 'session': {1: '1st', 2: '2nd'}[row['session']],
        'rollcall-num': str(row['roll']), 'legis-num': pin['official_xml_measure'],
        'vote-question': pin['official_question'], 'amendment-num': pin['amendment_num_raw'],
        'amendment-author': pin['amendment_author'],
    }
    if (source.get('source_id') != row['action_id'].replace('house:', 'clerk:')
            or source.get('source_type') != 'house_clerk_roll_call'
            or m.get('action-date') not in (f'{day.day}-{month}-{day.year}', f'{day.day:02}-{month}-{day.year}')
            or source.get('text_version') not in (None, '119:' + str(row['session']))
            or source.get('url') != pin['url'] or any(m.get(k) != v for k, v in expected.items())):
        return 'identity hold'
    if not re.fullmatch('[a-f0-9]{64}', source.get('raw_sha256') or ''):
        return 'missing digest'
    return 'same digest' if source['raw_sha256'] == pin['xml_sha256'] else 'unexplained drift'


class CaptureIdentity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base = archive.ArchiveAmendments
        base.setUpClass()
        cls.routes, cls.clerk = base.routes, base.clerk
        review = json.loads((archive.BATCH / 'membership_review.json').read_bytes())
        if archive.digest(review['records']) != '04bf3dd7186a6aad54cef3c9b304e8255b23ba84567a540eafc5ea3aeb8cf45e':
            raise ValueError('review drift')
        ids = {x['action_id'] for x in review['records']
               if x['disposition'] == 'interpreted_substantive_directional'}
        sources = headers()
        cls.pairs = []
        for row in base.rows:
            if row['action_id'] in ids:
                source, = [s for s in sources if s['source_id'] == row['action_id'].replace('house:', 'clerk:')]
                cls.pairs.append((row, source))

    def test_frozen_capture_partition(self):
        counts = Counter()
        held = {}
        for row, source in self.pairs:
            state = classify(row, source, self.routes, self.clerk)
            counts[state] += 1
            if state == 'unexplained drift':
                held[row['date'][:4] + str(row['roll'])] = source['raw_sha256']
        self.assertEqual(counts, {'same digest': 5, 'unexplained drift': 10})
        self.assertEqual(archive.digest(held),
                         'a98940a52bb78e86d0d2e0665452e93cb97673e3cf09a2f560b05e538d4142e3')

    def test_digest_cannot_override_wrong_question(self):
        row, source = next(pair for pair in self.pairs if pair[0]['action_id'] == 'house:119:1:254')
        exact = dict(source, raw_sha256=self.clerk['2025254']['xml_sha256'])
        self.assertEqual(classify(row, exact, self.routes, self.clerk), 'same digest')
        for field, value in [('vote-question', 'On Passage'), ('amendment-num', '20'),
                             ('legis-num', 'H R 4553'), ('action-date', '11-Sep-2025'),
                             ('rollcall-num', '253'), ('session', '2nd'), ('amendment-author', '')]:
            bad = dict(exact, metadata={**exact['metadata'], field: value})
            self.assertEqual(classify(row, bad, self.routes, self.clerk), 'identity hold')
        self.assertEqual(classify(row, dict(exact, text_version='119:2'), self.routes, self.clerk), 'identity hold')
        self.assertEqual(classify(row, dict(exact, url=''), self.routes, self.clerk), 'identity hold')
        self.assertEqual(classify(row, dict(exact, raw_sha256=None), self.routes, self.clerk), 'missing digest')
