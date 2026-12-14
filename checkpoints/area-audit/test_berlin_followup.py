"""Offline public extract check. Run python -B test_berlin_followup.py --receipt.
The digest covers a reviewed transcription, not the entire PDF or current status.
"""
from datetime import date
import hashlib
import json
import sys
import unittest

import oversight

LISTING = 'https://oig.justice.gov/reports/inspection-federal-bureau-prisons-federal-correctional-institution-berlin'
PDF = 'https://www.oversight.gov/sites/default/files/documents/reports/2026-11/27-002_508.pdf'
# One-based PDF pages. The URL folder is not a report date.
BERLIN = dict(
    listing=LISTING, report='27-002', facility='FCI Berlin', location='Berlin, NH',
    posted='2026-10-15', recommendations=8,
    visit=PDF+'#page=2', agency='DOJ Office of the Inspector General',
    start='2026-01-12', end='2026-01-15',
    basis='Our inspection work is consistent with the Federal Prison Oversight Act.',
    reporting='publicly and to the U.S. Congress.',
    memo=PDF+'#page=62', author='Federal Bureau of Prisons', dated='2026-10-07',
    subject="Response to the Office of Inspector General's Draft Report",
    subject_end='Federal Correctional Institution (FCI) Berlin (A-2026-001)',
    recommendation=2, topic='timeliness of sick call appointments at FCI Berlin',
    recommendation_page=PDF+'#page=68', assessment=PDF+'#page=69',
    status='Resolved', assessment_text='The BOP’s actions are partially responsive to this recommendation.',
    requested='evidence of an implemented plan',
)
PIN = 'c7b3fd46cc9be7cc7d1f6cc5f620703a7411ec9af5e68ebfbcc982de54a2cf44'


def evidence(row):
    base = oversight.inspection(oversight.inspection_packet())
    law = oversight.packet()['law']
    if (base['action'] != 'house:118:2:220' or law['version'] != 'Public Law 118-71'
            or 'shall include a corrective action plan' not in base['paragraphs'][-2]):
        raise ValueError('statutory scope')
    if hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest() != PIN:
        raise ValueError('unreviewed agency extract')
    if not (date.fromisoformat(row['start']) <= date.fromisoformat(row['end'])
            < date.fromisoformat(row['dated']) < date.fromisoformat(row['posted'])):
        raise ValueError('chronology')
    return dict(
        law=base['law'], provision='5 USC 413(e)(2)(A), (D), (F)',
        inspection=(row['facility'], row['start'], row['end'], row['visit']),
        response_to_draft=(row['dated'], row['memo']),
        public_posting=(row['report'], row['posted'], row['listing']),
        finding=(row['recommendation'], row['topic'], row['status'], row['assessment']),
        summary='DOJ inspectors visited FCI Berlin and published findings. The Bureau answered the draft. '
                'For recommendation 2, inspectors still requested evidence that a plan was in place.',
        # A visit end is not necessarily completion. Posting does not prove every
        # recipient received a final report. A draft memo cannot prove compliance.
        effective_funding_trigger=None, inspection_completion=None, final_issue_date=None,
        all_recipients=None, statutory_response_with_plan=None, timeliness=None,
        recommendation_closed=None, later_status=None)


class Followup(unittest.TestCase):
    def test_delivery_boundary(self):
        result = evidence(BERLIN)
        self.assertEqual(result['inspection'][:3], ('FCI Berlin', '2026-01-12', '2026-01-15'))
        self.assertEqual(result['response_to_draft'][0], '2026-10-07')
        self.assertEqual(result['public_posting'][:2], ('27-002', '2026-10-15'))
        self.assertEqual(result['finding'][2], 'Resolved')
        for key in ('effective_funding_trigger', 'inspection_completion', 'final_issue_date',
                    'all_recipients', 'statutory_response_with_plan', 'timeliness',
                    'recommendation_closed', 'later_status'):
            self.assertIsNone(result[key])

    def test_near_matches(self):
        canaan = oversight.inspection_packet()['agency']
        for field, value in [('visit', canaan['url']), ('listing', canaan['announcement']),
                             ('report', '26-055'), ('agency', 'Federal Bureau of Prisons'),
                             ('end', BERLIN['posted']), ('subject', 'Response to final report'),
                             ('recommendation', 1), ('assessment', BERLIN['memo']),
                             ('status', 'Closed'), ('requested', '')]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                evidence(dict(BERLIN, **{field: value}))


if __name__ == '__main__':
    if sys.argv[1:] == ['--receipt']:
        print(json.dumps(evidence(BERLIN), indent=2))
    else:
        unittest.main()
