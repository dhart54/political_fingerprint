"""Offline stage resolver for House passage of H.R. 8800. No text reconstruction.

Run python -B -m unittest test_hr8800_stage here. Pins cover UTF-8 rendered
selections with whitespace collapsed, never whole files. The July 21 rule
governs the July 22 question. Section 5 addresses passage. Section 11(a)
requires the Clerk to add House-passed S. 1383 during engrossment. The order
for engrossment and preparation of the final copy are distinct. No time of
insertion, separate decision on the addition or complete floor text is bound.
"""
from hashlib import sha256
import unittest

ROOT = 'https://www.govinfo.gov/content/pkg/'
RULE = ROOT + 'BILLS-119hres1438eh/html/BILLS-119hres1438eh.htm'
DIGEST = ROOT + 'CREC-2026-07-22/html/CREC-2026-07-22-pt1-PgD759.htm'
RESULT = ROOT + 'BILLS-119hr8800eh/html/BILLS-119hr8800eh.htm'
QUESTION = ('house:119:2:278', '2026-07-22', '119hr8800', 'passage')
PINS = {
    'procedure': (RULE, 'Section 5',
                  '85c20e8e730824dd7abb5af5c9f958ab6324b4acbeb404a54da52afd04debbc5'),
    'addition': (RULE, 'Section 11 through (a)',
                 '2c60c2e41cedb87281cbdb89591c2445affb850beee0c25c04a12cdb4dda7d28'),
    'adoption': (DIGEST, 'H. Res. 1438 sentence ending July 21st.',
                 '05d465f8a9a0197f5f869694dbb1f7f369b05d707021da6afdc963ad367989e0'),
    'passage': (DIGEST, 'FY 2027 authorization heading through Roll No. 278.',
                'c385675a7bfd2c222fd53bfa5d70496b334166a84058508d4f8b7f21c6231389'),
    'result': (RESULT, 'House passage attestation dated July 22, 2026',
               'f18bd85c6b87c0a502bd3f7c1f9460fd198e5df32c654f63c6d645d87a5c72dd'),
}


def fingerprint(span):
    return sha256(' '.join(span.split()).encode()).hexdigest()


def resolve(question, evidence):
    """Accept independently extracted (official URL, locator, fingerprint) tuples."""
    if question != QUESTION or evidence.get('passage') != PINS['passage']:
        return {}
    links = {'passage': DIGEST, 'floor_text': None}
    if all(evidence.get(k) == PINS[k] for k in ('adoption', 'procedure', 'addition')):
        links['engrossment_instruction'] = RULE
    if evidence.get('result') == PINS['result']:
        links['house_engrossed_result'] = RESULT
    return links


class Passage(unittest.TestCase):
    def test_bound(self):
        self.assertEqual(resolve(QUESTION, dict(PINS)), dict(
            passage=DIGEST, floor_text=None, engrossment_instruction=RULE,
            house_engrossed_result=RESULT))

    def test_question(self):
        for i, other in enumerate(('house:119:2:277', '2026-07-21', '119s1383', 'amendment')):
            self.assertEqual(resolve(QUESTION[:i] + (other,) + QUESTION[i+1:], PINS), {})
        self.assertEqual(resolve(QUESTION, dict(PINS, passage=PINS['adoption'])), {})

    def test_no_substitution(self):
        for k in ('adoption', 'procedure', 'addition'):
            url, locator, digest = PINS[k]
            for value in (None, (RESULT, locator, digest), (url, locator, '0'*64)):
                links = resolve(QUESTION, dict(PINS, **{k: value}))
                self.assertNotIn('engrossment_instruction', links)
                self.assertEqual(links['passage'], DIGEST)
        for candidate in (PINS['result'], PINS['addition'], PINS['passage']):
            links = resolve(QUESTION, dict(PINS, floor_text=candidate, result=None))
            self.assertNotIn('house_engrossed_result', links)
            self.assertIsNone(links['floor_text'])
