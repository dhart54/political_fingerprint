import copy
import json
import os
from pathlib import Path
import tempfile
import unittest

from audit import (ROOT, HOLDS, audit, classify, enc, freeze, once, pins, speech,
                   status_metadata, summarize, transfer)


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.raw=Path(os.environ['QUEUE']).read_bytes()
        self.items=audit(self.raw)
        self.rows={r['roll']:r for r in self.items}

    def test_full_partition(self):
        self.assertEqual(b''.join(map(enc,self.items)), (ROOT/'roles.ndjson').read_bytes())
        self.assertEqual(enc(summarize(self.items)),(ROOT/'summary.json').read_bytes())
        self.assertEqual(len(self.rows),39)
        self.assertFalse(HOLDS.intersection(self.rows))
        self.assertTrue(all(r['review_credit']==r['proposal_credit']==0 and
                            r['status_identity'] is None for r in self.items))
        self.assertEqual(summarize(self.items)['roles'],{
            'direct_self_reference':19, 'direct_explicit_support':7,
            'direct_presentation_only':10, 'explicit_designee':3})

    def test_adjacent(self):
        a,b=self.rows['2023463'],self.rows['2023464']
        self.assertEqual(a['presenter'],b['presenter'])
        self.assertIn('self_reference',a['presenter_signals'])
        self.assertEqual((a['role'],a['designee_for']),('explicit_designee','Biggs'))
        self.assertEqual((b['role'],b['designee_for']),('direct_self_reference',None))
        self.assertEqual(self.rows['2023465']['designee_for'],'Biggs')
        self.assertIsNone(self.rows['2023467']['designee_for'])
        self.assertEqual(self.rows['2026147']['designee_for'],'Hageman')

    def test_support_not_offer(self):
        row=self.rows['2023497']
        self.assertEqual(row['separate_support_labels'],['LEE of California','TITUS'])
        self.assertEqual(row['presenter'],'Massie of Kentucky')
        self.assertFalse(self.rows['2023473']['designee_for'])
        self.assertFalse(speech('Mr. DOE. I demand a recorded vote. Ms. ROE. I support this bill.',
                                'Doe','Ohio','H1'))

    def test_no_duplicate_role(self):
        a,b=list(map(json.loads,(ROOT.parent/'record-questions/questions.ndjson').read_bytes().splitlines()))[:2]
        self.assertNotEqual(a['forum'],b['forum'])
        with self.assertRaisesRegex(ValueError,'shared amendment'):
            once([a['frozen'],b['frozen']])

    def test_wrong_identity(self):
        key='2023463'
        for field,value in [('named','Crane'),('for_person',None),('number','13'),
                            ('presenter','Biggs'),('state','Texas'),('declaration','direct')]:
            with self.assertRaises(ValueError):
                classify(freeze(self.raw)[key],transfer.pinned()[key],dict(pins()[key],**{field:value}))

    def test_unverified_status(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(status_metadata(freeze(self.raw),Path(d)),{})
            (Path(d)/'BILLSTATUS-118hr4665.xml').write_text('<xml/>')
            with self.assertRaisesRegex(ValueError,'digest'):
                audit(self.raw,directory=Path(d))

    def test_absent(self):
        missing=audit(self.raw,{})
        self.assertTrue(all(x['role']=='unresolved' for x in missing))
        with self.assertRaises(ValueError):
            audit(self.raw,{'2023462':{}})


@unittest.skipUnless(os.getenv('SPANS'),'requires original bounded public passages')
class Passages(unittest.TestCase):
    def setUp(self):
        self.raw=Path(os.environ['QUEUE']).read_bytes()
        self.p=json.loads(Path(os.environ['SPANS']).read_bytes())

    def test_reextract(self):
        self.assertEqual(audit(self.raw,self.p),audit(self.raw))

    def test_unrelated_delegation(self):
        self.assertIn('designee of the gentlewoman from Texas',self.p['2023473']['floor'])
        self.assertIn('on behalf of',self.p['2023484']['floor'])
        rows={x['roll']:x for x in audit(self.raw,self.p)}
        for key in ['2023473','2023484']:
            self.assertIsNone(rows[key]['designee_for'])

    def test_scope_and_stale(self):
        p=copy.deepcopy(self.p)
        del p['2023463']['report']
        p['2023464']['floor']=self.p['2023463']['floor']
        p['2023465']['floor']=p['2023465']['floor'].replace('Biggs','Crane')
        p['2026147']['floor']=p['2026147']['floor'].replace('No. 22','No. 20')
        self.assertEqual([x['roll'] for x in audit(self.raw,p) if x['role']=='unresolved'],
                         ['2023463','2023464','2023465','2026147'])
