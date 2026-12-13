import os
import unittest
import packages as p


class Packages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = p.Path(os.environ['INDEX_DIR'])
        cls.audit = p.replay(cls.directory)
        cls.rows = [p.json.loads(x) for x in (p.HERE/'scope.ndjson').read_text().splitlines()]
        cls.proofs = p.json.loads((p.HERE/'proof.json').read_text())
        cls.items = p.json.loads((p.HERE/'components.json').read_text())

    def test_partition(self):
        a = self.audit
        self.assertEqual((a['frozen'], a['matched'], a['unresolved']), (55, 41, 14))
        self.assertEqual([len(q['componentNumbers']) for q in a['packages']], [55, 17, 7])
        self.assertEqual([q['textHolds'] for q in a['packages']], [
            [240,245,246,247,248,257,260,264,270,275,279,289,290], [85,88,93,101], []])

    def test_package_only(self):
        for q in self.audit['packages']:
            self.assertTrue(p.accepts(self.directory, q))
            for delta in [dict(componentNumbers=q['componentNumbers'][:1]), dict(separate=True),
                          dict(stage='passage'), dict(record=q['report']), dict(result='enacted'),
                          dict(textHolds=[], componentProof=''), dict(decision=q['houseEnGros'])]:
                self.assertFalse(p.accepts(self.directory, {**q, **delta}))

    def test_membership(self):
        for row in self.rows:
            key = row['roll']
            items = self.items[key]
            for changed in [items[:-1], items[::-1], items + items[:1], self.items['2025180'] + items]:
                with self.assertRaises(ValueError):
                    p.verify(row, self.proofs[key], changed)

    def test_stage(self):
        for row in self.rows:
            key = row['roll']
            proof = self.proofs[key]
            for delta in [dict(roll='[Roll No. 298]'), dict(result='The amendments were agreed to.'),
                          dict(question=proof['postponed']), dict(later=proof['result']),
                          dict(authority=''), dict(record=proof['report'])]:
                with self.assertRaises(ValueError):
                    p.verify(row, {**proof, **delta}, self.items[key])

    def test_order_and_delay(self):
        a, b, c = self.audit['packages']
        self.assertNotEqual(a['recorded'], a['offered'])
        self.assertEqual((self.rows[1]['clerk_order'], b['package']), ('28', 4))
        self.assertFalse(p.accepts(self.directory, dict(b, package=28)))
        self.assertIn('designee of Chairman COLE', self.proofs[c['roll']]['designation'])

    def test_no_typographic_waivers(self):
        for other in ['a b', 'AB', 'ab_', 'a–b', 'ab.']:
            self.assertTrue(p.compare('ab', other)['edits'])
        self.assertFalse(p.compare('ab', 'ab')['edits'])
