"""Offline source inspection only. Run with A or B and append selected controls.
A and B select research routes. A route assignment never proves authorship or identity.
"""
import hashlib
import json
from pathlib import Path
import sys
import unittest

import test_committee_docket as docket
import test_health_role_shadow as health

PINS = [(health, '899acac2237653f6d798879ac1e07213d138da9796a4aa4e40fd4dee293d4da1'),
        (docket, '145f8005e21bffbf1396ef441d8b8714c54c9f3ecb8df90f8077433d4fe0d1bc')]
ROUTES = {'A': (health.F, 'Health'), 'B': (health.M, 'Immigration')}
ITEM = '115787-ANS-6'
READ = 'Read archived docket'


def inspect_case(case, owner, *path, line=docket.BULLET, url=docket.URL):
    for module, digest in PINS:
        docket.inv.pinned(Path(module.__file__), digest)
    expected, area = ROUTES[case]
    if owner != expected:
        raise ValueError('wrong research route')
    if not path:
        return dict(area=area, lookup=owner, open=['Evidence'])
    if path == ('Evidence',):
        return dict(open=[health.KEY if case == 'A' else ITEM])
    if case == 'A':
        page = health.navigate(health.baseline(), owner, area, *path)
        if len(path) == 2:
            return {k: page[k] for k in ('measure','date','source_access','open')}
        return page
    if path[:2] != ('Evidence', ITEM):
        raise ValueError('unknown case item')
    row, = (r for r in docket.inv.controls() if r['kind']=='committee')
    if row['member_id'] is not None:
        raise ValueError('unexpected identity edition')
    matched = isinstance(line, str) and docket.observation(row, url, [line]) is not None
    page = dict(date=row['day'], edition=row['stage'], measure='H.R. 2640 (118th Congress)',
                original=docket.URL, member_id=None, amendment_text=None, live_opened=False)
    if len(path) == 2:
        return dict(page, open=[READ] if matched else [],
                    source_access='Offline docket' if matched else 'Link only')
    if path != ('Evidence', ITEM, READ) or not matched:
        raise ValueError('no verified excerpt')
    return dict(page, attribution='U.S. House Committee on the Judiciary',
                locator='Amendments, H.R. 2640 ANS, item 6', excerpt=docket.BULLET,
                access='Offline docket', excerpt_sha256=hashlib.sha256(docket.BULLET.encode()).hexdigest())


class Pair(unittest.TestCase):
    def test_independent_sources(self):
        for case, key, read in [('A',health.KEY,health.READ), ('B',ITEM,READ)]:
            owner = ROUTES[case][0]
            path = []
            for control in ['Evidence',key,read]:
                step = inspect_case(case, owner, *path)
                self.assertEqual(step['open'], [control])
                self.assertTrue({'excerpt','limit','role'}.isdisjoint(step))
                path.append(control)
            result = inspect_case(case, owner, *path)
            self.assertFalse(result['live_opened'])
            self.assertEqual(hashlib.sha256(result['excerpt'].encode()).hexdigest(), result['excerpt_sha256'])
            if case == 'B':
                self.assertIsNone(result['member_id'])
                self.assertIsNone(result['amendment_text'])
                self.assertNotIn(owner, json.dumps(result))

    def test_isolation(self):
        for case, other in [('A','B'), ('B','A')]:
            with self.assertRaises(ValueError):
                inspect_case(case, ROUTES[other][0], 'Evidence')
            with self.assertRaises(ValueError):
                inspect_case(case, ROUTES[case][0], 'Evidence', ITEM if case=='A' else health.KEY)

    def test_missing_or_altered(self):
        path = ('B', health.M, 'Evidence', ITEM)
        for bad in [dict(line=None), dict(url=health.INDEX[-1]),
                    dict(line=docket.BULLET.replace('#6','#3')),
                    dict(line=docket.BULLET.replace('voice vote','recorded vote'))]:
            self.assertEqual(inspect_case(*path, **bad)['open'], [])
            with self.assertRaises(ValueError):
                inspect_case(*path, READ, **bad)


if __name__ == '__main__':
    case, *path = sys.argv[1:]
    print(json.dumps(inspect_case(case, ROUTES[case][0], *path), indent=2))
