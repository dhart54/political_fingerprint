from dataclasses import replace
import unittest
import owner_check as o
import oversight


class Owner(unittest.TestCase):
    def setUp(self):
        rows, _ = o.reviewed()
        self.sources = {}
        self.owners = {}
        self.items = []
        for roll, action in o.TARGETS.items():
            d = rows[roll]
            digest = o.sha256(('synthetic source ' + action).encode()).hexdigest()
            x = o.Fixture('fixture-A', action, d.digest(), d.clerk, digest)
            self.sources[action, d.clerk] = digest
            self.owners[x.owner, action] = x.fingerprint()
            self.items.append(x)

    def test_independent(self):
        self.assertEqual(set(o.evaluate('fixture-A', self.items, self.sources, self.owners).values()),
                         {'fixture binding verified'})
        for pins in [({}, self.owners), (self.sources, {})]:
            self.assertEqual(set(o.evaluate('fixture-A', self.items, *pins).values()), {'unknown'})

    def test_peer(self):
        for items in [self.items, [replace(x, owner='fixture-B') for x in self.items],
                      [self.items[0], replace(self.items[1], owner='fixture-B')], [{'role':'sponsor'}]]:
            self.assertEqual(set(o.evaluate('fixture-B', items, self.sources, self.owners).values()), {'unknown'})

    def test_one_good_one_bad(self):
        x, y = self.items
        for bad in [[], [x,x], [replace(x, clerk_url=y.clerk_url)],
                    [replace(x, decision_digest=y.decision_digest)], [replace(x, source_digest=y.source_digest)]]:
            result = o.evaluate('fixture-A', bad + [y], self.sources, self.owners)
            self.assertEqual(result, {'2023225':'unknown', '202523':'fixture binding verified'})

    def test_even_trusted_owner_needs_exact_source(self):
        x, y = self.items
        bad = replace(x, source_digest=y.source_digest)
        self.owners[x.owner, x.action] = bad.fingerprint()
        self.assertEqual(o.evaluate(x.owner, [bad], self.sources, self.owners)['2023225'], 'unknown')


class Oversight(unittest.TestCase):
    def test_separate(self):
        self.assertEqual(oversight.relationship(), 'independent')

    def test_no_stage_transfer(self):
        for step, key, value in [('eh','url',oversight.packet()['law']['url']),
                                 ('eh','notice','unannounced only'), ('law','scope','all facilities'),
                                 ('eh','duty','may conduct inspections'), ('clerk','header',[]),
                                 ('clerk','url','https://clerk.house.gov/Votes/202533')]:
            p = oversight.packet()
            p[step][key] = value
            with self.subTest(step=step, key=key), self.assertRaises(ValueError):
                oversight.verify(p)
