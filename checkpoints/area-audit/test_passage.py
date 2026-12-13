import unittest
from passage import load, passage


class Passage(unittest.TestCase):
    def test_chain(self):
        passage(*load())

    def test_no_borrowing(self):
        for step, field, value in [('question', 'text', '[Roll No. 22]'),
                                   ('message', 'text', 'passed with an amendment'),
                                   ('call', 'trigger', load()[0]['control']['trigger']),
                                   ('enrolled', 'url', load()[0]['senate']['url']),
                                   ('law', 'detainer', 'may issue a detainer'),
                                   ('result', 'url', load()[1]['question']['url'])]:
            base, proof = load()
            proof[step][field] = value
            with self.subTest(step=step), self.assertRaises(ValueError):
                passage(base, proof)
