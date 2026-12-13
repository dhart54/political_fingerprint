import os
import unittest
import overnight as o


class Overnight(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row, cls.p, cls.rule = o.load(o.Path(os.environ['INDEX_DIR']))

    def test_distinct(self):
        pin = o.verify(self.row, self.p, self.rule)
        self.assertEqual((pin['printed'], pin['clerkOrder'], pin['action']), ('68', '48', 'house:118:1:75'))
        self.assertLess(pin['offer']['date'], pin['recorded'])
        self.assertEqual(pin['decision']['result'], 'rejected')

    def test_no_adjacent_or_stage_swap(self):
        p = self.p
        for patch in [dict(question=p['question'].replace('68', '67')),
                      dict(designation=p['designation'].replace('68', '48')),
                      dict(question=p['question'].replace('75', '74')), dict(delay=''),
                      dict(order=p['order'].replace('68', '67')), dict(result='agreed to'),
                      dict(offerSource=p['questionSource']), dict(questionSource=p['orderSource']),
                      dict(text=p['text'].replace('line 4', 'line 5')), dict(header=p['header'][:-1])]:
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                o.verify(self.row, {**p, **patch}, self.rule)
