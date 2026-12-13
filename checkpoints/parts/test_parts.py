import os
import unittest
import resolve as r


class Parts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.rows, cls.proof = r.load(r.Path(os.environ['INDEX_DIR']))

    def test_partition(self):
        for row, fields in zip(self.rows, [('B', True, False), ('A', False, True), ('E', True, True)]):
            audit, pin = r.resolve(row, self.proof[row['roll']])
            self.assertEqual((audit['floor'], audit['question'], audit['bodyVerified']), fields)
            self.assertEqual(pin is not None, fields[1])

    def test_no_deemed_or_adjacent(self):
        for row in self.rows:
            p = self.proof[row['roll']]
            for patch in [dict(part=p['other']), dict(designation=p.get('nextFloor', p['base'])),
                          dict(heading=p.get('adjacent', p['other'])), dict(question=p['initial']),
                          dict(rule=''), dict(base=''), dict(result='pending')]:
                with self.assertRaises(ValueError):
                    r.resolve(row, {**p, **patch})

    def test_no_hyphen_inference(self):
        p = self.proof['2024144']
        for patch in [dict(htmlPrint=p['htmlPrint'].replace('al-\n', 'al\n')),
                      dict(htmlOffer=p['htmlOffer'].replace('al-Shabaab', 'alShabaab')),
                      dict(htmlHeading=p['base']), dict(htmlOfferSource=p['printSource'])]:
            _, pin = r.resolve(self.rows[2], {**p, **patch})
            self.assertNotIn('offer', pin)
            self.assertEqual(pin['decision']['result'], 'agreed to')

    def test_no_silent_clerk_repair(self):
        p = self.proof['2023575']
        header = [line.replace('Part B', 'Part A') for line in p['header']]
        with self.assertRaises(ValueError):
            r.resolve(self.rows[1], {**p, 'header': header})
