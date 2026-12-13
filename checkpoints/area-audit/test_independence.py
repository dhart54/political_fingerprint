from dataclasses import asdict, replace
import unittest

import independence as i


class Independence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = i.catalog()

    def test_partition_and_limits(self):
        audit = i.report()
        self.assertEqual([len(v['decisions']) for v in audit['areas'].values()], [2, 2, 1, 1])
        self.assertEqual(sum(a['independent_pairs'] for a in audit['areas'].values()), 0)
        self.assertEqual(set(self.rows), {'202580','202583','2025151','2023715','202533','202523'})
        for key in ['member_support', 'initiative', 'first_read']:
            self.assertIsNone(audit[key])
        for d in self.rows.values():
            self.assertTrue(d.limitation and d.limitation_source.startswith('https://'))
            self.assertEqual(i.pair(d, d, self.rows, {}), 'same decision')

    def test_two_rolls_one_bill(self):
        a, b = self.rows['202580'], self.rows['202583']
        self.assertIn('‘‘$1’’', a.wording)
        self.assertIn('$50,000 or more', b.wording)
        self.assertEqual((a.result, b.result), ('Rejected', 'Passed'))
        self.assertEqual(i.pair(a, b, self.rows, {}), 'same measure')

    def test_cross_congress_repeat(self):
        a, b = self.rows['2023715'], self.rows['2025151']
        self.assertNotEqual(a.measure, b.measure)
        self.assertNotEqual(a.wording, b.wording)
        self.assertEqual(i.pair(a, b, self.rows, {}), 'related legislative episode')
        self.assertEqual(i.pair(a, self.rows['202533'], self.rows, {}), 'different topics')

    def test_title_stage_and_role(self):
        a = self.rows['202523']
        base, later = i.passage.load()
        control = base['control']
        self.assertEqual(control['title'], base['senate']['title'])
        self.assertNotEqual(control['trigger'], base['senate']['trigger'])
        for wrong in [replace(a, wording=control['trigger'], source=control['url']),
                      replace(a, stage='ENR', source=later['enrolled']['url']),
                      replace(a, stage='law', source=later['law']['url']),
                      replace(a, result='Failed'), replace(a, limitation=''),
                      dict(asdict(a), role='sponsor'), dict(asdict(a), owner='peer')]:
            self.assertEqual(i.pair(a, wrong, self.rows, {}), 'unverified')

    def test_package_component_and_procedure(self):
        p = i.read('../en-bloc/proof.json',
                   'e712716d68ee54bd51f29c3cd6a225e69912037511728b48547e314d77c9ee56')['2023297']
        self.assertIn('No. 5 consisting of amendment Nos. 236, 237', p['designation'])
        self.assertEqual(p['result'], 'So the en bloc amendments were agreed to.')
        # Synthetic pair harness only. No package enters the four-topic inventory.
        a = replace(self.rows['202533'], area='fixture', episode='package', roll='2023297',
                    measure='118hr2670', day='2023-07-13', kind='package', result='Agreed to',
                    clerk=p['clerk']['url'], question=p['clerk']['header'][2], wording=p['designation'],
                    source=p['record'], locator='En bloc 5', disposition=p['decision'],
                    limitation='One decision', limitation_source=p['record'], stage='offered')
        for kind in ['component', 'procedure', 'voice', 'sponsor']:
            b = replace(a, roll='fixture', kind=kind, locator='236', measure='other', episode='other')
            self.assertEqual(i.pair(a, b, {a.roll:a, b.roll:b}, {}), 'not a separate substantive question')

    def test_synthetic_positive_requires_review_of_both_exact_packets(self):
        a = self.rows['202533']
        b = replace(a, roll='fixture', measure='other', episode='other', wording='different fixture terms',
                    clerk='https://example.invalid/fixture', disposition='https://example.invalid/result',
                    source='https://example.invalid/text', limitation='fixture limit',
                    limitation_source='https://example.invalid/limit')
        def compare(other, reviews):
            return i.pair(other, a, {a.roll:a, other.roll:other}, reviews)
        review = {tuple(sorted([a.digest(), b.digest()])): 'same topic, separate proposals and episodes'}
        self.assertEqual(compare(b, {}), 'unknown')
        self.assertEqual(compare(b, review), 'independent')
        self.assertEqual(compare(replace(b, locator='different section'), review), 'unknown')
        self.assertEqual(compare(replace(b, wording=a.wording), review), 'repeated text')
        self.assertEqual(compare(replace(b, limitation_source=''), review), 'incomplete')
