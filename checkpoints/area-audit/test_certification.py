import unittest
from certification import compare, packet


class Certification(unittest.TestCase):
    def test_same_condition_distinct_decisions(self):
        result = compare(packet())
        self.assertEqual(result['amendments'], ['2023236', '202532'])
        self.assertTrue(result['shared_condition'])
        self.assertFalse(result['independent_proposals'])
        self.assertEqual(result['decisions'], ['rejected'] * 2)
        self.assertEqual(result['passage'], '202533')
        self.assertFalse(result['passage_is_condition_vote'])
        self.assertEqual(result['member_support'], 'unknown')

    def test_no_borrowing(self):
        for key in ('header', 'question', 'offer', 'start', 'result'):
            p = packet()
            p['late'][key] = p['early'][key]
            with self.subTest(key=key), self.assertRaises(ValueError):
                compare(p)

    def test_timing_and_authority(self):
        for k, field, before, after in [
            ('early', 'offer', 'each certify', 'jointly certify'),
            ('late', 'offer', 'as the designee', 'as the sponsor'),
            ('late', 'print', 'jointly in the Federal Register', 'separately'),
            ('late', 'start', 'section 5', 'section 4'),
            ('late', 'resume', 'amendment No. 2', 'amendment No. 1'),
            ('late', 'result', 'rejected', 'agreed to')]:
            p = packet()
            self.assertIn(before, p[k][field]['text'])
            p[k][field]['text'] = p[k][field]['text'].replace(before, after)
            with self.subTest(field=field), self.assertRaises(ValueError):
                compare(p)
