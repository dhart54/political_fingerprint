import json
import unittest
import inventory as inv


class Inventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outputs = inv.build()
        cls.summary = json.loads(cls.outputs['inventory.json'])
        cls.rows = {x['key']:x for x in map(json.loads,cls.outputs['records.ndjson'].splitlines())}
        cls.queue = list(map(json.loads,cls.outputs['queue.ndjson'].splitlines()))

    def test_replay(self):
        for name,data in self.outputs.items():
            self.assertEqual(data,(inv.HERE/name).read_bytes())
        self.assertEqual(self.summary['stages'],dict(IH=8,status_only=40,text_hold=4,floor_checked=39))
        self.assertEqual({k:r['roll'] for k,r in self.rows.items() if r['stage']=='text_hold'},inv.HOLDS)
        self.assertEqual(len({r['key'] for r in self.queue}),92)

    def test_shared_denominators(self):
        for pid,m in self.summary['masks'].items():
            for role in ('sponsor','cosponsors'):
                seen=[]
                for part in m.values():
                    keys=sum(part[role].values(),[])
                    self.assertEqual(len(keys),part['eligible'])
                    seen.extend(keys)
                self.assertCountEqual(seen,list(self.rows))
            self.assertEqual(sum(len(p['cosponsors']['unverified']) for p in m.values()),85)
            self.assertEqual(sum(len(p['sponsor']['unverified']) for p in m.values()),0)
            self.assertEqual(m['118_resolution']['eligible'],0)

    def test_exact_role_isolation(self):
        m=self.summary['masks']['M001184']
        f=self.summary['masks']['F000477']
        self.assertEqual(m['118_amendment']['sponsor']['own'],['118hamdt484'])
        self.assertEqual(m['119_resolution']['sponsor']['own'],['119hconres38'])
        self.assertEqual(m['119_resolution']['cosponsors']['own'],['119hconres68'])
        self.assertEqual(self.rows['119hconres68']['sponsor'],'M000312')
        for part in f.values():
            for role in ('sponsor','cosponsors'):
                self.assertFalse(part[role]['own'])
        self.assertEqual(set(m['119_resolution']['cosponsors']['unverified']),
                         {'119hconres84','119hconres108'})
        self.assertEqual(inv.classify('F000477',[]),'unverified')
        with self.assertRaises(ValueError):
            inv.classify('M000312',['M000312'])

    def test_boundaries_and_conflicts(self):
        inv.eligible('118hr1','2025-01-02')
        inv.eligible('119hr1','2025-01-03')
        for key,day in [('118hr1','2025-01-03'),('119hr1','2025-01-02'),('119hr1','2026-12-03')]:
            with self.assertRaises(ValueError):
                inv.eligible(key,day)
        for co in [['M001184'],['F000477','F000477'],[None]]:
            with self.assertRaises(ValueError):
                inv.record('118hr1','bill','2023-01-03','M001184',co,'IH')
        with self.assertRaises(ValueError):
            inv.pinned(inv.HERE/'prints.json','wrong')
        with self.assertRaises(ValueError):
            inv.introduced('119hconres68',json.loads((inv.HERE/'prints.json').read_bytes())['119hconres38'])

    def test_seven_controls(self):
        # Simulated authenticated inputs exercise the comparison only. No fixture enters build().
        cases=inv.controls()
        self.assertEqual(len(cases),7)
        for i,c in enumerate(cases):
            target='F000477' if c['kind']=='bill' else 'M001184'
            other=next(pid for pid in inv.PROFILES if pid!=target)
            role=dict(bill='sponsor',committee='committee_offerer',floor='direct_offer')[c['kind']]
            positive=dict(c,stage_verified=True,role=role,member_id=target)
            with self.subTest(stage=c['stage'],measure=c['measure']):
                self.assertEqual(inv.control_test(c,positive,target),'own')
                self.assertEqual(inv.control_test(c,positive,other),'other_listed')
                self.assertEqual(inv.control_test(c,dict(positive,member_id=other),target),'other_listed')
                self.assertEqual(inv.control_test(cases[i-1],positive,target),'unverified')
                for bad in [c,dict(positive,stage_verified=False),dict(positive,role='cosponsor'),
                            dict(positive,role='designee'),dict(positive,member_id=None),
                            dict(positive,member_id='Massie'),dict(positive,stage='other'),
                            dict(positive,roll='different'),dict(positive,page='different')]:
                    self.assertEqual(inv.control_test(c,bad,target),'unverified')
        held=[x for x in self.queue if 'profiles' in x]
        self.assertEqual(len(held),7)
        self.assertTrue(all(x['profiles']==dict.fromkeys(inv.PROFILES,'unverified') for x in held))
