import unittest
from copy import deepcopy
import renewal as r


class Renewal(unittest.TestCase):
    def test_windows(self):
        result = r.compare(r.packet())
        self.assertEqual(result['fiscal_years_inclusive'], {
            '118hr4531eh': [2024, 2028], '119hr2483eh': [2026, 2030], '119publ44': [2026, 2030]})

    def test_header(self):
        for index, old, new in [(0, '715', '714'), (0, '4531', '2483'), (1, '12,', '11,'),
                                (1, '118th', '119th'), (2, ', as Amended', ''), (3, 'Passed', 'Failed')]:
            p = r.packet()
            header = p['clerk']['header']
            self.assertIn(old, header[index])
            header[index] = header[index].replace(old, new)
            with self.subTest(field=old), self.assertRaisesRegex(ValueError, 'Clerk'):
                r.compare(p)

    def test_substitutions(self):
        p = r.packet()
        for node, field, value in [
            ('clerk', 'url', 'https://clerk.house.gov/Votes/2025151'),
            ('later', 'url', p['earlier']['url']),
            ('later', 'short_title', p['earlier']['short_title']),
            ('law', 'bill', 'NOTE: Dec. 1, 2025 -  [H.R. 4531]'),
            ('law', 'url', p['later']['url']),
            ('law', 'authorization', p['law']['authorization'].replace('2026 through 2030', '2024 through 2028')),
            ('print', 'page5', p['print']['page5'][::-1]),
        ]:
            trial = deepcopy(p)
            trial[node][field] = value
            with self.subTest(node=node, field=field), self.assertRaises(ValueError):
                r.compare(trial)

    def test_matching_wrong_text_in_all_later_sources(self):
        p = r.packet()
        for node in ('later', 'law'):
            p[node]['authorization'] = p[node]['authorization'].replace('2026 through 2030', '2024 through 2028')
        p['print']['page5'] = [x.replace('2026', '2024').replace('2030', '2028') for x in p['print']['page5']]
        with self.assertRaisesRegex(ValueError, 'authorization window'):
            r.compare(p)
