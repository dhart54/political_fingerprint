"""Synthetic reference only. No selector imports, reader output or member data."""
from itertools import combinations, permutations
import unittest


# (owner, key, form, caveat, episode). Repeated editions of a proposal
# share a key and episode. Never decide a conflict by arrival order.
def compare(rows, owner, *, equal_specificity=False):
    claims = {}
    for subject, key, form, limit, episode in rows:
        if subject == owner:
            claims.setdefault(key, set()).add((form, limit, episode))
    admitted = {}
    for key, variants in claims.items():
        if len(variants) != 1:
            continue
        form, limit, episode = next(iter(variants))
        if form not in ('authorization', 'condition') or limit not in ('general', 'specific') or not episode:
            continue
        admitted[key] = (equal_specificity or form == 'condition', limit == 'specific')
    return {(a, b): a if admitted[a] > admitted[b] else b if admitted[b] > admitted[a]
            else None for a, b in combinations(sorted(admitted), 2)}


class Sensitivity(unittest.TestCase):
    def test_authorization_assumption(self):
        rows = [('A', k, form, 'specific', k) for k, form in
                [('a', 'authorization'), ('b', 'condition'),
                 ('c', 'condition'), ('d', 'condition')]]
        reference = compare(rows, 'A')
        self.assertEqual({pair: key for pair, key in reference.items() if key},
                         {('a', k): k for k in 'bcd'})
        self.assertEqual(compare(rows, 'A', equal_specificity=True),
                         dict.fromkeys(reference))
        peer = [('B', k, 'authorization', limit, ep) for _, k, _, limit, ep in rows]
        for order in permutations(rows):
            self.assertEqual(compare(list(order) + rows * 3 + peer, 'A'), reference)
        for omitted in 'abcd':
            subset = [r for r in rows if r[1] != omitted]
            self.assertEqual(compare(subset, 'A'),
                             {k: v for k, v in reference.items() if omitted not in k})

    def test_caveat_and_conflict(self):
        a = ('A', 'a', 'condition', 'specific', 'one')
        b = ('A', 'b', 'condition', 'general', 'two')
        self.assertEqual(compare([a, b], 'A'), {('a', 'b'): 'a'})
        self.assertEqual(compare([a, b, (*a[:3], None, 'one')], 'A'), {})
        self.assertEqual(compare([a, (*b[:3], None, 'two')], 'A'), {})
        self.assertEqual(compare([a, b], 'B'), {})
