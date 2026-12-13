import os
import unittest
import roll487 as r


class Substitute(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row, cls.header, cls.p = r.load(r.Path(os.environ['INDEX_DIR']))

    def test_separation(self):
        pin = r.verify(self.row, self.header, self.p)
        self.assertEqual(pin['action'],'house:118:2:487')
        self.assertEqual(pin['decision']['result'],'rejected')
        self.assertNotIn('key', pin)
        self.assertNotIn('sponsor', pin)
        self.assertEqual(pin['offer']['text'],self.p['print']['text']+' '+self.p['continuation']['text'])

    def test_no_designee_or_adjacent(self):
        for field, old, new in [('designation','I have','as designee, I have'),
                                ('resume','part B','part A'),('resume','7198','5349'),
                                ('delay','postponed','completed'),('offer','4 years','2 years'),
                                ('decision','487','488'),('decision','487','489')]:
            p = self.p[field]
            self.assertIn(old,p['text'])
            with self.assertRaises(ValueError):
                r.verify(self.row,self.header,{**self.p, field:dict(p,text=p['text'].replace(old,new))})
        for key, other in [('part','adjacent'),('offer','base'),('result','delay')]:
            with self.assertRaises(ValueError):
                r.verify(self.row,self.header,{**self.p,key:self.p[other]})
        with self.assertRaises(ValueError):
            r.verify(self.row,dict(self.header,roll_key='118-1:487'),self.p)
