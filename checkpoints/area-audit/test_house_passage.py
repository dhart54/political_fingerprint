import unittest
import house_passage as h


class House(unittest.TestCase):
    def test_independent(self):
        for roll in h.CASES:
            self.assertIn(' EH ', h.verify(roll, h.load()[roll]))

    def test_swap(self):
        for roll in h.CASES:
            for field in ['question', 'returnToHouse', 'outcome']:
                rows = h.load()
                rows[roll][field] = rows['83' if roll != '83' else '33'][field]
                with self.subTest(roll=roll, field=field), self.assertRaises(ValueError):
                    h.verify(roll, rows[roll])

    def test_wrong_stage(self):
        for roll, field, key, old, new in [
                ('83', 'eh', 'body', '$50,000', '$1'),
                ('83', 'rejected', 'result', 'rejected', 'agreed to'),
                ('33', 'eh', 'body', 'Unless specifically exempted', 'Even if exempted'),
                ('33', 'roll', 'text', '32', '33'),
                ('151', 'returnToHouse', 'text', '458', '242')]:
            row = h.load()[roll]
            target = row[field][key] if field == 'rejected' else row[field]
            k = 'text' if field == 'rejected' else key
            target[k] = target[k].replace(old, new)
            with self.subTest(roll=roll, field=field), self.assertRaises(ValueError):
                h.verify(roll, row)
