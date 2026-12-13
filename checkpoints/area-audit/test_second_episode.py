from dataclasses import replace
import unittest
import second_episode as s


class Episodes(unittest.TestCase):
    def test_distinct(self):
        rows, review = s.reviewed()
        a, b = rows['2023225'], rows['202523']
        self.assertEqual(s.pair(a, b, rows, review), 'independent')
        self.assertEqual(s.pair(b, a, rows, {}), 'unknown')
        self.assertEqual(s.pair(rows['2023715'], rows['2025151'], rows, review), 'related legislative episode')
        self.assertEqual(s.pair(rows['202583'], rows['202580'], rows, review), 'same measure')
        swapped = replace(a, wording=b.wording)
        self.assertEqual(s.pair(swapped, b, rows, review), 'unverified')

    def test_stage_falsifiers(self):
        for bad in ['question', 'clerk', 'order', 'result', 'admissions', 'page', 'title', 'report']:
            p = s.packet()
            one, two = p['edits']
            if bad == 'question':
                p['question'] = two['question']
            elif bad == 'clerk':
                p['clerk'] = one['clerk']
            elif bad == 'order':
                p['edits'].reverse()
            elif bad == 'result':
                two['outcome'] = one['outcome']
            elif bad == 'admissions':
                p['eh']['section2'] = p['eh']['section2'].replace('who admits', 'who denies')
            elif bad == 'page':
                p['start']['url'] = two['offer']['url']
            elif bad == 'title':
                p['eh']['url'] = p['eh']['url'].replace('2494eh','2494ih')
            else:
                p['eh']['section3'] = ''
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                s.verify(p)

    def test_owner_and_independent_trust(self):
        rows, _ = s.reviewed()
        a, b = 'fixture-A', 'fixture-B'
        def binding(owner, key):
            return s.FixtureBinding(owner, key, rows[key].digest())
        x, y, z = [binding(a, k) for k in ('2023225', '202523', '202580')]
        other = binding(b, y.roll)
        trusted = {(e.owner, e.roll): e.digest for e in [x, y, z, other]}
        self.assertEqual(s.fixture_eligibility(a, [x, y], trusted), 'independent')
        self.assertEqual(s.fixture_eligibility(a, [x, x], trusted), 'same decision')
        self.assertEqual(s.fixture_eligibility(a, [x, z], trusted), 'different topics')
        for owner, supplied in [(a, [x, other]), (b, [x, y]), (b, [replace(x, owner=b), other]),
                                (a, [x, replace(y, digest=x.digest)]), (a, [x]),
                                (a, [x, dict(owner=a, role='sponsor')])]:
            self.assertEqual(s.fixture_eligibility(owner, supplied, trusted), 'unknown')
