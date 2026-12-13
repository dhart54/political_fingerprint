import copy
import json
import os
from pathlib import Path
import unittest

from transfer import HERE, PILOT, base, cohort, compare, enc, extract, pinned, run, shared_amendments


class Snapshot(unittest.TestCase):
    def setUp(self):
        self.raw = Path(os.environ['QUEUE']).read_bytes()
        self.rows = cohort(self.raw)
        self.e = pinned()

    def test_freeze(self):
        self.assertEqual(list(self.rows), ['2023'+str(n) for n in range(462,499)])
        with self.assertRaises(ValueError):
            cohort(self.raw+b' ')

    def test_pilot(self):
        q, accepted = run(self.raw,pilot_only=True)
        self.assertEqual({x['roll'] for x in accepted}, PILOT-{'2023462'})
        self.assertEqual(sum(x['status']=='discovery' and x['roll'] in self.rows for x in q),32)

    def test_replay(self):
        q, accepted = run(self.raw)
        part = [x for x in q if x['roll'] in self.rows]
        for file,data in [('part-d',part),('queue',q),('accepted',accepted)]:
            self.assertEqual((HERE/(file+'.ndjson')).read_bytes(),b''.join(map(enc,data)))
            self.assertTrue(all(x['review_credit']==x['proposal_credit']==0 for x in data))
        self.assertEqual(len(accepted),34)
        self.assertEqual({x['roll'] for x in q if x['status']=='unresolved'},
                         {'2023462','2023485','2023492','2026149'})
        self.assertEqual({x['roll'] for x in q if x['status']=='exact'} - self.rows.keys(),
                         {'2026145','2026147','2026148','2026151','2026152'})

    def test_distinct_question_control(self):
        file=HERE.parent/'record-questions/questions.ndjson'
        a,b = list(map(json.loads,file.read_bytes().splitlines()))[:2]
        self.assertEqual(a['operative_sha256'],b['operative_sha256'])
        self.assertNotEqual(a['forum'],b['forum'])
        self.assertEqual(a['superseded_by'], b['frozen']['roll'])
        self.assertEqual(shared_amendments([a['frozen'],b['frozen']]),{'118hamdt235'})
        self.assertNotIn(a['frozen']['roll'],base.scope(self.raw))
        self.assertNotIn(b['frozen']['roll'],base.scope(self.raw))
        shared = shared_amendments(map(json.loads,self.raw.splitlines()))
        self.assertFalse(shared.intersection(r['amendment'] for r in self.rows.values()))

    def test_speaker_page_collision(self):
        a,b=self.e['2023462'],self.e['2023463']
        for field in ['presenter','page','designee_for']:
            self.assertEqual(a['offer'][field],b['offer'][field])
        self.assertNotEqual(a['offer']['citation'],a['question']['citation'])
        self.assertNotEqual(a['report']['text_sha256'],a['offer']['text_sha256'])
        for key in ['report','question','offer','clerk']:
            with self.assertRaises(ValueError):
                compare(self.rows['2023463'],dict(b,**{key:a[key]}))

    def test_presence_and_ranges(self):
        for roll in ['2023463','2023475']:
            e=self.e[roll]
            self.assertEqual(e['clerk']['totals'][2],1)
            e['clerk']['totals'][2]=0
            with self.assertRaises(ValueError):
                compare(self.rows[roll],e)
        self.assertEqual(self.e['2023484']['offer']['text_pages'],['H4785','H4786'])
        self.assertEqual(self.e['2023493']['offer']['text_pages'],['H4830','H4831'])
        self.assertEqual(self.e['2023470']['offer']['text_pages'],['H4766'])

    def test_no_match(self):
        q,accepted=run(self.raw,{})
        self.assertFalse(accepted)
        self.assertEqual(sum(x['status']=='no_match' for x in q),37)


@unittest.skipUnless(os.getenv('SPANS'),'requires public source windows')
class Fresh(unittest.TestCase):
    def setUp(self):
        self.raw=Path(os.environ['QUEUE']).read_bytes()
        self.parts=json.loads(Path(os.environ['SPANS']).read_bytes(),object_pairs_hook=base.unique)

    def test_full(self):
        self.assertEqual(run(self.raw,self.parts),run(self.raw))
        self.assertEqual({k:extract(v) for k,v in self.parts.items()},pinned())

    def test_modification_and_missing(self):
        p=self.parts['2023463']
        for extra in ['as modified','modification to Amendment No. 10','en bloc']:
            with self.assertRaisesRegex(ValueError,'stage variant'):
                extract(dict(p,floor=p['floor']+' '+extra))
        del self.parts['2023463']['clerk']
        self.parts['2023484']['floor']+=' as modified'
        q,a=run(self.raw,self.parts)
        status={x['roll']:x['status'] for x in q}
        self.assertEqual((status['2023463'],status['2023484'],len(a)),('no_match','unresolved',32))

    def test_changed_amount_both_stages(self):
        parts=copy.deepcopy(self.parts)
        for field in ['report','floor']:
            p=parts['2023463']
            p[field]=p[field].replace('$2,908,000','$2,908,001')
        q,a=run(self.raw,parts)
        self.assertEqual(len(a),33)
        self.assertEqual(next(x['reason'] for x in q if x['roll']=='2023463'),'fresh passage drift')
