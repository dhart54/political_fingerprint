import json
import subprocess
import unittest

from sequence import HERE, inputs, reconstruct


class Sequence(unittest.TestCase):
    def setUp(self):
        self.floor, self.bill, self.packet, self.receipts = inputs()

    def run_case(self):
        return reconstruct(self.floor, self.bill, self.packet, self.receipts)

    def test_exact_replay_and_arithmetic(self):
        result = self.run_case()
        self.assertEqual(json.loads(json.dumps(result)), json.loads((HERE/'audit.json').read_bytes()))
        tokens = result['distinct_tokens']
        self.assertEqual({k:v['observed_subtotal'] for k,v in tokens.items()},
                         {'22':2908000, '24':1188609000, '25':230599000, '296':1000000000})
        self.assertEqual(tokens['24']['bloc'], [1000000, -1000000])
        self.assertTrue(all(v['operative_at_question'] is None for v in tokens.values()))
        self.assertFalse(result['complete_sequence_certified'])
        self.assertEqual(result['upstream_holds'], [19,37,56,59])

    def test_no_later_backfill(self):
        before = self.run_case()
        self.floor['later']['example'] = 'synthetic conflicting engrossed print'
        self.assertEqual(before, self.run_case())

    def test_prior_replacement(self):
        self.packet['partC'] = self.packet['partC'].replace('after the first dollar amount, insert',
                                                          'strike the first dollar amount and insert')
        with self.assertRaisesRegex(ValueError, 'unparsed instruction'):
            self.run_case()

    def test_missing_en_bloc_member(self):
        self.floor['texts'] = [x for x in self.floor['texts'] if x['number'] != 12]
        with self.assertRaisesRegex(ValueError, 'missing adopted text'):
            self.run_case()

    def test_no_early_voice_credit(self):
        self.floor['offers'][1][1] = 'agreed'
        with self.assertRaisesRegex(ValueError, 'decision'):
            self.run_case()

    def test_disordered_or_incomplete(self):
        offers = self.floor['offers']
        offers[2], offers[3] = offers[3], offers[2]
        with self.assertRaisesRegex(ValueError, 'identity'):
            self.run_case()
        offers.pop()
        with self.assertRaisesRegex(ValueError, 'inventory'):
            self.run_case()

    def test_adjacent_same_dollars(self):
        lines = self.packet['pages'][0]['lines']
        lines[16] = lines[16].replace('$2,300,000', '$2,908,000')
        self.packet['partD']['10'] = self.packet['partD']['10'].replace('line 8', 'line 17')
        with self.assertRaisesRegex(ValueError, 'stage text'):
            self.run_case()

    def test_unobserved_change(self):
        self.floor['texts'][0]['anchors'].append('Page 25, line 21')
        with self.assertRaisesRegex(ValueError, 'unexpected same-line'):
            self.run_case()

    def test_frontend_projection(self):
        self.run_case()
        data = json.loads(subprocess.check_output(['node','--input-type=module','-e',
            'import a from "./lib/accountOffers.mjs"; console.log(JSON.stringify(a))'],
            cwd=HERE.parent.parent/'frontend'))
        self.assertEqual(len(data), 3)
        for entry, (roll, label, amount, page, line) in zip(data, [
                ('463','Commission on Security and Cooperation in Europe, Salaries and Expenses',
                 '$2,908,000',22,8),
                ('464','U.S. Agency for International Development (USAID), Operating Expenses',
                 '$607,404,000',24,8),
                ('465','USAID Capital Investment Fund','$230,599,000',25,21)]):
            r = self.receipts[roll]
            offer, decision = entry['offer'], entry['decision']
            action = 'house:118:1:' + roll
            self.assertEqual([entry['action'],offer['action'],decision['action']], [action]*3)
            self.assertEqual(entry['parent'], r['clerk']['measure'])
            self.assertIn(r['sources']['clerk_url'],entry['voteSources'])
            self.assertEqual(entry['printed'], r['printed']['number'])
            self.assertEqual(offer['text'], self.packet['partD'][entry['printed']])
            self.assertEqual(offer['source'], self.floor['record'])
            self.assertEqual(offer['page'], r['floor']['page'])
            self.assertEqual(offer['date'], r['clerk']['day'])
            self.assertEqual(offer['printSource'], self.packet['pdf']+'#page='+str(page))
            self.assertEqual(offer['offsetSource'], None if roll=='464' else self.packet['pdf']+'#page=296')
            self.assertEqual([offer['account'],offer['dollars'],offer['line']], [label,amount,line])
            self.assertIn(f'Page {page}, line {line},',offer['text'])
            self.assertIn(f'(reduced by {amount})',offer['text'])
            self.assertEqual(decision['source'], r['sources']['record_url'])
            self.assertEqual(decision['page'], r['recorded']['result_page'])
            self.assertEqual(decision['result'], r['recorded']['result'])
