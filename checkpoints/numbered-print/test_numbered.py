import json
import unittest
from numbered import Sheets
from replay import HERE, SPEC, TARGETS, inputs, replay


class Numbered(unittest.TestCase):
    def setUp(self):
        self.p, self.r = inputs()

    def test_snapshot(self):
        result = replay(self.p, self.r)
        self.assertEqual(json.loads(json.dumps(result)), json.loads((HERE / 'receipt.json').read_bytes()))
        self.assertEqual([leg['part_c_deltas'] for leg in result['legs']],
                         [[], [1000000000], [-26199000], [], [1000000000]])
        self.assertIsNone(result['operative_balance'])

    def test_html_and_different_print(self):
        for pdf in [SPEC.url.replace('/pdf/', '/html/').replace('.pdf', '.htm'),
                    SPEC.url.replace('4665', '4666'), SPEC.url.replace('rh', 'eh')]:
            with self.assertRaisesRegex(ValueError, 'print source'):
                Sheets(SPEC, dict(self.p, pdf=pdf))

    def test_cover(self):
        for old, new in [('2024', '2025'), ('4665', '4666'), ('118–146', '118–149')]:
            cover = [line.replace(old, new) for line in self.p['cover']]
            with self.assertRaisesRegex(ValueError, 'cover'):
                Sheets(SPEC, dict(self.p, cover=cover))

    def test_sheet_and_stage(self):
        for field, value in [('printed', 21), ('running', '•HR 4665 EH'), ('footer', 'Frm 00022')]:
            p, _ = inputs()
            p['pages'][0][field] = value
            with self.assertRaises(ValueError):
                Sheets(SPEC, p)

    def test_synthetic_footer_and_missing_line(self):
        lines = self.p['pages'][0]['lines']
        lines[7] = '8 VerDate Jul 17 Frm 00022 $2,908,000'
        with self.assertRaisesRegex(ValueError, 'body numbering'):
            Sheets(SPEC, self.p)
        del lines[7]
        with self.assertRaisesRegex(ValueError, 'body numbering'):
            Sheets(SPEC, self.p)

    def test_synthetic_split_heading(self):
        # Move CAPITAL INVESTMENT FUND across the 24/25 break.
        self.p['pages'][1]['lines'][-1] = '25 CAPITAL INVESTMENT'
        self.p['pages'][2]['lines'][0] = '1 FUND'
        sheets = Sheets(SPEC, self.p)
        with self.assertRaisesRegex(ValueError, 'split heading'):
            sheets.account(((24, 25), ('CAPITAL INVESTMENT', 'FUND'),
                            (26, 3), 'OFFICE OF INSPECTOR GENERAL'), (25, 21))

    def test_synthetic_identical_amount_next_account(self):
        lines = self.p['pages'][0]['lines']
        lines[16] = lines[16].replace('$2,300,000', '$2,908,000')
        with self.assertRaisesRegex(ValueError, 'outside account'):
            Sheets(SPEC, self.p).account(TARGETS[22, 8][1], (22, 17))

    def test_two_dollars_on_one_line(self):
        pages = Sheets(SPEC, self.p)
        span = TARGETS[24, 8][1]
        self.assertEqual(pages.account(span, (24, 8), 2)['reported_dollars'], 182221000)
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            pages.account(span, (24, 8))
        self.p['partD']['13'] = self.p['partD']['13'].replace('first', 'second')
        with self.assertRaisesRegex(ValueError, 'stage text'):
            replay(self.p, self.r)

    def test_synthetic_intervening_boundary(self):
        self.p['pages'][2]['lines'][2] = '3 DIFFERENT ACCOUNT'
        with self.assertRaisesRegex(ValueError, 'intervening heading'):
            replay(self.p, self.r)

    def test_wrong_account_total(self):
        lines = self.p['pages'][1]['lines']
        lines[7] = lines[7].replace('$1,214,808,000', '$607,404,000')
        with self.assertRaisesRegex(ValueError, 'reported amount'):
            replay(self.p, self.r)

    def test_wrong_action(self):
        self.r['463']['floor']['number'] = '13'
        with self.assertRaisesRegex(ValueError, 'identity'):
            replay(self.p, self.r)
