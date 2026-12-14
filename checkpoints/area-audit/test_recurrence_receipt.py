"""Offline method control only. Run python -B test_recurrence_receipt.py --receipt."""
from dataclasses import replace
import json
import sys
import unittest

from assistance import A, B, C, compare, decisions, packet
from independence import Decision, pair, read


def receipt(rows):
    """Return two traceable decisions only at the reviewed level of comparison."""
    proof = packet()
    catalog = decisions(proof)
    reviews = compare(proof)
    if len(rows) != 2 or any(type(r) is not Decision or r.kind != 'amendment'
                             or catalog.get(r.roll) != r for r in rows):
        return None
    first, second = sorted(rows, key=lambda r: r.roll)
    review = reviews.get(first.roll + ' + ' + second.roll)
    if not review or review['episodes'] != 'independent' or not review['shared_direct_funding_restriction']:
        return None
    contexts = [(proof['authorization'], ('extension', 'origin')),
                (proof['supplemental'], ('account', 'terms'))]
    return dict(
        question='Would the amendment restrict new funding for security assistance to Ukraine?',
        limit='Neither amendment isolated the Ukraine Security Assistance Initiative. Rejection alone establishes no funding level.',
        separate_program_decisions=None, individual_attribution=None,
        decisions=[dict(measure=r.measure, date=r.day, roll=r.roll, stage=r.stage,
                        locator=r.locator, offer=r.wording, effect=effect, limit=r.limitation,
                        outcome=r.result, question_source=r.clerk, text_source=r.source,
                        result_source=r.disposition,
                        context={k: base[k]['url'] for k in keys})
                   for r, effect, (base, keys) in zip((first, second), review['effects'], contexts)]
    )


class Recurrence(unittest.TestCase):
    def setUp(self):
        self.rows = decisions(packet())
        self.a, self.b, self.c = (self.rows[k] for k in (A, B, C))

    def test_reopen_both_decisions_without_component_credit(self):
        out = receipt([self.c, self.a])
        self.assertEqual(out, receipt([self.a, self.c]))
        self.assertIsNone(out['separate_program_decisions'])
        self.assertIsNone(out['individual_attribution'])
        left, right = out['decisions']
        self.assertEqual([left['measure'], right['measure']], ['118hr2670', '118hr8035'])
        self.assertIn('any other Act', left['offer'])
        self.assertIn('Each dollar amount', right['offer'])
        self.assertEqual(set(left['context']), {'extension', 'origin'})
        self.assertEqual(set(right['context']), {'account', 'terms'})
        for item in out['decisions']:
            self.assertEqual(item['outcome'], 'rejected')
            self.assertTrue(item['question_source'].endswith(item['roll']))
            for field in ('text_source', 'result_source'):
                self.assertIn(item['date'], item[field])

    def test_related_study_duplicate_and_incomplete(self):
        for rows in ([self.b, self.c], [self.a, self.a], [self.a], [self.a, self.b]):
            self.assertIsNone(receipt(rows))
        for field in ('stage', 'source', 'disposition', 'wording', 'limitation'):
            altered = replace(self.c, **{field: getattr(self.a, field) + ' altered'})
            self.assertIsNone(receipt([self.a, altered]))
        self.assertIsNone(receipt([self.a, None]))

    def test_same_cycle_companion(self):
        # Synthetic companion identity with changed wording and the same episode.
        other = replace(self.a, roll='fixture', measure='fixture-companion', wording='parallel text')
        catalog = {self.a.roll: self.a, other.roll: other}
        self.assertEqual(pair(self.a, other, catalog, {}), 'related legislative episode')
        self.assertIsNone(receipt([self.a, other]))

    def test_package_is_one_question(self):
        p = read('../en-bloc/proof.json',
                 'e712716d68ee54bd51f29c3cd6a225e69912037511728b48547e314d77c9ee56')['2023297']
        self.assertIn('No. 5 consisting of amendment Nos. 236, 237', p['designation'])
        self.assertEqual(p['result'], 'So the en bloc amendments were agreed to.')
        for kind in ('package', 'component'):
            self.assertIsNone(receipt([self.a, replace(self.c, kind=kind, wording=p['designation'])]))


if __name__ == '__main__':
    if sys.argv[1:] == ['--receipt']:
        data = decisions(packet())
        print(json.dumps(receipt([data[A], data[C]]), indent=2))
    else:
        unittest.main()
