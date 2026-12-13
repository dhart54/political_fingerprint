from copy import deepcopy
import unittest

import suspension as s


class Suspension(unittest.TestCase):
    def setUp(self):
        self.p = s.read('suspension.json', s.PACKET)

    def test_replay(self):
        receipt = s.replay()
        self.assertEqual(receipt['held_out']['roll'], '2023715')
        self.assertEqual(receipt['prior_control_rolls'], ['2025151', '202523'])

    def test_conflicts(self):
        p = self.p
        prior = s.health.packet()
        other = s.read('s5.json', 'aa6a7a6aef754eb537b5a8eb509b59bd7b01fa43e83af2699a61e61c9504adaf')
        for node, field, replacement in [
            ('motion', 'close', 'In the opinion of the Chair, two-thirds being in the affirmative, the ayes have it.'),
            ('decision', 'question', 'On Passage'),
            ('decision', 'outcome', 'The yeas and nays were ordered.'),
            ('decision', 'roll', '[Roll No. 714]'),
            ('decision', 'url', p['motion']['url']),
            ('decision', 'page', 'H6790'),
            ('print', 'url', other['floor']['url']),
            ('print', 'cover', 'Suspend the Rules and Pass the Bill, H.R. 4531'),
            ('engrossed', 'stamp', 'Passed the House of Representatives December 11, 2023.'),
            ('engrossed', 'section', p['introduced']['section']),
            ('engrossed', 'url', prior['eh']['url']),
            ('engrossed', 'url', other['senate']['url']),
            ('motion', 'H6790', prior['eh']['instruction']),
            ('introduced', 'section', p['engrossed']['section']),
        ]:
            with self.subTest(node=node, field=field), self.assertRaises(ValueError):
                trial = deepcopy(p)
                trial[node][field] = replacement
                s.audit(trial)

    def test_line_integrity(self):
        for i, old, new in [(6, '7 ', '8 '), (13, 'if it', 'unless it'), (6, 'crisis,', 'crisis'),
                            (21, '505,579', '505,578'), (9, '392A(a)(3)', '392A(a)(2)')]:
            with self.subTest(i=i):
                trial = deepcopy(self.p)
                rows = trial['print']['page4']
                self.assertIn(old, rows[i])
                rows[i] = rows[i].replace(old, new)
                with self.assertRaises(ValueError):
                    s.audit(trial)
