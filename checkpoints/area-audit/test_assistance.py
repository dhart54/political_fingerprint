import unittest
from dataclasses import replace
from assistance import A, B, C, compare, decisions, packet, pair, discovery


class Assistance(unittest.TestCase):
    def test_review(self):
        positive, miss = compare(packet()).values()
        self.assertTrue(positive['shared_direct_funding_restriction'])
        self.assertFalse(miss['shared_direct_funding_restriction'])
        for case in (positive, miss):
            self.assertEqual(case['episodes'], 'independent')
            self.assertEqual(case['member_support'], 'unknown')
            self.assertEqual(case['outcomes'], ['rejected'] * 2)

    def test_cannot_inherit(self):
        items = decisions(packet())
        self.assertEqual(pair(items[A], items[C], items, {}), 'unknown')
        copy = replace(items[C], episode=items[A].episode)
        self.assertEqual(pair(items[A], copy, {A: items[A], C: copy}, {}), 'related legislative episode')

    def test_adjacent_or_later(self):
        for field in ('clerk', 'print', 'offer', 'question', 'result'):
            p = packet()
            p[A][field] = p[B][field]
            with self.assertRaises(ValueError):
                compare(p)

    def test_no_substitution(self):
        for group, field, old, new in [
            ('authorization', 'study', 'conduct a feasibility study', 'fund a center'),
            ('authorization', 'priorResult', 'rejected', 'agreed to'),
            ('supplemental', 'account', '$13,772,460,000', '$27,930,780,000'),
            ('supplemental', 'account', '2025', '2024'),
            ('supplemental', 'terms', 'Ukraine', 'another recipient'),
            (A, 'offer', 'any other Act', 'this title'),
            (C, 'offer', 'Each dollar amount', 'One dollar amount')]:
            p = packet()
            self.assertIn(old, p[group][field]['text'])
            p[group][field]['text'] = p[group][field]['text'].replace(old, new)
            with self.assertRaises(ValueError):
                compare(p)

    def test_incomplete(self):
        p = packet()
        del p['authorization']['origin']
        with self.assertRaises(ValueError):
            compare(p)
        with self.assertRaises(ValueError):
            discovery(b'')
