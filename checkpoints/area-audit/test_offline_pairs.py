"""Two public source pairs. Standalone Python 3.11+, no reader access, writes or network.
python -B test_offline_pairs.py Immigration   # or Health, public JSON to stdout
python -B -m unittest test_offline_pairs      # with the archived adapter present

Private integration only. Verify this module against the approved checkpoint.
Before inserting into a separate candidate, freeze one independently authenticated
binding per finding as raw JSON and pin its SHA-256 outside the candidate:
{edition,owner,route,ref,area,event,action_ref,caveat_ref,pair_sha256}.
edition is the original edition SHA-256. References are existing stable identifiers
or hashes for the independently reviewed visible finding and its two dependencies.
Call attach(raw_binding, trusted_sha256, actual_context, pair) with actual_context
read independently from the active original route (same fields except pair_sha256).
Use a fresh check on every route switch. Never derive the binding from the pair.
A ValueError withholds both fields. The binding does not confer display permission.
Render strings as text and lists as separate ordered text blocks. Keep original
links separate. Never serialize raw JSON into executable HTML. Pin new candidate
bytes separately and collect fresh observed dependencies via test_reader_dependencies.
Exported excerpts are JSON values, not whole documents or evidence of a live open.
"""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import re
import unittest


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return sha256(raw.encode()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    obj = {}
    for key, value in items:
        require(key not in obj, 'duplicate key')
        obj[key] = value
    return obj


PINS = {'Immigration': '84700d22bb1f569df23ab91cb3a50b92f2a54b2fe02e580752fb844cf456a15c',
 'Health': '4ea72fe34104de7d6be46ca6b1e04326b53d7307dab6d0e35b306bd1f30c13e7'}
SOURCES = {'Immigration': {'area': 'Immigration',
                 'measure': 'S. 5',
                 'question': 'On Passage',
                 'result': 'Passed',
                 'qualification': 'Section 2 requires both the listed inadmissibility and offense conditions. The '
                                  'custody instruction applies if the person is not otherwise detained by '
                                  'federal, state or local officials. The text does not document any detention or '
                                  'removal.',
                 'implementation': 'unverified',
                 'live_opened': False,
                 'action': {'event': 'house:119:1:23',
                            'date': '2025-01-22',
                            'stage': 'House Clerk roll 23 · header metadata only',
                            'kind': 'clerk_header',
                            'url': 'https://clerk.house.gov/Votes/202523',
                            'locator': 'Roll 23',
                            'access': 'offline',
                            'excerpt': ['# Roll Call 23 | Bill Number: S. 5',
                                        'Jan 22, 2025, 05:01 PM | 119th Congress, 1st Session',
                                        'Vote Question: On Passage',
                                        'Laken Riley Act',
                                        'Status: Passed'],
                            'excerpt_sha256': 'a9633e529acb09b74ee9313aa76f7be0266471acdecec57fe2f704ddcc642e08'},
                 'caveat': {'event': 'house:119:1:23',
                            'date': '2025-01-22',
                            'stage': 'Senate-engrossed text (ES) before the House',
                            'kind': 'engrossed_text',
                            'url': 'https://www.govinfo.gov/content/pkg/BILLS-119s5es/html/BILLS-119s5es.htm',
                            'locator': '§2, (1)(E) and (3)',
                            'access': 'offline',
                            'excerpt': ['(E)(i) is inadmissible under paragraph (6)(A), (6)(C), or (7) of section '
                                        '212(a); and ``(ii) is charged with, is arrested for, is convicted of, '
                                        'admits having committed, or admits committing acts which constitute the '
                                        'essential elements of any burglary, theft, larceny, shoplifting, or '
                                        'assault of a law enforcement officer offense, or any crime that results '
                                        "in death or serious bodily injury to another person,'';",
                                        '``(3) Detainer.--The Secretary of Homeland Security shall issue a '
                                        'detainer for an alien described in paragraph (1)(E) and, if the alien is '
                                        'not otherwise detained by Federal, State, or local officials, shall '
                                        "effectively and expeditiously take custody of the alien.''."],
                            'excerpt_sha256': '8a2e8e8221fcdb493fad38545583f0166b3f68f6254b0c150dd463949de168d8'}},
 'Health': {'area': 'Health',
            'measure': 'H.R. 2483',
            'question': 'On Passage',
            'result': 'Passed',
            'qualification': 'The later law authorizes $505,579,000 for each fiscal year from 2026 through 2030 '
                             'in this provision. It does not establish uninterrupted authority, an appropriation, '
                             'spending or delivery.',
            'implementation': 'unverified',
            'live_opened': False,
            'action': {'event': 'house:119:1:151',
                       'date': '2025-06-04',
                       'stage': 'House Republican Cloakroom · floor result 2025-06-04',
                       'kind': 'floor_record',
                       'url': 'https://repcloakroom.house.gov/floor/wednesday-june-4th-2025/',
                       'locator': 'H R 2483 · On passage · Roll no. 151',
                       'access': 'offline',
                       'excerpt': ['H R 2483 – SUPPORT for Patients and Communities Reauthorization Act',
                                   'On passage Passed by the Yeas and Nays: 366 – 57 (Roll no. 151).'],
                       'excerpt_sha256': 'e606b5f5a58ce3c08fa8c6a004bf86494ba269887b0b6cdd5d7ee2c6adc5ddb2'},
            'caveat': {'event': 'PL119-44',
                       'date': '2025-12-01',
                       'stage': 'Enacted law · Public Law 119-44',
                       'kind': 'public_law',
                       'url': 'https://www.govinfo.gov/content/pkg/PLAW-119publ44/html/PLAW-119publ44.htm',
                       'locator': '§103(c), PHSA §392A(e) · 139 Stat. 671',
                       'access': 'offline',
                       'excerpt': '(c) <<NOTE: Time periods.>>  Authorization of Appropriations.-- Section '
                                  '392A(e) of the Public Health Service Act (42 U.S.C. 280b-1(e)) is amended by '
                                  "striking ``$496,000,000 for each of fiscal years 2019 through 2023'' and "
                                  "inserting ``$505,579,000 for each of fiscal years 2026 through 2030''.",
                       'excerpt_sha256': '0352e6fa5d1d53ff1735a6cf8162b798e7eb0243441fc9ee6af3a95ce8ed25b3'}}}


def verify(area, pair):
    require(area in PINS and digest(pair) == PINS[area], 'unverified or incomplete pair')
    for slot in ('action', 'caveat'):
        doc = pair[slot]
        require(digest(doc['excerpt']) == doc['excerpt_sha256'], 'changed excerpt')
    return deepcopy(pair)


def export(area):
    require(area in PINS, 'unsupported area')
    return verify(area, SOURCES[area])


CONTEXT = {'edition', 'owner', 'route', 'ref', 'area', 'event', 'action_ref', 'caveat_ref'}


def attach(binding, trusted_sha256, actual, pair):
    require(sha256(binding).hexdigest() == trusted_sha256, 'untrusted binding')
    expected = json.loads(binding, object_pairs_hook=unique)
    require(type(expected) is dict and set(expected) == CONTEXT | {'pair_sha256'},
            'invalid binding schema')
    pin = expected.pop('pair_sha256')
    require(all(type(v) is str and v and v == v.strip() for v in expected.values())
            and re.fullmatch('[0-9a-f]{64}', expected['edition'])
            and expected['action_ref'] != expected['caveat_ref']
            and expected == actual, 'wrong route, edition, owner or reference')
    area = expected['area']
    require(pin == PINS.get(area), 'unbound pair')
    bound = verify(area, pair)
    require(bound['action']['event'] == expected['event'], 'wrong action')
    return bound


def requirements(binding, trusted_sha256, actual, pair):
    """Expected fields only. Never use these as observations from the candidate."""
    bound = attach(binding, trusted_sha256, actual, pair)
    row = dict(route=actual['route'], ref=actual['ref'])
    for slot in ('action', 'caveat'):
        doc = bound[slot]
        row[slot] = {k:v for k,v in doc.items() if k not in ('access', 'excerpt')}
        row[slot]['visible_ref'] = actual[slot+'_ref']
    return row


class OfflinePairs(unittest.TestCase):
    def test_gate_compatibility(self):
        import test_reader_dependencies as gate
        import test_four_area_query as q
        for area in PINS:
            pair = export(area)
            actual = dict(edition='a'*64, owner='control-A', route='route-A', ref='finding',
                          area=area, event=pair['action']['event'], action_ref='a', caveat_ref='b')
            binding = json.dumps(dict(actual, pair_sha256=PINS[area])).encode()
            expected = requirements(binding, sha256(binding).hexdigest(), actual, pair)
            for slot in ('action', 'caveat'):
                doc = pair[slot]
                opened = q.screen(area, 'Evidence', doc['event'], 'Read offline excerpt · '+doc['stage'])
                observed = dict(event=opened['id'], stage=opened['document'], kind=doc['kind'],
                                visible_ref=actual[slot+'_ref'], date=doc['date'], access='offline',
                                url=opened['original_link_only'], locator=opened['locator'],
                                excerpt_sha256=gate.excerpt_pin(opened['excerpt']))
                self.assertEqual(gate.compare(expected[slot], observed)['state'], 'eligible')
                self.assertEqual(gate.compare(expected[slot], {'access':'absent'})['state'], 'withheld')

    def test_exact_archives(self):
        import test_four_area_query as q
        for area in PINS:
            pair = export(area)
            self.assertEqual(pair['implementation'], 'unverified')
            self.assertFalse(pair['live_opened'])
            for slot in ('action', 'caveat'):
                doc = pair[slot]
                opened = q.screen(area, 'Evidence', doc['event'], 'Read offline excerpt · '+doc['stage'])
                self.assertEqual(opened['excerpt'], doc['excerpt'])
                self.assertEqual(opened['excerpt_sha256'], doc['excerpt_sha256'])
                self.assertEqual(opened['original_link_only'], doc['url'])
                self.assertEqual(opened['locator'], doc['locator'])
                event = next(e for e in q.packet(area) if e['id'] == doc['event'])
                self.assertEqual(event['date'], doc['date'])
                if slot == 'action':
                    self.assertEqual(event['result'], pair['result'])
                    self.assertEqual(event['question'], 'Vote Question: '+pair['question'])
        self.assertEqual(export('Health')['caveat']['event'], 'PL119-44')
        self.assertEqual(export('Immigration')['caveat']['event'], 'house:119:1:23')

    def test_substitution(self):
        import test_four_area_query as q
        base, later = q.immigration.load()
        pair = export('Immigration')
        for version in ('law', 'enrolled'):
            replacement = later[version]
            self.assertEqual([replacement['trigger'], replacement['detainer']], pair['caveat']['excerpt'])
            bad = deepcopy(pair)
            bad['caveat']['url'] = replacement['url']
            with self.assertRaises(ValueError):
                verify('Immigration', bad)
        for area in PINS:
            pair = export(area)
            for slot in ('action', 'caveat'):
                bad = deepcopy(pair)
                del bad[slot]
                with self.assertRaises(ValueError):
                    verify(area, bad)
            for bad in [dict(pair, caveat=pair['action']), dict(pair, action=pair['caveat']),
                        dict(pair, implementation='delivered'), dict(pair, result='Enacted'),
                        dict(pair, caveat=dict(pair['caveat'], access='link_only')),
                        dict(pair, qualification='Funds were spent.'), dict(pair, owner='peer')]:
                with self.assertRaises(ValueError):
                    verify(area, bad)

    def test_isolation(self):
        for area in PINS:
            pair = export(area)
            actual = dict(edition='a'*64, owner='control-A', route='route-A', ref='finding',
                          area=area, event=pair['action']['event'], action_ref='a', caveat_ref='b')
            binding = json.dumps(dict(actual, pair_sha256=PINS[area])).encode()
            trusted = sha256(binding).hexdigest()
            self.assertEqual(attach(binding, trusted, actual, pair), pair)
            for field in CONTEXT:
                with self.assertRaises(ValueError):
                    attach(binding, trusted, dict(actual, **{field:'other'}), pair)
            with self.assertRaises(ValueError):
                attach(binding+b' ', trusted, actual, pair)
            with self.assertRaises(ValueError):
                attach(binding, trusted, actual, export(next(a for a in PINS if a != area)))
            for change in (dict(caveat_ref='a'), dict(event='PL119-1')):
                wrong = dict(actual, **change)
                raw = json.dumps(dict(wrong, pair_sha256=PINS[area])).encode()
                with self.assertRaises(ValueError):
                    attach(raw, sha256(raw).hexdigest(), wrong, pair)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('area', choices=PINS)
    args = parser.parse_args()
    print(json.dumps(dict(pair_sha256=PINS[args.area], pair=export(args.area)), ensure_ascii=False, indent=2))
