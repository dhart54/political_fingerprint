"""Offline source-only adapter for H.R. 3019 and USP Canaan. No reader or owner data.
python -B test_justice_local.py                 # expected public excerpts
python -B test_justice_local.py observed.json   # independently read opened controls
The observed object maps each named slot to the exact document fields below.
Dates are event dates. The report publication month is carried in its locator.
The distinct Berlin and Brooklyn controls never enter the Canaan source list.
"""
from copy import deepcopy
import json
import sys
import unittest

import test_four_area_query as q
from test_reader_dependencies import unique, require, excerpt_pin
from test_berlin_followup import BERLIN, evidence
from test_recommendation_closure import ORIGIN, INITIAL, FOLLOWUP, check_closure


SELECTIONS = {
    'decision': ('house:118:2:220', 'clerk_header', 'House Clerk roll 220 · header metadata only'),
    'house': ('house:118:2:220', 'engrossed_text', 'House-engrossed text (EH) after passage'),
    'law': ('PL118-71', 'public_law', 'Enacted law · Public Law 118-71'),
    'visit': ('26-055:visit', 'agency_report', 'DOJ OIG inspection report 26-055 · May 2026'),
    'release': ('26-055:release', 'release_notice', 'DOJ OIG release notice · title and date only'),
}


def sources():
    events = {e['id']: e for e in q.packet('Justice')}
    docs = {}
    for slot, (key, kind, label) in SELECTIONS.items():
        event = events[key]
        doc = q.screen('Justice', 'Evidence', key, 'Read offline excerpt · '+label)
        require(doc['live_opened'] is False and doc['id'] == key, 'unexpected source')
        body = doc['excerpt']
        if slot == 'house':
            # Match the six passages rendered by the existing native receipt.
            body = q.prior.o.inspection(q.prior.o.inspection_packet())['paragraphs']
            require(body == event['excerpts'][:2]+event['excerpts'][3:], 'House text mismatch')
        if slot == 'release':
            body = [doc['locator'], body]
        docs[slot] = dict(event=key, kind=kind, stage=doc['document'], date=event['date'],
                          through=event.get('through'), locator=doc['locator'],
                          url=doc['original_link_only'], excerpt=body, access='offline')
    require(excerpt_pin(docs) == PIN, 'archive drift')
    return docs


PIN = '0e5f6ce1c5cb9931cd33d6ac0903da28571bd539c4d69cf5898ffa33bd40e2bf'


def verify(observed):
    expected = sources()
    require(type(observed) is dict and set(observed) <= set(expected), 'out of scope')
    withheld = [slot for slot in expected if observed.get(slot) != expected[slot]]
    return dict(withheld=withheld,
                action_and_law=not set(withheld).intersection(('decision','house','law')),
                visit_and_release=not set(withheld).intersection(('visit','release')),
                effective_date=None, inspection_completion=None, final_report_issuance=None,
                compliance=None, corrective_plan=None, recommendation_closure=None,
                individual_action=None)


class Local(unittest.TestCase):
    def test_each_source(self):
        docs = sources()
        result = verify(docs)
        self.assertEqual(result['withheld'], [])
        self.assertTrue(result['action_and_law'] and result['visit_and_release'])
        for k in ('effective_date','inspection_completion','final_report_issuance',
                  'compliance','corrective_plan','recommendation_closure','individual_action'):
            self.assertIsNone(result[k])
        for slot in docs:
            bad = deepcopy(docs)
            del bad[slot]
            self.assertEqual(verify(bad)['withheld'], [slot])
            for field, value in [('access','link_only'),('date','2024-07-26'),
                                 ('url',BERLIN['visit']),('stage','ENR'),('excerpt',[])]:
                bad[slot] = dict(docs[slot], **{field:value})
                self.assertEqual(verify(bad)['withheld'], [slot])

    def test_near_matches(self):
        docs = sources()
        for slot, other in [('house','law'),('law','house'),('release','visit'),('visit','release')]:
            result = verify(dict(docs, **{slot:docs[other]}))
            self.assertEqual(result['withheld'], [slot])
            self.assertNotEqual(result['action_and_law'], result['visit_and_release'])
        self.assertFalse(verify(dict(docs,visit=dict(docs['visit'],through='2026-05-21')))['visit_and_release'])
        berlin = evidence(BERLIN)
        self.assertEqual(berlin['finding'][2], 'Resolved')
        self.assertIn('evidence of an implemented plan', BERLIN['requested'])
        self.assertIsNone(berlin['recommendation_closed'])
        self.assertIsNone(berlin['timeliness'])
        brooklyn = check_closure(ORIGIN, INITIAL, FOLLOWUP)
        self.assertEqual(brooklyn['closure_month'], '2026-06')
        self.assertIsNone(brooklyn['implementation_at_individual_facilities'])
        for record in (brooklyn,berlin,dict(compliance=True)):
            with self.assertRaises(ValueError):
                verify(dict(docs, corrective=record))
        with self.assertRaises(ValueError):
            check_closure(ORIGIN, INITIAL, FOLLOWUP[:6]+('USP Canaan',)+FOLLOWUP[7:])


if __name__ == '__main__':
    if len(sys.argv) == 1:
        print(json.dumps(sources(), indent=2, ensure_ascii=False))
    else:
        require(len(sys.argv)==2, 'one observation file required')
        with open(sys.argv[1], encoding='utf8') as handle:
            result = verify(json.load(handle, object_pairs_hook=unique))
        print(json.dumps(result, indent=2))
        if result['withheld']:
            sys.exit(1)
