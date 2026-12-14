"""Offline source inspection only. Run with A or B and append selected controls.
A and B select research routes. A route assignment never proves authorship or identity.
"""
from enum import Enum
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


class Identity(str, Enum):
    VERIFIED = 'verified_actor'
    NAMED = 'source_named_identity_unverified'
    UNKNOWN = 'unavailable'


class Scope(str, Enum):
    PERSONAL = 'verified_role'
    CONTEXT = 'committee_context_only'
    HOLD = 'unavailable'


class Access(str, Enum):
    ARCHIVE = 'offline_excerpt'
    LINK = 'link_only'


def inspect_case(case, owner, *path, line=docket.BULLET, url=docket.URL,
                 candidates=(health.INDEX,), excerpt=health.INTRO):
    for module, digest in PINS:
        docket.inv.pinned(Path(module.__file__), digest)
    expected, area = ROUTES[case]
    if owner != expected:
        raise ValueError('wrong research route')
    if not path:
        return dict(area=area, lookup=owner, open=['Evidence'])
    key = health.KEY if case == 'A' else ITEM
    if path[0] != 'Evidence' or (len(path)>1 and path[1] != key):
        raise ValueError('unknown case item')

    # Only a unique, pinned action-specific ID binding can create a personal row.
    actions = []
    if case == 'A':
        if candidates != (health.INDEX,):
            raise ValueError('missing, ambiguous or conflicting actor evidence')
        view = health.baseline()
        card = health.navigate(view, owner, area, 'Evidence', key,
                               entry=candidates[0], excerpt=excerpt)
        if (card['actor'],card['role']) != (owner,'sponsor'):
            raise ValueError('wrong role')
        identity, scope = Identity.VERIFIED, Scope.PERSONAL
        actions.append(dict(member_id=card['actor'], measure=key, date=card['date'],
                            stage=card['stage'], role=card['role']))
        note = 'Member ID confirmed by a separate member index and the introduced print.'
        detail = {k: card[k] for k in ('measure','date','original','open')}
    else:
        row, = (r for r in docket.inv.controls() if r['kind']=='committee')
        if row['member_id'] is not None:
            raise ValueError('unexpected identity edition')
        observation = docket.observation(row, url, [line]) if isinstance(line, str) else None
        identity = Identity.NAMED if observation else Identity.UNKNOWN
        scope = Scope.CONTEXT if observation else Scope.HOLD
        note = ('Context only. The docket names an offerer but does not verify the link '
                'to the person in this lookup. The voice result belongs to the committee.'
                if observation else 'Verified docket excerpt unavailable.')
        detail = dict(date=row['day'], edition=row['stage'], measure='H.R. 2640 (118th Congress)',
                      original=docket.URL, member_id=None, amendment_text=None,
                      open=[READ] if observation else [])
        if observation:
            detail['committee_record'] = dict(source_label=observation[0],
                reported_role=observation[1], disposition=observation[2])

    page = dict(identity=identity, scope=scope, explanation=note,
                source_access=Access.ARCHIVE if detail['open'] else Access.LINK,
                live_opened=False, individual_vote=None, personal_actions=actions,
                initiatives_added=len(actions))
    if len(path) == 1:
        return dict(page, open=[key])
    if len(path) == 2:
        return dict(page, **detail)
    if len(path) != 3 or path[2] not in detail['open']:
        raise ValueError('no verified excerpt')
    if case == 'A':
        page.update(health.navigate(view, owner, area, *path, entry=candidates[0], excerpt=excerpt))
        return page
    detail.pop('open')
    return dict(page, **detail, attribution='U.S. House Committee on the Judiciary',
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

    def test_admission_and_display(self):
        for stop in range(1,4):
            b = inspect_case('B', health.M, *('Evidence', ITEM, READ)[:stop])
            self.assertEqual((b['identity'],b['scope'],b['initiatives_added'],b['personal_actions']),
                             (Identity.NAMED, Scope.CONTEXT, 0, []))
            self.assertIsNone(b['individual_vote'])
            self.assertIn('Context only', b['explanation'])
            if stop > 1:
                self.assertEqual(b['committee_record']['disposition'], 'adopted-by-voice')
        a = inspect_case('A', health.F, 'Evidence', health.KEY, excerpt=None)
        self.assertEqual((a['identity'],a['scope'],a['source_access'],a['initiatives_added']),
                         (Identity.VERIFIED, Scope.PERSONAL, Access.LINK, 1))
        self.assertEqual(a['personal_actions'][0]['member_id'], health.F)
        self.assertEqual(a['personal_actions'][0]['role'], 'sponsor')
        self.assertEqual(a['open'], [])

    def test_actor_conflicts(self):
        peer = (health.M, *health.INDEX[1:])
        for options in [(), (peer,), ((None,*health.INDEX[1:]),), (health.INDEX,peer)]:
            with self.assertRaises(ValueError):
                inspect_case('A',health.F,'Evidence',candidates=options)
            b = inspect_case('B',health.M,'Evidence',ITEM,candidates=options)
            self.assertEqual(b['personal_actions'], [])
            self.assertIsNone(b['member_id'])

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
