from dataclasses import replace
import unittest
import material as m


def fixture(review):
    entries, sources, owners = [], {}, {}
    for d in review.decisions:
        digest = m.sha256(('synthetic ' + d.roll).encode()).hexdigest()
        x = m.Binding('fixture-v1', 'fixture-A', d.roll, d.digest(), d.clerk, digest)
        entries.append(x)
        sources[x.roll, x.source] = digest
        owners[x.edition, x.owner, x.roll] = x.fingerprint()
    key = tuple(sorted(d.digest() for d in review.decisions))
    return dict(edition='fixture-v1', owner='fixture-A', items=entries, source_pins=sources,
                owner_pins=owners, review_pins={key: review})


class Material(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repeat, cls.other = m.findings()
        a, b = cls.repeat.decisions
        # Artificial decisions to exercise a positive eligibility path only.
        first = replace(a, roll='fixture-1', measure='sample-1', episode='first', source='fixture-text-1',
                        clerk='fixture-source-1', wording='Fixture: require annual audits of public clinics.')
        second = replace(b, roll='fixture-2', measure='sample-2', episode='second', source='fixture-text-2',
                         clerk='fixture-source-2', wording='Fixture: require quarterly audits of public clinics.')
        cls.positive = m.Review((first, second), True, True)

    def test_public_and_even_with_synthetic_owner(self):
        self.assertTrue(self.repeat.same_material_question)
        self.assertFalse(self.repeat.independent)
        self.assertFalse(self.other.same_material_question)
        self.assertTrue(self.other.independent)
        for review in (self.repeat, self.other):
            self.assertEqual(m.eligibility(review)['owner_binding'], 'unknown')
            result = m.eligibility(review, **fixture(review))
            self.assertEqual(result['owner_binding'], 'synthetic match')
            self.assertFalse(result['pair_eligible'])
            self.assertIsNone(result['member_pattern'])

    def test_not_just_header_or_common_truncation(self):
        for mutation in ('scope', 'timing', 'version', 'motion', 'adjacent', 'shared'):
            p = m.packet()
            if mutation == 'scope':
                p['early']['section'] = p['early']['section'][:9]
            elif mutation == 'timing':
                p['early']['timing'] = p['late']['timing']
            elif mutation == 'version':
                p['late']['url'] = p['early']['url']
            elif mutation == 'motion':
                p['clerk']['header'][2] = 'Vote Question: On Agreeing to the Amendment'
            elif mutation == 'adjacent':
                p['question']['text'] = p['question']['text'].replace('237', '236')
            else:
                for key in ['early','late']:
                    p[key]['section'] = [line.replace('does not negate', 'negates') for line in p[key]['section']]
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                m.verify(p)

    def test_independent_review(self):
        args = fixture(self.positive)
        result = m.eligibility(self.positive, **args)
        self.assertTrue(result['pair_eligible'])
        self.assertIsNone(result['member_pattern'])
        self.assertFalse(m.eligibility(self.positive, **{**args, 'review_pins':{}})['pair_eligible'])
        forged = replace(self.other, same_material_question=True)
        self.assertFalse(m.eligibility(forged, **fixture(self.other))['pair_eligible'])

    def test_no_borrowed_or_stale_bindings(self):
        args = fixture(self.positive)
        x, y = args['items']
        for patch in [dict(owner='fixture-B'), dict(edition='fixture-v2'), dict(items=[x,x]),
                      dict(items=[x,replace(y, owner='fixture-B')]), dict(items=[x,replace(y, source=x.source)]),
                      dict(items=[x,replace(y, decision_digest=x.decision_digest)]),
                      dict(source_pins={}), dict(owner_pins={}), dict(items=[x, {'role':'sponsor'}])]:
            out = m.eligibility(self.positive, **{**args, **patch})
            self.assertFalse(out['pair_eligible'])
            self.assertEqual(out['owner_binding'], 'unknown')
