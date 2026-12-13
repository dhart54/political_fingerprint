import copy
import json
import os
from pathlib import Path
import unittest

from ledger import HERE, archive, audit, bind, build, controls, masks


class Snapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(os.environ['QUEUE']).parent
        raw = (cls.folder/'next.ndjson').read_bytes()
        cls.scope = audit.freeze(raw)
        cls.bills = archive(cls.scope)
        cls.floor = {x['roll']:x for x in audit.audit(raw)}
        cls.files = build(cls.folder)
        cls.rows = list(map(json.loads,cls.files['joined.ndjson'].splitlines()))
        cls.by_key = {x['roll']:x for x in cls.rows}

    def test_replay(self):
        for k,v in self.files.items():
            self.assertEqual(v,(HERE/k).read_bytes())
        self.assertEqual(len(self.by_key),39)
        self.assertFalse(audit.HOLDS.intersection(self.by_key))
        self.assertEqual(len({r['sponsor_id'] for r in self.rows}),21)
        self.assertTrue(all(r['sponsor_id'] and r['member_vote']=='not examined' for r in self.rows))

    def test_no_cross_credit(self):
        a,b = masks(self.rows,'M001184'),masks(self.rows,'F000477')
        for k in ('formal','direct','direct_support'):
            self.assertEqual(a[k]['own'],['2023497'])
            self.assertIn('2023497',b[k]['peer'])
        self.assertEqual(a['delegated']['own'],[])
        self.assertTrue(all(not m['own'] for m in b.values()))
        self.assertEqual(len(a['other_support_labels']['unresolved']),7)
        self.assertEqual(len(a['cosponsor_field']['unresolved']),39)
        for m in (a,b):
            for v in m.values():
                self.assertEqual(len(set(v['own']+v['peer']+v['unresolved'])),v['n'])

    def test_delegation(self):
        x,y = (self.by_key[k] for k in ('2023463','2023464'))
        self.assertEqual(x['sponsor_id'],y['sponsor_id'])
        self.assertEqual((x['sponsor_id'],x['designee_for']),('C001132','Biggs'))
        self.assertIn('self_reference',x['presenter_signals'])
        self.assertEqual((x['presentation'],y['presentation']),('delegated','direct'))
        self.assertEqual([r['roll'] for r in self.rows if r['presentation']=='delegated'],
                         ['2023463','2023465','2026147'])

    def test_conflicts(self):
        key='2023497'
        r=self.scope[key]
        for field,value in [('sponsors/item/bioguideId','F000477'),('amendedBill/number','7567'),
                            ('sponsors/item/state','NC'),('.//recordedVote/rollNumber','498'),
                            ('.//recordedVote/date','2023-09-29T06:28:09Z'),('description','No. 78')]:
            bill=copy.deepcopy(self.bills[r['measure']])
            a=bill.find("amendments/amendment[number='484']")
            a.find(field).text=value
            with self.subTest(field=field), self.assertRaises(ValueError):
                bind(bill,r,self.floor[key])
        for kind in ('missing','cosponsors'):
            bill=copy.deepcopy(self.bills[r['measure']])
            a=bill.find("amendments/amendment[number='484']")
            if kind=='missing':
                a.remove(a.find('sponsors'))
            else:
                a.find('sponsors').tag='cosponsors'
                a.append(copy.deepcopy(self.bills[r['measure']].find("amendments/amendment[number='484']/sponsors")))
            with self.assertRaises(ValueError):
                bind(bill,r,self.floor[key])

    def test_uncertain_and_repeated(self):
        x=dict(self.by_key['2023497'],sponsor_id=None)
        for pid in ('F000477','M001184'):
            self.assertEqual(masks([x],pid)['formal']['unresolved'],['2023497'])
            with self.assertRaises(ValueError):
                masks([x,dict(x,roll='other')],pid)

    def test_controls(self):
        cal=(self.folder/'calibration.ndjson').read_bytes()
        cases=controls(cal)
        self.assertEqual([x['page'] for x in cases if x['kind']=='floor'],['H5518','H5519','H4518','H4520'])
        self.assertEqual(sum(bool(x['observation']) for x in cases),5)
        self.assertTrue(all(x['member_id'] is None for x in cases))
        with self.assertRaises(ValueError):
            controls(cal,{'committee':'#8'})
        cases[0]['member_id']='F000477'
        with self.assertRaises(ValueError):
            masks(self.rows,'F000477',cases)
