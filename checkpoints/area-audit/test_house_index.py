"""Synthetic route observations only. No live padded route is certified."""
from copy import deepcopy
from dataclasses import asdict
import json
import unittest

from house_index import QUESTIONS, reconcile
from member_first import HERE, OWNERS, catalog, digest
from selection_diff import Inventory, Selection, compare
from selector_shadow import EDITION, shadow, synthetic

A = OWNERS[0]
X, Y, Z = '2023236', '202532', '202533'
ROOT = 'https://clerk.house.gov/Votes/'
PINS = {
    ('house-index-v1', EDITION, 'house:119:1:32', ROOT+'2025032'):
        '4470c45ec449e80b322d8f45fdbd33d0621c1ea04dbd8176033f29829374a0cc',
    ('house-index-v1', EDITION, 'house:119:1:33', ROOT+'2025033'):
        '15dbab8d83caed2164605cea9dc6135a15f1ae105c895a7aec8c97bc01f0c7e1',
}


def padded(k=Y):
    data = synthetic(A, {k:'direct'})
    receipt = data['batches'][119][2]['exact_action_receipts'][0]
    url = ROOT + {Y:'2025032', Z:'2025033'}[k]
    receipt['vote_sources'] = [url]
    receipt['index_observation'] = dict(requested=url, final=url, status=200, redirects=[],
                                        identity=asdict(QUESTIONS[k]), action_pin=catalog()[k].pin())
    return data, receipt


def packet(data, pins=PINS):
    return shadow(A, {A:data}, index_pins=pins)


class Index(unittest.TestCase):
    def test_clerk_record_join(self):
        actions = catalog()  # checks excerpt file digests
        amendments = json.loads((HERE/'certification.json').read_bytes())
        passage = json.loads((HERE/'house-passage.json').read_bytes())['33']
        for k, doc in ((X, amendments['early']), (Y, amendments['late']), (Z, passage)):
            q = QUESTIONS[k]
            clerk = doc['clerk' if k == Z else 'header']
            header = clerk['header']
            self.assertEqual(clerk['url'], q.index())
            self.assertEqual(header[0], f'# Roll Call {q.roll} | Bill Number: H. R. {q.measure[5:]}')
            self.assertTrue(q.measure.startswith(f'{q.congress}hr'))
            self.assertIn(f'{q.year},', header[1])
            self.assertIn(f'{q.congress}th Congress, {q.session}st Session', header[1])
            self.assertEqual(header[2], 'Vote Question: '+q.question)
            self.assertTrue(doc['question']['text'].endswith(f'[Roll No. {q.roll}]'))
            self.assertEqual(actions[k].stage, q.stage)
            if k == Z:
                self.assertIn('question is on passage of the bill',doc['question']['text'])
            else:
                self.assertIn('Amendment No. '+q.stage[-1]+' Offered',doc['offer']['text'])
                self.assertEqual('printed in part B' in doc['offer']['text'], k == Y)

    def test_exact_controls_and_no_mutation(self):
        for k, name in ((X,'house:118:1:236'),(Y,'house:119:1:32'),(Z,'house:119:1:33')):
            action = catalog()[k]
            self.assertEqual(reconcile(action,dict(vote_sources=[action.source]),EDITION,{}),name)
        for k in (Y,Z):
            data, receipt = padded(k)
            before = deepcopy(data)
            canonical = synthetic(A,{k:'direct'})
            self.assertEqual(packet(data),packet(canonical,{}))
            self.assertEqual(data,before)
            self.assertNotEqual(Inventory(A,EDITION,data).pin(),Inventory(A,EDITION,canonical).pin())

    def test_inventory_seal_cannot_authorize_alias(self):
        data, receipt = padded()
        inv = Inventory(A,EDITION,data)
        sel = Selection(A,EDITION,inv.pin(),digest(json.loads(packet(data))),(Y,))
        seals = {(A,EDITION,'inventory'):inv.pin(), (A,EDITION,'selection'):sel.pin()}
        self.assertEqual(compare(A,inv,sel,seals | PINS)['selected']['direct review verified'],[Y])
        for pins in ({}, {next(iter(PINS)):'0'*64}):
            with self.assertRaises(ValueError):
                compare(A,inv,sel,seals | pins)
        self.assertIsNone(reconcile(catalog()[Y],receipt,'other edition',PINS))
        del receipt['index_observation']
        self.assertEqual(json.loads(packet(data))['trace'][Y]['after'],'source mismatch')

    def test_even_repinned_wrong_identity_or_route_fails(self):
        for patch in (dict(congress=118),dict(session=2),dict(roll=33),dict(measure='119hr28'),
                      dict(stage='119hr27 introduced'),dict(question='On Passage'),
                      dict(stage='119hr27 offered B1')):
            data, receipt = padded()
            obs = receipt['index_observation']
            obs['identity'].update(patch)
            self.rejected(receipt)
        for patch in (dict(final=ROOT+'202532'),dict(redirects=[ROOT+'202533']),
                      dict(status=302),dict(requested=ROOT+'2025033'),
                      dict(action_pin=catalog()[Z].pin())):
            _, receipt = padded()
            receipt['index_observation'].update(patch)
            self.rejected(receipt)

    def rejected(self, receipt):
        anchor = ('house-index-v1',EDITION,'house:119:1:32',receipt['vote_sources'][0])
        pins = {anchor:digest(receipt['index_observation'])}
        self.assertIsNone(reconcile(catalog()[Y],receipt,EDITION,pins))

    def test_strict_literal_candidate_only(self):
        for url in (ROOT+'2024032', ROOT+'2026032', ROOT+'20250032', ROOT+'2025033',
                    ROOT+'2025032?x', ROOT+'2025032#32', ROOT+'%32'+'025032',
                    'https://clerk.house.gov.example/Votes/2025032',
                    'https://clerk.house.gov/evs/2025/roll032.xml'):
            _, receipt = padded()
            receipt['vote_sources'] = [url]
            receipt['index_observation'].update(requested=url,final=url)
            self.rejected(receipt)

    def test_no_bypass_or_double_count(self):
        data, receipt = padded()
        data['stages'][Y] = '119hr27 EH'
        self.assertEqual(json.loads(packet(data))['trace'][Y]['after'],'stage mismatch')
        data, receipt = padded()
        duplicate = deepcopy(receipt)
        duplicate.pop('index_observation')
        duplicate['vote_sources'] = [ROOT+'202532']
        data['batches'][119][2]['exact_action_receipts'].append(duplicate)
        with self.assertRaises(ValueError):
            packet(data)
