"""Offline public excerpts. Dates retain the precision stated by DOJ OIG."""
import unittest

from test_berlin_followup import BERLIN, PDF, evidence

ORIGINAL = 'https://oig.justice.gov/sites/default/files/reports/19-04.pdf'
LISTING = ('https://oig.justice.gov/reports/review-and-inspection-metropolitan-'
           'detention-center-brooklyn-facilities-issues-and-related')
# One-based PDF pages. The later paragraph identifies the earlier report and
# repeats the distinctive instruction. Recommendation number comes from 19-04.
REQUEST = (
    '4. Ensure that, in the absence of Building Management System software, '
    'institutions use a consistent and sound method to measure and document '
    'temperatures and record all maintenance performed on heating, ventilation, '
    'and cooling equipment.'
)
ORIGIN = ('DOJ OIG', '19-04', 'MDC Brooklyn', 4, '2019-09-26', LISTING,
          ORIGINAL + '#page=48', REQUEST)
INITIAL = (ORIGINAL + '#page=62', 'Resolved', 'BOP concurred',
           'OIG requested documentation of guidance by December 26, 2019.')
FOLLOWUP = (
    'DOJ OIG', '27-002', PDF + '#page=52', 'Appendix 2, item III', '19-04',
    'September 2019', 'MDC Brooklyn', PDF + '#page=43',
    'institutions use a consistent and sound method to measure and document '
    'temperatures and record all maintenance performed on HVAC equipment.',
    'The OIG closed this recommendation in June 2026, after the BOP updated '
    'policy to address temperature measurement and documentation practices.'
)


def check_closure(origin, initial, followup):
    """One reviewed cross-reference only. Do not generalize from status labels."""
    if (origin, initial) != (ORIGIN, INITIAL):
        raise ValueError('unverified original')
    row = dict(report=origin[1], recommendation=origin[3], initial_status=initial[1],
               original=origin[6], initial_review=initial[0], closure_month=None,
               closure_source=None, basis=None, statutory_compliance=None,
               implementation_at_individual_facilities=None)
    if followup is None:
        return row
    if followup != FOLLOWUP:
        raise ValueError('unverified follow-up')
    # Preserve the original condition even though the later summary abbreviates it.
    wording = followup[8].replace('HVAC', 'heating, ventilation, and cooling')
    if not (origin[7].endswith(wording) and origin[1:3] == (followup[4], followup[6])
            and followup[0] == origin[0] and followup[1] == BERLIN['report']):
        raise ValueError('cross-reference')
    return dict(row, closure_month='2026-06', closure_source=followup[7],
                basis='OIG reports a policy update on temperature measurement and documentation.')


class Closure(unittest.TestCase):
    def test_resolved_then_closed(self):
        early = check_closure(ORIGIN, INITIAL, None)
        self.assertEqual(early['initial_status'], 'Resolved')
        self.assertIsNone(early['closure_month'])
        later = check_closure(ORIGIN, INITIAL, FOLLOWUP)
        self.assertEqual((later['report'], later['recommendation'], later['closure_month']),
                         ('19-04', 4, '2026-06'))
        self.assertIsNone(later['implementation_at_individual_facilities'])
        self.assertIsNone(later['statutory_compliance'])
        self.assertIsNone(evidence(BERLIN)['recommendation_closed'])

    def test_no_transfer(self):
        for source, changes in [(ORIGIN, {1:'27-002', 2:'FCI Berlin', 3:1,
                                         7:REQUEST.split('software, ')[1]}),
                                (FOLLOWUP, {0:'BOP', 4:'26-055', 6:'FCI Lewisburg',
                                            7:BERLIN['assessment'], 9:'Resolved'})]:
            for index, value in changes.items():
                changed = source[:index] + (value,) + source[index+1:]
                with self.subTest(index=index), self.assertRaises(ValueError):
                    if source == ORIGIN:
                        check_closure(changed, INITIAL, FOLLOWUP)
                    else:
                        check_closure(ORIGIN, INITIAL, changed)


if __name__ == '__main__':
    unittest.main()
