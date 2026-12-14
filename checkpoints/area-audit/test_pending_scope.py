"""Four pending questions. Check archived source scope only. No admission or member inference."""
import hashlib
import json
import re
import unittest

import test_archive_amendments as archive
import test_capture_identity as capture

# Roll, vehicle, printed number, Clerk order, outcome, exact retained offer extent and digest.
CASES = (
    (259, 8800, 6, 6, 'Failed', 0, 26180, '54b0308a036b6eb7cb7ee394976044720cc197bbff7e38a9c3156148918e11bb'),
    (262, 8800, 9, 9, 'Failed', 41632, 44227, 'bc0830d88d2c9de14edb6752b8c688f5ce0fd1c9a2eb05347c0eead07d0ec0bb'),
    (275, 8800, 44, 20, 'Agreed to', 0, 2210, '3f3e48f2b93b77dbc678c28d23fbc24cea07202a00b6be1134300bc0e22714b5'),
    (242, 8595, 6, 4, 'Failed', 0, 795, '1dd5a6ee1e973f0df93c33b82b49bb4eb32832a898a1e90ced5040a0ab2b7c47'),
)


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


class PendingScope(unittest.TestCase):
    def test_offer_boundaries_and_dispositions(self):
        base = archive.ArchiveAmendments
        base.setUpClass()
        review = json.loads((archive.BATCH / 'membership_review.json').read_bytes())
        self.assertEqual(review.pop('review_sha256'), archive.digest(review))
        self.assertEqual(archive.digest(review), '30c26d76abb0ad6c12037482d9d50b73379da06c6f7469bed4392f9fe2f76623')
        headers = capture.headers()
        # Extract only referenced non-Clerk source objects from the formatted archive.
        data = (archive.BATCH / 'sources.json').read_text()
        offers = {}
        for roll, bill, number, order, result, start, stop, pin in CASES:
            action = f'house:119:2:{roll}'
            row, = [r for r in base.rows if r['action_id'] == action]
            item, = [r for r in review['records'] if r['action_id'] == action]
            self.assertEqual(item['disposition'], 'pending_interpretation')
            clerk, = [c for c in headers if c['source_id'] == f'clerk:119:2:{roll}']
            self.assertEqual(capture.classify(row, clerk, base.routes, base.clerk), 'same digest')
            self.assertEqual(clerk['metadata']['vote-result'], result)
            route, = [r for r in base.routes if r['roll'] == f'2026{roll}']
            self.assertEqual((route['measure'], route['printed'], route['clerk_order'], route['part']),
                             (f'119hr{bill}', str(number), str(order), 'A'))
            self.assertEqual(route['offered'], row['date'])
            texts = []
            for ref in item['sources'][1:]:
                sid = ref['source_id']
                self.assertTrue(sid.startswith(('congressional-record:', 'govinfo:')))
                prefix = '    {\n      "source_id": ' + json.dumps(sid) + ','
                self.assertEqual(data.count(prefix), 1)
                doc, _ = json.JSONDecoder().raw_decode(data, data.index(prefix) + 4)
                for field in ('url', 'raw_sha256', 'governed_bytes_sha256'):
                    self.assertEqual(doc[field], ref[field])
                texts.append(doc['text'])
            offer = texts[0][start:stop]
            self.assertEqual(sha(offer), pin)
            self.assertTrue(offer.startswith(f'AMENDMENT NO. {number} OFFERED BY'))
            self.assertEqual(offer.count('AMENDMENT NO.'), 1)
            offers[roll] = ' '.join(re.sub(r'- *\n', '', offer).split())
            if bill == 8800:
                self.assertEqual(sha(texts[-1]), '0125c13fda655bd51ed82df711625ea0f79a8c9a659bde7c1cc9f6d3dcef8126')
                self.assertIn('Rules Committee Print 119-33 shall be considered as adopted', ' '.join(texts[-1].split()))
            else:
                self.assertIn('Page 42, strike line 6 through line 10.', offers[roll])
                self.assertIn('ayes appeared to have it', offers[roll])
                self.assertIn('[Roll No. 242]', texts[1])
                self.assertIn('So the amendment was rejected.', texts[1])
                self.assertEqual(sha(texts[2]), 'ee9350f572433c3ec74a5548fb596dc634a41df99c9f6d35f9e29908895e6c91')
                self.assertIn('$139,575,000', texts[2])
        self.assertIn('Secretary of Defense may certify', offers[259])
        self.assertIn('to create any Federal property interest', offers[259])
        self.assertNotIn('Santa Ynez', offers[259])
        self.assertIn('does not include the chemical treatment', offers[262])
        self.assertIn('180 days after the date of the enactment of this subsection', offers[275])
        self.assertIn('as of the date of the enactment of this section', offers[275])
        self.assertIn('not primarily used for speed enforcement', offers[275])
