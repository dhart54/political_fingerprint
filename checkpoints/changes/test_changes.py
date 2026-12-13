from copy import deepcopy
import os
import unittest
import compile_change as c


class Changes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = c.json.loads(c.pinned(c.HERE/'evidence.json', c.DIGEST))
        cls.pins = c.build(c.Path(os.environ['INDEX_DIR']))

    def test_nonoverlap(self):
        self.assertTrue(c.disjoint([517,521], [[521,530]], 518,520))
        for pages, spans in [([518], []), ([520], []), ([], [[517,521]]), ([], [[518,518]])]:
            self.assertFalse(c.disjoint(pages, spans, 518,520))
        self.assertFalse(c.disjoint([171], [], 171,177))

    def test_earlier_amendments(self):
        for change in ('missing', 'reorder', 'page', 'substitute', 'adjacent'):
            f = deepcopy(self.data['faa'])
            a = f['events']
            if change == 'missing':
                a.pop()
            elif change == 'reorder':
                a.reverse()
            elif change == 'page':
                a[0]['scan']['ranges'].append([514,522])
            elif change == 'substitute':
                a[2]['scan']['references'].append('546')
            else:
                a[1]['scan']['headings'][0] = 10
            with self.assertRaises(ValueError):
                c.check_sequence(f)

    def test_division_and_insert(self):
        n = self.data['nunn']
        p = c.json.loads((c.HERE.parent/'parts/proof.json').read_text())['2024144']
        for patch in [dict(prior=n['prior'].replace('division C','division N')),
                      dict(partD=n['partD'].replace('Page 180','Page 172')),
                      dict(section=n['section'].replace('180 days','30 days')),
                      dict(next='SEC. 3.'), dict(disposition='postponed')]:
            with self.assertRaises(ValueError):
                c.nunn({**n, **patch}, p, self.pins[1])

    def test_unchanged_denominator(self):
        self.assertEqual([p['operation'] for p in self.pins], ['delete','insert','exception'])
        for p in self.pins:
            self.assertEqual(p['stage'], 'before-offer')
            self.assertEqual(p['action'], p['offer']['action'])
            self.assertEqual(p['action'], p['decision']['action'])
            self.assertNotEqual(p['source'], p['decision']['source'])

    def test_rejected_exception(self):
        g = c.json.loads(c.pinned(c.HERE/'exception.json', c.EXCEPTION))
        prev = c.parts.crosswalk.previous
        _, rows, records = prev.load(c.Path(os.environ['INDEX_DIR']))
        p = records['2023260']
        pin = prev.verify(next(row for row in rows if row['roll'] == '2023260'), p)
        self.assertEqual(c.exception(g, p, pin)['version'], '118-6')
        for patch in [dict(events=g['events'][:-1]), dict(title='Reported H.R. 277'),
                      dict(base='H.R. 277'), dict(lines5='unrelated'),
                      dict(wording=g['wording'].replace('not take effect', 'take effect'))]:
            with self.assertRaises(ValueError):
                c.exception({**g, **patch}, p, pin)
        for prior in [records['2023259'], dict(p, offer=p['digest'])]:
            with self.assertRaises(ValueError):
                c.exception(g, prior, pin)
        for field, value in [('text', 'Page 5, strike lines 10 through 21.'),
                             ('disposition', 'The amendment was agreed to.')]:
            broken = deepcopy(g)
            broken['events'][9][field] = value
            with self.assertRaises(ValueError):
                c.exception(broken, p, pin)
