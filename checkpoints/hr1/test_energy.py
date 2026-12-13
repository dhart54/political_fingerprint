import json
import os
from pathlib import Path
import unittest
import energy as e


class Snapshot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path(os.environ['INDEX_DIR'])
        cls.rows,cls.clerk=e.scope(cls.root)
        cls.files=e.run(cls.root)

    def test_outputs(self):
        for name,body in self.files.items():
            self.assertEqual(body,(e.ROOT/name).read_bytes())
        items=list(map(json.loads,self.files['questions.ndjson'].splitlines()))
        self.assertEqual(len(items),14)
        self.assertEqual(sum(r['text']=='exact' for r in items),10)
        self.assertEqual(sum(r['voice']=='noes' for r in items),2)
        self.assertEqual(sum(r['offer_day']!=r['recorded_day'] for r in items),3)
        self.assertTrue(all(r['reader']=='withhold' and len(r['holds'])==2
                            and r['formal_role']=='unverified' for r in items))
        self.assertEqual([r['roll'] for r in items if r['presentation']=='explicit_designee'],['2023174'])
        self.assertEqual(sum(r['clerk_order']!=r['printed'] for r in items),7)
        self.assertEqual(len(json.loads(self.files['tasks.json'])['status']['rolls']),14)

    def test_not_order_or_speaker(self):
        r=self.rows['2023174']
        c=self.clerk['2023174']
        self.assertEqual(e.bind(r,c),'Westerman of Arkansas')
        for altered in (dict(c,amendment_num_raw='20'),dict(c,official_question='On Passage'),
                        dict(c,official_xml_measure='H R 2'),dict(c,roll_key='118-1:175')):
            with self.assertRaises(ValueError):
                e.bind(r,altered)
        with self.assertRaises(ValueError):
            e.bind(self.rows['2023172'],self.clerk['2023173'])
        with self.assertRaises(ValueError):
            e.run(self.root,{})


@unittest.skipUnless(os.environ.get('PACKETS'),'local passage inputs required')
class Originals(unittest.TestCase):
    def test_substitutions(self):
        root=Path(os.environ['INDEX_DIR'])
        data=json.loads(Path(os.environ['PACKETS']).read_bytes())
        e.run(root,data)
        for k,part,wrong in [
            ('2023172','offer',data['2023173']['offer']),
            ('2023173','question',data['2023172']['question']),
            ('2023174','offer',data['2023174']['offer'].replace('as the designee','in support')),
            ('2023174','question_url',e.DAY1),
            ('2023175','report',data['2023176']['report']),
            ('2023169','offer',data['2023169']['offer'].replace('15- year','15-year')),
            ('2023179','question',data['2023179']['question'].replace('179]','180]'))]:
            with self.subTest(k=k,field=part), self.assertRaises(ValueError):
                e.run(root,{**data,k:{**data[k],part:wrong}})
