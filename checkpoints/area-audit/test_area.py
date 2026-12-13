from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import area_audit as audit


class Coverage(unittest.TestCase):
    def test_scopes(self):
        result = audit.report()
        self.assertEqual(len(result['code_subset']), 8)
        for who, item in result['aggregate_only'].items():
            self.assertEqual(item['reviewed'], item['expanded_route_links']+item['reviewed_without_link'])
            self.assertEqual(item['house'], item['reviewed']+item['held']+item['unjoined'])
            rows = [r for r in result['code_subset'] if r['profile']==who]
            self.assertEqual(len(rows), 4)
            for row in rows:
                for field in ['integrated_reader_verified','reviewed_denominator','sponsor_id_verified',
                              'cosponsor_id_verified','presentation_verified']:
                    self.assertIsNone(row[field])
        self.assertEqual(result['independent_source_delta']['roll'], '202523')

    def test_no_cross_fill_or_overlap(self):
        inv, stages = audit.documents()
        self.assertEqual(len(inv[audit.F, audit.J]), 5)
        self.assertEqual(stages[audit.F, audit.J], inv[audit.F, audit.J])
        self.assertIsNot(inv[audit.F, audit.J], inv[audit.M, audit.J])
        self.assertNotIn('202523', inv[audit.M, audit.I])
        self.assertNotIn('202523', stages[audit.F, audit.I])
        self.assertNotIn('2023209', inv[audit.F, audit.I])
        self.assertFalse(stages[audit.F, audit.H])
        self.assertTrue(all(not inv[audit.M, a] for a in (audit.E, audit.H)))

    def test_missing_declaration(self):
        with patch.object(audit, 'declarations', return_value=[]):
            with self.assertRaisesRegex(ValueError, 'changed public declaration'):
                audit.documents()

    def setUp(self):
        self.packet = json.loads((audit.HERE/'s5.json').read_bytes())

    def test_partial_source(self):
        self.assertEqual(audit.verify(self.packet),'202523')
        for field, value in [('trigger',self.packet['control']['trigger']),
                             ('detainer',self.packet['senate']['detainer'].replace('not otherwise','otherwise')),
                             ('version','S. 5 Enrolled')]:
            invalid = deepcopy(self.packet)
            invalid['senate'][field] = value
            with self.assertRaises(ValueError):
                audit.verify(invalid)

    def test_other_motion(self):
        self.packet['clerk']['header'][2] = 'Vote Question: On Motion to Commit'
        with self.assertRaisesRegex(ValueError,'passage'):
            audit.verify(self.packet)

    def test_other_version(self):
        self.packet['floor']['url'] = self.packet['control']['url']
        with self.assertRaisesRegex(ValueError,'version'):
            audit.verify(self.packet)

    def test_missing_qualification(self):
        del self.packet['floor']['page2'][1]
        with self.assertRaisesRegex(ValueError,'line order'):
            audit.verify(self.packet)

    def test_wrong_rule(self):
        self.packet['rule']['section2'] = 'H.R. 471'
        with self.assertRaisesRegex(ValueError,'rule'):
            audit.verify(self.packet)
