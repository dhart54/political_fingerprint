"""Private offline check, Python 3.11+, standard library. Never reads HTML or ballots.
python -B test_reader_dependencies.py EDITION_SHA256 TRUST_SHA256 trusted.json observed.json
Both pins are SHA-256 of raw bytes, supplied independently by the custodian.
Confirm the reader hash locally before observation. Freeze the selected denominator
and independently review the exact action and material qualification before matching.
Never generate the trust file from what the reader happens to link to.

Both files: {"edition":hex,"findings":[{"route":opaque,"ref":stable,
"action":slot,"caveat":slot}]}. Route scopes a finding to one profile/area.
Trusted slot: null (unreviewed) or {"visible_ref":stable,"event":stable,
"date":"YYYY-MM-DD","stage":string,"kind":kind,"url":https,"locator":string,
"excerpt_sha256":hex}. Date = event date. Stage names the precise source version.
Use an edition-specific visible anchor or hash for each statement. Pin only excerpts
independently found sufficient for that statement. Hash the exact JSON value as in
excerpt_pin. For an observation use the same fields plus access="offline", or
access="link_only" without excerpt_sha256. Hash only what actually opened locally.
Use {"access":"absent"} for checked absence or {"access":"unknown"} if unchecked.
A missing observation stays unknown. Unlisted findings, duplicate keys or conflicting
editions invalidate the run. No page access, reader understanding or approval inferred.
Tests use real public adapter selections and an adapter file pin, never a private edition.
"""
import argparse
from copy import deepcopy
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit


KINDS = {'clerk_header', 'floor_record', 'floor_print', 'engrossed_text',
         'enrolled_text', 'public_law', 'agency_report', 'release_notice'}
SLOTS = ('action', 'caveat')
FIELDS = {'visible_ref', 'event', 'date', 'stage', 'kind', 'url', 'locator'}
PIN = 'excerpt_sha256'


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def excerpt_pin(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                             allow_nan=False).encode()).hexdigest()


def valid_hash(value):
    return isinstance(value, str) and bool(re.fullmatch('[0-9a-f]{64}', value))


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def index(doc, edition):
    require(type(doc) is dict and set(doc) == {'edition', 'findings'}
            and doc['edition'] == edition, 'edition or envelope mismatch')
    require(type(doc['findings']) is list, 'missing findings')
    rows = {}
    for row in doc['findings']:
        require(type(row) is dict and set(row) == {'route', 'ref', *SLOTS},
                'unexpected finding schema')
        key = row['route'], row['ref']
        require(all(type(k) is str and k.strip() == k and k for k in key), 'bad reference')
        require(key not in rows, 'duplicate finding')
        rows[key] = row
    return rows


def validate(slot, trusted):
    if trusted and slot is None:
        return
    require(type(slot) is dict, 'bad dependency')
    access = 'offline' if trusted else slot.get('access')
    if access in ('unknown', 'absent'):
        require(set(slot) == {'access'}, 'ambiguous absence')
        return
    require(access in ('offline', 'link_only'), 'bad access type')
    fields = FIELDS.copy()
    if not trusted:
        fields.add('access')
    if access == 'offline':
        fields.add(PIN)
        require(valid_hash(slot.get(PIN)), 'missing excerpt pin')
    require(set(slot) == fields and all(type(x) is str and x.strip() for x in slot.values()),
            'invalid dependency fields')
    require(date.fromisoformat(slot['date']).isoformat() == slot['date'], 'bad event date')
    u = urlsplit(slot['url'])
    require(u.scheme == 'https' and u.hostname and not u.username and not u.password
            and slot['kind'] in KINDS, 'bad source identity')


def compare(need, seen):
    validate(need, True)
    validate(seen, False)
    access = seen['access']
    reasons = []
    if need is None:
        reasons.append('unreviewed')
    if access in ('unknown', 'absent'):
        reasons.append(access)
    elif need is not None:
        reasons.extend('conflict.' + k for k in sorted(need) if k in seen and need[k] != seen[k])
    if access == 'link_only':
        reasons.append(access)
    state = ('withheld' if any(r not in ('unknown', 'unreviewed') for r in reasons)
             else 'unknown' if reasons else 'eligible')
    return dict(state=state, access=access, kind=seen.get('kind'), reasons=reasons)


def report(edition, trust_pin, trust_bytes, observation_bytes):
    require(valid_hash(edition) and sha256(trust_bytes).hexdigest() == trust_pin,
            'invalid edition or trust digest')
    expected, actual = [index(json.loads(raw, object_pairs_hook=unique), edition)
                        for raw in (trust_bytes, observation_bytes)]
    require(expected and actual.keys() <= expected.keys(), 'empty scope or unexpected selection')
    counts = dict(eligible=0, withheld=0, unknown=0)
    results = []
    for key, row in sorted(expected.items()):
        a, b = row['action'], row['caveat']
        if a is not None:
            validate(a, True)
            if a['event'].startswith('house:'):
                require(a['kind'] in ('clerk_header', 'floor_record'), 'not a House decision source')
        if a is not None and b is not None:
            validate(b, True)
            require(a['visible_ref'] != b['visible_ref'] and
                    (a['url'], a['locator']) != (b['url'], b['locator']),
                    'reused statement or evidence locator')
        checks = {k: compare(row[k], actual.get(key, {}).get(k, {'access': 'unknown'}))
                  for k in SLOTS}
        states = {v['state'] for v in checks.values()}
        state = next(s for s in ('withheld', 'unknown', 'eligible') if s in states)
        counts[state] += 1
        results.append(dict(route=key[0], ref=key[1], state=state, **checks))
    return dict(edition=edition, trust_sha256=trust_pin,
                observed_sha256=sha256(observation_bytes).hexdigest(),
                selected=len(expected), counts=counts, findings=results)


class Dependencies(unittest.TestCase):
    def setUp(self):
        import test_four_area_query as q
        self.edition = sha256(Path(q.__file__).read_bytes()).hexdigest()
        self.trust = dict(edition=self.edition, findings=[])
        self.seen = dict(edition=self.edition, findings=[])
        # One question and an independently scoped qualification per area.
        cases = [
            ('Health', 'house:118:1:715', 'authorization-window', 'floor_print',
             'House suspension print · amendment in the nature of a substitute'),
            ('Justice', 'house:118:2:220', 'facility-exclusion', 'engrossed_text',
             'House-engrossed text (EH) after passage'),
            ('Education', 'house:119:1:80', 'offered-threshold', 'floor_record',
             'House Record · amendment offered 2025-03-25'),
            ('Immigration', 'house:119:1:23', 'conditional-custody', 'engrossed_text',
             'Senate-engrossed text (ES) before the House')]
        for area, key, ref, kind, title in cases:
            events = q.packet(area)
            sources = dict((item['id'], docs) for item, docs in q.routes(area, events))[key]
            event = next(e for e in events if e['id'] == key)
            trusted = dict(route=area, ref=ref)
            seen = trusted.copy()
            header = 'House Clerk roll '+key.split(':')[-1]+' · header metadata only'
            for name, typ, label in [('action', 'clerk_header', header), ('caveat', kind, title)]:
                control = 'Read offline excerpt · '+label
                doc = sources[control]
                stable = dict(event=key, date=event['date'], visible_ref=control, kind=typ)
                trusted[name] = dict(stable, stage=label, url=doc['original_link_only'],
                                     locator=doc['locator'], excerpt_sha256=excerpt_pin(doc['excerpt']))
                opened = q.screen(area, 'Evidence', key, control)
                self.assertFalse(opened['live_opened'])
                seen[name] = dict(stable, event=opened['id'], access='offline',
                                  date=q.screen(area, 'Evidence', key)['date'],
                                  stage=opened['document'], url=opened['original_link_only'],
                                  locator=opened['locator'], excerpt_sha256=opened['excerpt_sha256'])
            self.trust['findings'].append(trusted)
            self.seen['findings'].append(seen)

    def replay(self, pin=None):
        raw = json.dumps(self.trust).encode()
        return report(self.edition, pin or sha256(raw).hexdigest(), raw, json.dumps(self.seen).encode())

    def test_public_controls(self):
        # Frozen for the public adapter with the Roll 151 disposition. No private edition is asserted.
        self.assertEqual(self.edition, 'c249c5fa47522e19f73a8f1860b42c744822e26ed81e379a780c5271c377ac1e')
        pin = 'eac1dddb46b4a846ab4c183e01cadf3473d5baaed5db9ba04b6373cf48f69f14'
        self.assertEqual(self.replay(pin)['counts'], dict(eligible=4, withheld=0, unknown=0))

    def test_limits(self):
        rows = self.seen['findings']
        rows[0]['action'] = dict(access='absent')
        rows[1]['caveat'].update(access='link_only')
        del rows[1]['caveat'][PIN]
        rows.pop()
        self.assertEqual(self.replay()['counts'], dict(eligible=1, withheld=2, unknown=1))
        self.trust['findings'][2]['caveat'] = None
        self.assertEqual(self.replay()['counts'], dict(eligible=0, withheld=2, unknown=2))

    def test_exact_bindings(self):
        rows = self.seen['findings']
        old = rows[-1]['caveat']
        for field, value in dict(stage='ENR', kind='public_law', event='PL119-1',
                                 date='2025-01-29', locator='other', visible_ref='other',
                                 url='https://www.govinfo.gov/', excerpt_sha256='0'*64).items():
            rows[-1]['caveat'] = dict(old, **{field:value})
            result = self.replay()
            self.assertEqual(result['counts']['withheld'], 1)
            failure = next(r for r in result['findings'] if r['state']=='withheld')
            self.assertEqual(failure['caveat']['reasons'], ['conflict.'+field])
        rows[-1]['caveat'] = rows[0]['caveat']
        self.assertEqual(self.replay()['counts']['withheld'], 1)

    def test_invalid_requirements(self):
        row = self.trust['findings'][0]
        row['caveat'] = row['action'].copy()
        with self.assertRaises(ValueError):
            self.replay()
        row['caveat'] = None
        row['action']['kind'] = 'public_law'
        with self.assertRaises(ValueError):
            self.replay()
        with self.assertRaises(ValueError):
            json.loads('{"event":"a","event":"b"}', object_pairs_hook=unique)

    def test_integrity(self):
        with self.assertRaises(ValueError):
            self.replay('0'*64)
        for doc in (self.trust, self.seen):
            rows = doc['findings']
            for row in [rows[0], dict(rows[0], caveat=None)]:
                rows.append(deepcopy(row))
                with self.assertRaises(ValueError):
                    self.replay()
                rows.pop()
            doc['edition'] = '0'*64
            with self.assertRaises(ValueError):
                self.replay()
            doc['edition'] = self.edition
        self.seen['findings'][0]['route'] = 'other'
        with self.assertRaises(ValueError):
            self.replay()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for key in ('edition', 'trust_pin', 'trusted', 'observed'):
        parser.add_argument(key)
    args = parser.parse_args()
    try:
        print(json.dumps(report(args.edition, args.trust_pin, Path(args.trusted).read_bytes(),
                                Path(args.observed).read_bytes()), indent=2))
    except (OSError, ValueError, TypeError):
        parser.error('No counts issued. Check edition, pins, selected scope and input schema.')
