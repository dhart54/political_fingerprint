import json
import unittest
from dataclasses import replace
from member_first import OWNERS, Binding, Review, Trust, admit, catalog, overlap

A, B = OWNERS
E = 'synthetic-edition'
X, Y, P = '2023236', '202532', '202533'
O, C = 'mock-offer', 'mock-cosign'


def fixture(owner, **scope):
    actions = catalog()
    bindings, reviews = [], []
    for key, relevance in scope.items():
        a = actions[key]
        b = Binding(owner, E, key, a.pin(), 'fixture receipt '+owner+' '+key)
        bindings.append(b)
        if relevance:
            reviews.append(Review(key, b.pin(), a.question, relevance, a.limit))
    return bindings, reviews, Trust({(owner, E, b.key): b.pin() for b in bindings},
                                    {(owner, E, r.key): r.pin() for r in reviews})


def run_partition(owner, partitions):
    return admit(owner, E, *partitions[owner])


def read(owner, inputs):
    return json.loads(admit(owner, E, *inputs))


class MemberFirst(unittest.TestCase):
    def test_peer_removal_replacement_and_order(self):
        for me, peer in ((A, B), (B, A)):
            mine = fixture(me, **{X:'direct', Y:'direct', P:'context'})
            expected = admit(me, E, *mine)
            self.assertEqual(run_partition(me, {me:mine}), expected)
            for scope in ({}, {P:'direct'}, {X:'context', Y:'direct'}, {C:'direct', O:None}):
                other = fixture(peer, **scope)
                for parts in ({peer:other, me:mine}, {me:mine, peer:other}):
                    theirs = run_partition(peer, parts)
                    overlap(expected, theirs)
                    self.assertEqual(run_partition(me, parts), expected)
                # Even when trusted maps contain both owners, peer keys stay inert.
                combined = Trust(mine[2].bindings | other[2].bindings, mine[2].reviews | other[2].reviews)
                self.assertEqual(admit(me, E, *mine[:2], combined), expected)

    def test_shared_does_not_mean_relevant(self):
        a = admit(A, E, *fixture(A, **{X:'direct', Y:'direct', P:None}))
        b = admit(B, E, *fixture(B, **{X:'direct', Y:'context', P:'direct'}))
        self.assertEqual(overlap(a, b), sorted([X,Y,P]))
        va, vb = [json.loads(x)['variants'] for x in (a,b)]
        self.assertEqual([v[X]['relevance'] for v in (va,vb)], ['eligible']*2)
        self.assertEqual([v[Y]['relevance'] for v in (va,vb)], ['eligible','context only'])
        self.assertEqual([v[P]['relevance'] for v in (va,vb)], ['unknown','eligible'])
        with self.assertRaises(ValueError):
            overlap(a,a)

    def test_recurrence_and_exact_duplicates(self):
        b, r, t = fixture(A, **{X:'direct', Y:'direct', P:'direct'})
        raw = admit(A,E,b,r,t)
        self.assertEqual(raw, admit(A,E,b[::-1]+b,r+r,t))
        d = json.loads(raw)
        self.assertEqual(d['episodes'], ['HALT'])
        self.assertEqual({x['role']:x['variants'] for x in d['groups']},
                         {'amendment decision':sorted([X,Y]), 'passage decision':[P]})
        self.assertNotEqual(d['variants'][X]['action']['evidence'],d['variants'][Y]['action']['evidence'])
        one = read(A,fixture(A, **{X:'direct'}))
        both = read(A,fixture(A, **{X:'direct',Y:'direct'}))
        self.assertEqual(one['episodes'],both['episodes'])
        self.assertEqual(len(one['groups']),len(both['groups']))

    def test_roles_do_not_transfer(self):
        for key in (X,P,O,C):
            d = read(A,fixture(A, **{key:'direct'}))
            self.assertEqual([g['role'] for g in d['groups']], [catalog()[key].role])
            self.assertTrue(all(v['available']=='unknown' for k,v in d['variants'].items() if k!=key))
        both = read(B,fixture(B, **{O:'direct',C:'direct'}))
        self.assertEqual(both['episodes'], ['mock-episode'])
        self.assertEqual(len(both['groups']),2)

    def test_even_pinned_wrong_scope_fails(self):
        b,r,t = fixture(A,**{P:'direct'})
        for bad in (replace(r[0],question=catalog()[X].question), replace(r[0],limitation=''),
                    replace(r[0],binding_pin='stale'),replace(r[0],relevance='shared')):
            pins = Trust(t.bindings,{(A,E,P):bad.pin()})
            self.assertEqual(read(A,(b,[bad],pins))['variants'][P]['relevance'],'unknown')
        for bad in (replace(b[0],owner=B),replace(b[0],edition='other'),
                    replace(b[0],action_pin=catalog()[X].pin()),replace(b[0],receipt='')):
            pins = Trust({(A,E,P):bad.pin()},t.reviews)
            self.assertEqual(read(A,([bad],r,pins))['variants'][P]['available'],'unknown')

    def test_local_conflict_and_absent_trust(self):
        b,r,t = fixture(A,**{X:'direct',Y:'direct'})
        for bc,rc in ((b+[replace(b[0],receipt='other')],r),(b,r+[replace(r[0],relevance='context')])):
            v = read(A,(bc,rc,t))['variants']
            self.assertEqual(v[X]['relevance'],'unknown')
            self.assertEqual(v[Y]['relevance'],'eligible')
        for case in ((b,r,Trust({},{})),(b,r,Trust(t.bindings,{})),fixture(B,**{X:'direct'})):
            self.assertEqual(read(A,case)['groups'],[])
        with self.assertRaises(ValueError):
            admit(A,E,[{}],r,t)
