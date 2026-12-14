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

    def test_conditions_and_custody(self):
        from passage import custody_scope
        es = load()[0]['senate']
        custody_scope(es)
        for field, old, new in [
            ('trigger', '; and', '; or'),
            ('trigger', 'is arrested for, ', ''),
            ('detainer', 'shall issue', 'may issue'),
            ('detainer', 'not otherwise detained', 'otherwise detained'),
            ('detainer', 'paragraph (1)(E)', 'paragraph (1)'),
        ]:
            with self.subTest(field=field, old=old), self.assertRaises(ValueError):
                custody_scope({**es, field: es[field].replace(old, new)})
