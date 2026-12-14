"""Offline fixture only. Run python -B test_source_timeline.py --html > timeline.html"""
import sys
import unittest
from html import escape
from typing import NamedTuple

import assistance
import oversight
from test_berlin_followup import BERLIN, evidence
from test_recommendation_closure import ORIGIN, INITIAL, FOLLOWUP, check_closure


class Event(NamedTuple):
    key: str
    date: str
    status: str
    note: str
    links: tuple


def archive():
    x = check_closure(ORIGIN, INITIAL, FOLLOWUP)
    y = evidence(BERLIN)
    law = oversight.inspection(oversight.inspection_packet())
    if 'Approved July 25, 2024.' not in oversight.packet()['law']['history']:
        raise ValueError('enactment date')
    proof = assistance.packet()
    assistance.compare(proof)
    a = assistance.decisions(proof)[assistance.B]
    return (
        Event('request', ORIGIN[4], 'Recommendation issued',
              'Without building management software, institutions should measure and document temperatures consistently and log all HVAC maintenance.',
              (('Original · 19-04, item 4', x['original']), ('Initial review · Resolved', x['initial_review']))),
        Event('closure', x['closure_month'], 'Inspector general closed item 4',
              'The inspector general reported a Bureau policy update on measuring and documenting temperatures.',
              (('Closure · 27-002, PDF p. 43', x['closure_source']), ('Earlier report · Appendix 2, III', FOLLOWUP[2]))),
        Event('visit', BERLIN['start'], 'Inspectors visited Berlin',
              'Justice Department inspectors visited FCI Berlin January 12–15.',
              (('Inspection · PDF p. 2', y['inspection'][3]),)),
        Event('draft', BERLIN['dated'], 'Bureau answered the draft',
              'The Bureau responded before publication. This memo addresses the draft report.',
              (('Draft response · Appendix 5', y['response_to_draft'][1]),)),
        Event('review', BERLIN['posted'], 'Report posted',
              'Item 2 concerned timely appointments. Inspectors marked it “Resolved” but requested evidence that a plan was in place.',
              (('Original · 27-002, item 2', BERLIN['recommendation_page']),
               ('Assessment · PDF p. 69', BERLIN['assessment']), ('Posting date · DOJ', BERLIN['listing']))),
        Event('house', law['date'], 'House passed H.R. 3019',
              'The House approved periodic inspections of covered federal prisons.',
              (('House text · §2', law['source']),)),
        Event('law', '2024-07-25', 'Enacted',
              'Public Law 118-71 tied effectiveness to 90 days after specified funding became available.',
              (('Public Law 118-71 · §2', law['law']),)),
        Event('offer', a.day, 'Proposed',
              'Amendment 23 would remove a feasibility study on treatment centers in Ukraine from H.R. 2670.',
              (('Underlying §750', a.limitation_source), ('Offered text · H3514', a.source))),
        Event('result', a.day, 'Amendment rejected',
              'Roll 305 decided the amendment.',
              (('Recorded result · Roll 305', a.disposition),)),
    )


CASES = (
    ('brooklyn', 'Brooklyn', 'MDC Brooklyn · 19-04 · Item 4', ('request', 'closure'),
     'Closure concerns a policy change. Practice at individual facilities remains unverified.'),
    ('berlin', 'Berlin', 'FCI Berlin · 27-002 · Item 2', ('visit', 'draft', 'review'),
     'Closure not verified. The Brooklyn closure cited elsewhere in this report concerns a different recommendation.'),
    ('act', 'Law', 'Federal Prison Oversight Act', ('house', 'law'),
     'The effective date and compliance with deadlines remain unverified here.'),
    ('study', 'Study', 'Treatment center study', ('offer', 'result'),
     'This decision alone cannot establish that a study took place or a center opened.'),
)


def verified(rows):
    # A changed or conflicting identity loses only that event. Same dates are allowed.
    groups = {}
    for row in rows:
        if type(row) is Event:
            groups.setdefault(row.key, []).append(row)
    kept = {}
    for expected in archive():
        candidates = groups.get(expected.key, [])
        if candidates and all(r == expected for r in candidates):
            kept[expected.key] = expected
    if 'request' not in kept:
        kept.pop('closure', None)
    return kept


def render(rows):
    events = verified(rows)
    nav = ''.join(f'<a href="#{key}">{label}</a>' for key, label, *_ in CASES)
    out = ['''<!doctype html><html lang=en><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>Evidence by date</title>
<style>body{margin:0 auto;max-width:36rem;padding:16px;color:#16354a;font:16px/1.42 system-ui}
nav{display:flex;justify-content:space-between}a,summary{color:#075951;display:block;padding:11px 0}
summary{cursor:pointer;font-weight:650;display:list-item}h1,h2{font:700 23px Georgia}
aside{padding:12px;background:#e9f5ee;border-left:4px solid #127563}section{border-top:1px solid #abc}
time{font-size:14px;color:#456}strong{display:block}p{margin:4px 0 12px}details{border-top:1px solid #bbd5ca}
</style><body id="top"><h1>Evidence by date</h1><nav>''', nav, '</nav>']
    for key, label, title, ids, limit in CASES:
        current = [events[i] for i in ids if i in events]
        if len(current) != len(ids):
            limit = 'Closure not verified.' if key in ('brooklyn', 'berlin') else 'Evidence incomplete.'
        out.append(f'<section id="{key}"><h2>{title}</h2><aside>{limit}')
        if current:
            out.append(f'<details><summary>Check sources · {label}</summary>')
            for event in current:
                for name, url in event.links:
                    out.append(f'<a href="{escape(url)}" target="_blank" rel="noopener noreferrer">{name} ↗</a>')
            out.append('</details>')
        out.append('</aside>')
        for e in current:
            date = 'June 2026' if e.date == '2026-06' else e.date
            out.append(f'<time datetime="{e.date}">{date}</time><strong>{e.status}</strong><p>{e.note}</p>')
        out.append('<a href="#top">Back to cases</a></section>')
    return ''.join(out) + '</body></html>'


class Timeline(unittest.TestCase):
    def test_order_and_same_day(self):
        rows = archive()
        self.assertEqual(render(rows), render(list(reversed(rows)) + list(rows)))
        self.assertEqual(render(rows).count('datetime="2023-07-13"'), 2)
        self.assertIn('datetime="2026-06">June 2026', render(rows))

    def test_source_and_precision(self):
        rows = archive()
        for wrong in [dict(date='2026-06-01'), dict(links=rows[4].links),
                      dict(status='Resolved'), dict(links=())]:
            out = render(rows + (rows[1]._replace(**wrong),))
            self.assertNotIn('Inspector general closed', out)
            self.assertIn('Report posted', out)
        self.assertNotIn('closure', verified(rows[1:]))
        conflict = rows[4]._replace(links=rows[1].links)
        self.assertEqual(render(rows + (conflict,)), render((conflict,) + rows))
        self.assertNotIn('Report posted', render(rows + (conflict,)))
        self.assertIn('Inspector general closed', render(rows + (conflict,)))
        self.assertNotIn('Enacted', render([rows[5]]))
        self.assertNotIn('Amendment rejected', render([rows[7]]))
        self.assertNotIn('Inspector general closed', render(rows[2:5]))


if __name__ == '__main__':
    if sys.argv[1:] == ['--html']:
        print(render(archive()))
    else:
        unittest.main()
