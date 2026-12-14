from copy import deepcopy
import json
import unittest
from unittest.mock import patch
from selector_shadow import OWNERS, baseline, replay, selector, shadow, synthetic

A, B = OWNERS
X, Y, P = '2023236', '202532', '202533'
S, V, O, C = 'mock-sponsor', 'mock-voice', 'mock-offer', 'mock-cosign'


def view(data):
    return json.loads(shadow(A, {A:data}))


class Shadow(unittest.TestCase):
    def test_real_gate_and_inactive_fallback(self):
        parts = {A:synthetic(A,{X:'direct',Y:'direct'}), B:synthetic(B,{Y:'direct'})}
        original = deepcopy(parts)
        fallback = baseline(A, {A:parts[A]})
        self.assertTrue(all(x['tier']=='receipts_only' for x in fallback['presentations']))
        with patch.object(selector, '_receipt_projections_agree',
                          wraps=selector._receipt_projections_agree) as gate:
            shadow(A,parts)
            self.assertEqual(gate.call_count,2)
        self.assertEqual(original,parts)
        self.assertEqual(fallback,baseline(A,parts))

    def test_independent_shared_case(self):
        parts = {owner:synthetic(owner,{Y:'direct', P:level}) for owner,level in
                 [(A,'context'),(B,'direct')]}
        for owner,peer in ((A,B),(B,A)):
            own = parts[owner]
            raw = shadow(owner,parts)
            self.assertEqual(raw,shadow(owner,{owner:own}))
            self.assertEqual(raw,shadow(owner,{peer:synthetic(peer,{S:'direct'}),owner:own}))
            self.assertEqual(json.loads(raw)['trace'][Y]['after'],'direct review verified')
        self.assertEqual(json.loads(shadow(A,parts))['trace'][P]['after'],'context only')
        self.assertEqual(json.loads(shadow(B,parts))['trace'][P]['after'],'direct review verified')

    def test_repeat_and_roles(self):
        self.assertTrue(replay()['peer_invariant'])
        out = view(synthetic(A,dict.fromkeys((X,Y,P,S,V,O,C),'direct')))
        self.assertEqual(out['trace'][V]['after'],'procedure only')
        self.assertEqual(out['trace'][X]['after'],'one recurring group')
        self.assertEqual({g['role']:g['variants'] for g in out['packet']['groups']},
            {'sponsorship':[S],'cosponsorship':[C],'presentation':[O],
             'amendment decision':sorted([X,Y]),'passage decision':[P]})

    def test_consistent_is_insufficient(self):
        data = synthetic(A,{Y:'direct', P:'direct', S:None})
        data['stages'][Y] = '119hr27 EH'
        receipts = data['batches'][119][2]['exact_action_receipts']
        receipts[1]['vote_sources'] = receipts[0]['vote_sources']
        trace = view(data)['trace']
        self.assertEqual(trace[Y], dict(before='receipt consistent',after='stage mismatch'))
        self.assertEqual(trace[P], dict(before='receipt consistent',after='source mismatch'))
        self.assertEqual(trace[S]['after'],'direct review unverified')
        self.assertEqual(view(data)['packet']['groups'],[])

    def test_duplicate_or_foreign_receipt(self):
        data = synthetic(A,{Y:'direct'})
        receipts = data['batches'][119][2]['exact_action_receipts']
        receipts.append(receipts[0])
        with self.assertRaises(ValueError):
            view(data)
        receipts.pop()
        receipts[0]['member_id'] = B
        with self.assertRaises(ValueError):
            view(data)

    def test_missing_ballot_cannot_use_voice(self):
        data = synthetic(A,{Y:'direct',V:'direct'})
        data['batches'].clear()
        result = view(data)
        self.assertEqual(result['trace'][Y]['after'],'missing projection')
        self.assertEqual(result['packet']['groups'],[])

    def test_shared_anchor_changes_only_for_stronger_question_fit(self):
        # Fixture only. The curated anchor is the earlier certification proposal.
        # For the general question either offer fits. For joint publication only
        # the replacement fits. Passage is eligible for its own question only.
        from certification import compare, packet
        docs = packet()
        self.assertFalse(compare(docs)['independent_proposals'])

        def evaluate(owner, parts, *, joint):
            data = json.loads(shadow(owner, parts))['packet']
            self.assertEqual(data['owner'], owner)
            self.assertEqual(data['episodes'], ['HALT'])
            fits = set()
            for group in data['groups']:
                if group['role'] != 'amendment decision' or group['family'] != 'certification':
                    continue
                for key in group['variants']:
                    action = data['variants'][key]['action']
                    offer = docs[{X:'early', Y:'late'}[key]]['offer']['text']
                    if action['question'] == 'overdose forecast prerequisite' and (
                            not joint or 'certify jointly in the Federal Register' in offer):
                        fits.add(key)
            # Preserve the curated anchor on equal fit. No fallback to a weaker
            # variant when the narrow question cannot be answered.
            if X in fits:
                return X
            return next(iter(fits)) if len(fits) == 1 else None

        for owner, peer in ((A, B), (B, A)):
            with self.subTest(owner=owner):
                strong = synthetic(owner, {P:'direct', Y:'direct', X:'direct'})
                thin = synthetic(peer, {X:'direct', Y:None, P:'direct'})
                parts = {peer:thin, owner:strong}
                original = deepcopy(parts)
                inactive = baseline(owner, parts)
                self.assertTrue(inactive['presentations'])
                self.assertTrue(all(p['tier'] == 'receipts_only' for p in inactive['presentations']))
                self.assertEqual(evaluate(owner, parts, joint=True), Y)
                self.assertIsNone(evaluate(peer, parts, joint=True))
                for token in (owner, peer):
                    self.assertEqual(evaluate(token, parts, joint=False), X)
                self.assertEqual(parts, original)
                self.assertEqual(baseline(owner, parts), inactive)

                # Same broad question and same available receipts. Only the
                # independently pinned relevance of the anchor changes.
                local = synthetic(owner, {X:'context', Y:'direct', P:'direct'})
                divergent = {owner:local, peer:thin}
                self.assertEqual(evaluate(owner, divergent, joint=False), Y)
                self.assertEqual(evaluate(peer, divergent, joint=False), X)
                self.assertEqual(evaluate(owner, {owner:local}, joint=False), Y)
                self.assertEqual(baseline(owner, divergent), inactive)
                self.assertNotIn('presentations', json.loads(shadow(owner, divergent)))

                both = {owner:strong, peer:synthetic(peer, {X:'direct', Y:'direct'})}
                for token in both:
                    self.assertEqual(evaluate(token, both, joint=True), Y)
                copies = deepcopy(strong)
                for field in ('bindings', 'reviews'):
                    copies[field] *= 8
                self.assertEqual(shadow(owner, {owner:copies}), shadow(owner, parts))
                self.assertEqual(evaluate(owner, {owner:copies}, joint=True), Y)
                copies['stages'][Y] = strong['stages'][P]
                self.assertIsNone(evaluate(owner, {owner:copies}, joint=True))
                self.assertEqual(evaluate(owner, {owner:copies}, joint=False), X)
