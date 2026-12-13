import os
import unittest
import part_a as a


class PartA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row, cls.header, cls.p = a.load(a.Path(os.environ['INDEX_DIR']))

    def test_identity(self):
        pin = a.verify(self.row, self.header, self.p)
        self.assertEqual((pin['action'],pin['decision']['body']), ('house:119:2:29','House'))
        self.assertNotIn('key', pin)
        self.assertNotIn('No. 1',self.header['amendment_author'])
        self.assertTrue(pin['offer']['text'].endswith('Sec. 4003. GAO study of brokerage accounts.'))

    def test_wrong_edition_or_neighbor(self):
        for patch in [dict(page=a.Q.index(True)), dict(official_xml_measure='H R 2262'),
                      dict(roll_key='119-1:29'),dict(official_question='On Passage'),
                      dict(url='https://clerk.house.gov/evs/2025/roll029.xml')]:
            with self.assertRaises(ValueError):
                a.verify(self.row,{**self.header,**patch},self.p)
        for key, bad in [('print','nextPart'),('offer','eh'),('question','result'),('roll','digest')]:
            with self.assertRaises(ValueError):
                a.verify(self.row,self.header,{**self.p,key:self.p[bad]})
        with self.assertRaises(ValueError):
            a.verify(self.row,self.header,{**self.p,'offer':dict(self.p['offer'],text=self.p['offer']['text'][:-1])})
