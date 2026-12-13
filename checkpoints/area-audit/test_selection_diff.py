from dataclasses import replace
import json
import unittest

from selection_diff import (EDITION, FIXTURE_PINS, OWNERS, Inventory, Selection, compare,
                            digest, example, shadow, synthetic)

A, B = OWNERS
X, Y, P = '2023236', '202532', '202533'


def sealed(inv, sel):
    # Deliberately reseal invalid examples to exercise checks beyond byte identity.
    return compare(A, inv, sel, {(A, EDITION, 'inventory'):inv.pin(),
                                 (A, EDITION, 'selection'):sel.pin()})


def link(inv, selected=(Y,)):
    packet = json.loads(shadow(A, {A:inv.data}))
    return Selection(A, EDITION, inv.pin(), digest(packet), selected)


class Diff(unittest.TestCase):
    def test_exact_partition_and_shared_case(self):
        expected = dict(selected={'direct review verified':[Y]},
                        withheld={'known irrelevant':[P], 'reviewed-not-selected':[X],
                                  'unreviewed':['mock-offer'], 'held source':['mock-sponsor'],
                                  'conflicting attribution':['mock-cosign']},
                        unexplained_omissions=[X], represented_by={}, confirmed_absent=[],
                        unobserved=['mock-voice'])
        for owner in OWNERS:
            own = {k:v for k,v in FIXTURE_PINS.items() if k[0] == owner}
            self.assertEqual(compare(owner,*example(owner),own),expected)
            self.assertEqual(compare(owner,*example(owner),FIXTURE_PINS),expected)

    def test_no_silent_omission_excuse(self):
        inv, sel = example(A)
        result = sealed(inv,replace(sel,represented_by=((X,Y),)))
        self.assertEqual(result['unexplained_omissions'],[])
        self.assertEqual(result['represented_by'],{X:Y})
        other = Inventory(A,EDITION,synthetic(A,{X:'direct',P:'direct'}))
        with self.assertRaises(ValueError):
            sealed(other,replace(link(other,(P,)),represented_by=((X,P),)))

    def test_missing_is_not_absent_or_irrelevant(self):
        inv = Inventory(A,EDITION,synthetic(A,{X:None,Y:'direct',P:'context'}),absent=('mock-voice',))
        result = sealed(inv,link(inv))
        self.assertEqual(result['confirmed_absent'],['mock-voice'])
        self.assertNotIn('mock-voice',result['unobserved'])
        self.assertEqual(result['withheld'],{'review unverified':[X],'context only':[P]})
        for bad in (replace(inv,absent=(X,)),replace(inv,unreviewed=(Y,))):
            with self.assertRaises(ValueError):
                sealed(bad,link(bad))

    def test_reject_unbound_repeated_or_held(self):
        inv, sel = example(A)
        for keys in ((X,Y),(Y,Y),(P,),('mock-sponsor',),('mock-offer',),('mock-cosign',),
                     ('mock-voice',),('unlisted',)):
            with self.subTest(keys=keys), self.assertRaises(ValueError):
                sealed(inv, replace(sel,selected=keys))

    def test_foreign_material_even_when_resealed(self):
        inv, sel = example(A)
        foreign, other = example(B)
        with self.assertRaises(ValueError):
            sealed(inv,other)
        inv.data['bindings'][0] = foreign.data['bindings'][0]
        with self.assertRaises(ValueError):
            sealed(inv,link(inv))
        inv, sel = example(A)
        inv.data['reviews'][0] = foreign.data['reviews'][0]
        with self.assertRaises(ValueError):
            sealed(inv,link(inv))

    def test_wrong_edition_or_digest(self):
        inv, sel = example(A)
        for bad in (replace(sel,edition='old'),replace(sel,inventory_pin='wrong'),
                    replace(sel,shadow_pin='stale')):
            with self.assertRaises(ValueError):
                sealed(inv,bad)
        with self.assertRaises(ValueError):
            compare(A,inv,replace(sel,selected=(X,)),FIXTURE_PINS)
        inv.data['stages'][X] = 'altered'
        with self.assertRaises(ValueError):
            compare(A,inv,sel,FIXTURE_PINS)
