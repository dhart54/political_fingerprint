import unittest
import health_reform as h


class HealthReform(unittest.TestCase):
    def test_scope(self):
        result = h.audit()
        self.assertEqual(result['relationship'], 'independent')
        self.assertEqual(result['rolls'], ['2025151', '2025349'])
        self.assertFalse(result['separate_section_vote'])
        self.assertFalse(result['common_mechanism_established'])
        self.assertIsNone(result['member_pattern'])
        self.assertIsNone(result['initiative'])

    def test_wrong_question_or_document(self):
        for wrong in ['clerk', 'question', 'later', 'material', 'law', 'result_page', 'instruction']:
            p = h.packet()
            if wrong in ('clerk', 'question'):
                p[wrong] = p['recommit'][wrong]
            elif wrong == 'later':
                p['eh']['section'] = p['later']['section']
            elif wrong == 'material':
                p['floor'] = p['material']
            elif wrong == 'law':
                p['eh']['version'] = 'ENR'
            elif wrong == 'result_page':
                p['result']['url'] = p['result']['url'].replace('page=63', 'page=65')
            else:
                p['ordered']['text'] += ' with instructions'
            with self.subTest(wrong=wrong), self.assertRaises(ValueError):
                h.verify(p)

    def test_matching_truncation_or_changed_qualifier(self):
        for term in ['in excess of a predetermined level', 'insofar as', '(b)']:
            p = h.packet()
            for doc, key in [('eh','section'), ('floor','text')]:
                body = p[doc][key]
                p[doc][key] = body.split(' (b)')[0] if term == '(b)' else body.replace(term, '')
            with self.subTest(term=term), self.assertRaisesRegex(ValueError, 'complete section'):
                h.section(p)

    def test_recommit_and_later_bill_are_not_part_of_the_decision(self):
        p = h.packet()
        decision = h.verify(p)
        self.assertEqual(decision.roll, '2025349')
        self.assertNotIn('36B', decision.wording)
        self.assertNotEqual(decision.source, p['later']['url'])
        self.assertNotEqual(decision.clerk, p['recommit']['clerk']['url'])
