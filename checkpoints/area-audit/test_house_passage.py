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


class JusticeLimits(unittest.TestCase):
    def test_same_language_is_not_same_stage(self):
        import material
        import locators
        pin = next(p for p in locators.entries() if p['roll'] == 33)
        sources = material.packet()
        doc = sources['late']
        self.assertEqual(' '.join(doc['section']), ' '.join(sources['early']['section']))
        result = locators.justice_limits(pin, doc)
        first, exceptions, listing, timing = result['paragraphs']
        self.assertEqual(first, pin['paragraphs'][0])
        self.assertIn('under section 201', exceptions)
        self.assertIn('other than this schedule', exceptions)
        self.assertIn('does not negate', listing)
        self.assertTrue(' '.join(doc['section']).endswith(exceptions + ' ' + listing))
        self.assertIn('enactment of this Act', timing)
        for bad in [sources['early'], dict(doc, timing=sources['early']['timing']),
                    dict(doc, section=[first, exceptions, listing]), dict(doc, stamp='Passed')]:
            with self.assertRaises(ValueError):
                locators.justice_limits(pin, bad)
        for bad in [dict(pin, action='house:119:1:32'), dict(pin, version='ENR'),
                    dict(pin, source=sources['early']['url'])]:
            with self.assertRaises(ValueError):
                locators.justice_limits(bad, doc)
