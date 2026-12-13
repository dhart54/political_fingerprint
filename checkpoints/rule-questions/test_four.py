from copy import deepcopy
import os
from pathlib import Path
import unittest

import four as f


class Rules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = Path(os.environ['INDEX_DIR'])
        cls.old, cls.rows, cls.packets = f.load(cls.directory)

    def test_denominator(self):
        result = f.report(self.directory)
        self.assertEqual((result['previous'], len(result['matched']), result['unresolved']), (34, 4, 17))
        for key, receipt in result['matched'].items():
            self.assertEqual(receipt['holds'], self.rows[key]['flags'])
            self.assertNotIn(receipt['resolution'], self.old['pending'])
            self.assertEqual(receipt['amendment_agreed'], key != '2026123')

    def test_stages(self):
        for key, row in self.rows.items():
            for field, replacement in [('clerk','resolution'), ('resolution','clerk')]:
                p = deepcopy(self.packets[key])
                p[field] = p[replacement]
                with self.subTest(key=key, field=field), self.assertRaises(ValueError):
                    f.identity(row, p)
            for field, replacement in [('question','next'), ('roll','nextRoll'), ('result','nextResult')]:
                p = deepcopy(self.packets[key])
                p['record'][field] = p['record'][replacement]
                with self.subTest(key=key, field=field), self.assertRaises(ValueError):
                    f.identity(row, p)
            p = deepcopy(self.packets[key])
            p['digest']['bridge'] = p['digest']['bridge'].replace('Roll No. '+key[4:], 'Roll No. 999')
            with self.assertRaises(ValueError):
                f.identity(row, p)

    def test_overnight(self):
        for key, field, date, other in [('2025188','resolution','Jul 03','Jul 02'),
                                        ('2026123','clerk','Apr 17','Apr 16')]:
            p = deepcopy(self.packets[key])
            h = p[field]['header']
            h[1] = h[1].replace(date, other)
            with self.assertRaises(ValueError):
                f.identity(self.rows[key], p)

    def test_wrong_scope(self):
        for key, field, source in [
            ('202640','record','2025188'), ('2025188','record','202640'),
            ('2026123','adopted','202640'), ('2023293','related','202640'),
        ]:
            p = deepcopy(self.packets[key])
            p[field] = self.packets[source][field]
            with self.assertRaises(ValueError):
                f.scope(self.rows[key], p)

    def test_boundary(self):
        for key, field, subfield, before, after in [
            ('2023293','related','item','60. An Amendment','61. An Amendment'),
            ('2023293','record','offer','shall not be','shall be'),
            ('2025188','related','header',None,None),
            ('202640','related','body','Sec. 554.', 'Sec. 230(b).'),
            ('202640','related','order','230(b)', '554'),
            ('202640','adopted','body','section 7','section 6'),
            ('2026123','record','offer','119–25','119–26'),
            ('2026123','related','differentBill','8322','8035'),
        ]:
            p = deepcopy(self.packets[key])
            if before is None:
                p[field][subfield] = p['resolution']['header']
            else:
                self.assertIn(before, p[field][subfield])
                p[field][subfield] = p[field][subfield].replace(before, after)
            with self.subTest(key=key, subfield=subfield), self.assertRaises(ValueError):
                f.scope(self.rows[key], p)
