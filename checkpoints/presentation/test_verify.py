import os
import unittest
import verify as v


class Presentation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.rows, cls.proof = v.load(v.Path(os.environ['INDEX_DIR']))

    def test_stages(self):
        self.assertEqual((self.old['matched'], self.old['unresolved']), (41, 14))
        for row in self.rows:
            pin = v.verify(row, self.proof[row['roll']])
            self.assertEqual(pin['scope'], 'individual-amendment')
            self.assertEqual(pin['decision']['result'], 'rejected')
            self.assertNotIn('member', pin)
            self.assertNotIn('role', pin)
        self.assertIn('failed to vote on passage', self.proof['2023260']['offer'])
        self.assertIn('not pass a joint resolution', self.proof['2023260']['digest'])

    def test_distinct_questions(self):
        for row in self.rows:
            p = self.proof[row['roll']]
            for field in ['designation', 'question', 'printed', 'tally', 'header']:
                for other in self.proof.values():
                    if other != p:
                        with self.assertRaises(ValueError):
                            v.verify(row, {**p, field: other[field]})

    def test_no_summary_or_voice_substitution(self):
        for row in self.rows:
            p = self.proof[row['roll']]
            for patch in [dict(result=p['delay']), dict(question=p['designation']),
                          dict(designation=p['designation'] + ' en bloc'),
                          dict(offer=p.get('digest', '')), dict(offerSource=p['printSource']),
                          dict(authority=''), dict(delay='')]:
                with self.assertRaises(ValueError):
                    v.verify(row, {**p, **patch})
