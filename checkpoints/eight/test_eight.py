import json
import os
from pathlib import Path
import unittest
import reconcile as r


class Snapshot(unittest.TestCase):
    def test_partition(self):
        outputs=r.replay(Path(os.environ['INDEX_DIR']))
        for k,v in outputs.items():
            self.assertEqual(v,(r.HERE/k).read_bytes())
        items=list(map(json.loads,outputs['actions.ndjson'].splitlines()))
        self.assertEqual(len(items),8)
        self.assertEqual([x['roll'] for x in items if x['prior_question_rechecked']],['2025247'])
        self.assertEqual([x['roll'] for x in items if x['report_to_offer']!='exact'],['2025250','2025252'])
        self.assertTrue(all(x['sponsor_id'] is None and x['reader']=='withhold' for x in items))
        self.assertEqual(sum(x['offer_date']!=x['recorded_date'] for x in items),3)
        self.assertEqual({x['section'] for x in items if x['section']},{'549K','324','1733G'})
        self.assertEqual([x['offer_page'] for x in items[:4]],['H3815','H3816','H3817','H3818'])

    def test_identity(self):
        root=Path(os.environ['INDEX_DIR'])
        rows,clerk,_=r.freeze(root)
        for wrong in [clerk['2025232'],dict(clerk['2025231'],official_question='On Passage'),
                      dict(clerk['2025231'],amendment_num_raw='27')]:
            with self.assertRaises(ValueError):
                r.clerk_join(rows['2025231'],wrong)
        with self.assertRaises(ValueError):
            r.replay(root,{})
        self.assertEqual(r.compare('same words $100','same words $101'),'different_text_hold')

    def test_distinct_offsets(self):
        pins=json.loads((r.HERE/'proof.json').read_bytes())
        self.assertEqual([(x['reduce_at'],x['dollars']) for x in pins.values() if 'dollars' in x],
                         [([33,24],35000000),([62,20],13319727),([63,9],2063381),([63,4],16003526)])
        self.assertTrue(all(x['increase_at']==[74,5] for x in pins.values() if 'dollars' in x))


@unittest.skipUnless(os.environ.get('PACKETS'),'requires local bounded passages')
class Passages(unittest.TestCase):
    def test_crossovers(self):
        root=Path(os.environ['INDEX_DIR'])
        packets=json.loads(Path(os.environ['PACKETS']).read_bytes())
        r.replay(root,packets)
        def change(key,field,old,new):
            before=packets[key][field]
            self.assertIn(old,before)
            return key,field,before.replace(old,new)
        for k,f,wrong in [
            ('2025231','question',packets['2025232']['question']),
            ('2025232','report',packets['2025233']['report']),
            change('2025233','offer','line 9','line 4'),
            change('2025234','offer','16,003,526','2,063,381'),
            change('2025250','question','part A','part B'),
            change('2025251','offer','I have','as designee, I have'),
            change('2025252','question_url','2025-09-10','2025-09-09'),
            ('2025247','engrossed',packets['2025251']['engrossed']),
            ('2025251','end',packets['2025231']['end'])]:
            with self.subTest(roll=k,field=f),self.assertRaises(ValueError):
                r.replay(root,{**packets,k:{**packets[k],f:wrong}})
