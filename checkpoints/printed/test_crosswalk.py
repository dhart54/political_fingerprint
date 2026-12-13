import os
import unittest
import crosswalk as c


class Printed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        old, cls.before, cls.rows, cls.proof = c.load(c.Path(os.environ['INDEX_DIR']))
        cls.groups = old['packages']

    def test_individual(self):
        self.assertEqual(self.before, 44)
        for row in self.rows:
            pin, holds = c.resolve(row, self.proof[row['roll']], self.groups)
            self.assertEqual(pin['scope'], 'individual-amendment')
            self.assertEqual(pin['decision']['result'], 'agreed to')
            self.assertNotIn('aggregate', pin)
            self.assertEqual('offer' in pin, row['roll'] != '2024268')
            self.assertEqual(bool(holds), row['roll'] != '2023219')

    def test_same_report_other_part(self):
        row = self.rows[0]
        p = self.proof[row['roll']]
        alt = p['otherPart']
        for field in ['designation','part','heading','printed']:
            with self.assertRaises(ValueError):
                c.resolve(row, {**p, field: alt[field]}, self.groups)

    def test_same_bill_package_and_substitute(self):
        row = self.rows[1]
        p = self.proof[row['roll']]
        group = next(g for g in self.groups if g['measure'] == row['measure'])
        self.assertNotIn(10, group['componentNumbers'])
        with self.assertRaises(ValueError):
            c.resolve(row, p, [{**group, 'componentNumbers': [10]}])
        for patch in [dict(offer=p['reference']['text']), dict(offer=p['digest']['text']),
                      dict(reference={**p['reference'], 'text': p['reference']['next']}),
                      dict(aggregate=['Aye: 243','No: 139','present: 0','not voting: 6']),
                      dict(authority=p['authority'].replace('118-11','118-36'))]:
            with self.assertRaises(ValueError):
                c.resolve(row, {**p, **patch}, self.groups)

    def test_no_order_shortcut_or_voice_credit(self):
        for row in self.rows:
            p = self.proof[row['roll']]
            for patch in [dict(result=p['delay']), dict(question=p['designation']),
                          dict(question=p['question'] + ' en bloc'), dict(offer=p['offer'] + '.'),
                          dict(tally=self.proof['2023341' if row['roll'] != '2023341' else '2023219']['tally'])]:
                with self.assertRaises(ValueError):
                    c.resolve(row, {**p, **patch}, self.groups)
            if row['roll'] != '2023219':
                with self.assertRaises(ValueError):
                    c.resolve(row, {**p, 'designation': p['designation'].replace(
                        'NO. ' + c.CASES[row['roll']][3], 'NO. ' + row['clerk_order'])}, self.groups)
        with self.assertRaises(ValueError):
            c.resolve(self.rows[2], {**self.proof['2024268'], 'part': self.proof['2024268']['otherPart']}, self.groups)
