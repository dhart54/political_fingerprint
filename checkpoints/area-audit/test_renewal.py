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

    def test_house_authorization_is_annual(self):
        import locators
        src = r.packet()
        pin = next(p for p in locators.entries() if p['roll'] == 151)
        result = locators.health_limits(pin, src)
        self.assertEqual(result['paragraphs'][1], src['later']['authorization'])
        self.assertIn('$505,579,000 each fiscal year from 2026 through 2030', result['authorization'])
        for bad in [dict(pin, source=src['law']['url']), dict(pin, source=src['earlier']['url']),
                    dict(pin, version='ENR'), dict(pin, action='house:118:1:715')]:
            with self.assertRaises(ValueError):
                locators.health_limits(bad, src)
        for old, new in [('$505,579,000', '$496,000,000'), ('for each of', 'in total for'),
                         ('2026', '2024'), ('2030', '2031'), ('392A(e)', '392A(a)')]:
            trial = deepcopy(src)
            for node in ('later', 'law'):
                trial[node]['authorization'] = trial[node]['authorization'].replace(old, new)
            trial['print']['page5'] = [line.replace(old, new) for line in trial['print']['page5']]
            with self.subTest(change=new), self.assertRaises(ValueError):
                locators.health_limits(pin, trial)

    def test_fy26_authorization_only(self):
        from area_audit import HERE, sha256
        self.assertEqual(sha256((HERE/'fy26-scope.md').read_bytes()).hexdigest(),
                         '2722b44ba17544e9d6daed05b0c6e641af24f4e9db96b9a9366476fa0494dbb9')
        proof = r.packet()
        result = r.compare(proof)
        self.assertIn('Section 392A(e) of the Public Health Service Act (42 U.S.C. 280b-1(e))',
                      proof['law']['authorization'])
        self.assertEqual(result['fiscal_years_inclusive']['119publ44'][0], 2026)
        self.assertEqual(set(result), {'clerk', 'locator', 'annual_authorization_usd',
                                       'fiscal_years_inclusive'})
