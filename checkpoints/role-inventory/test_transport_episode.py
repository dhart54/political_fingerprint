"""Offline, source-only lookup from checkpoints/role-inventory.
python -B test_transport_episode.py F000477 119hr8870
python -B -m unittest test_transport_episode test_transport_offers
"""
from collections import Counter
from pathlib import Path
import json
import sys
import unittest

import test_cross_area_count as index
import test_transport_offers as docket

BASE = '89f219ca4aac47a10c25f8457cafd783be535104'
SOURCE = 'ff6bbbd105ee717a7f190a1a6aaf6ba5f84652ea97f252bc9b440c67661301b6'
SEED = '0be38fa67cd00168fee8004af54c5f244eedd98160845a1cdd41835b3414bab8'
DOMAIN = 'INFRASTRUCTURE_TECH_TRANSPORT'
F, M = 'F000477', 'M001184'
BILL = '119hr8870'


def frame():
    """Reconcile the seed and cumulative batch manifest without reading projections."""
    path = index.ROOT/'house_119_infrastructure_20260916/inventory_reconciliation.json'
    seed = json.loads(index.inv.pinned(path, SEED))
    editions = index.editions()  # pins every core and issue mapping
    prior = set()
    episodes = set()
    for core, mapping in editions.values():
        rows = json.loads(core)['actions']
        links = index.labels(json.loads(mapping), DOMAIN)
        keys = {r['action_id'] for r in rows}
        if not (prior <= keys == links.keys() and len(keys) == len(rows)):
            raise ValueError('not a cumulative House inventory')
        for r in rows:
            if (r['chamber'] != 'house' or r['congress'] != 119 or not r['roll']
                    or r['action_id'] != f"house:119:{r['session']}:{r['roll']}"):
                raise ValueError('unexpected action type')
        episodes.update(link['episode_id'] for link in links.values())
        prior = keys
    return dict(domain=DOMAIN, edition='2026-09-16', seed_discovery=seed['current_discovery_count'],
                batch_manifest=index.MANIFEST, batches=len(editions), house_questions=len(prior),
                explicit_parent_links=sorted(episodes & {'house:119:hr8870','episode:hr8870:119'}),
                comparable_committee_ledger=False)


def retained():
    index.inv.pinned(Path(docket.__file__), SOURCE)
    return docket.union(docket.archive())


def query(owner, episode, rows, identities):
    """Each input must match a retained offer, including its disposition and text pin.
    Episode here groups a parent measure. Meeting and substitute remain in each key.
    """
    if owner not in (F, M) or episode != BILL:
        raise ValueError('outside frozen scope')
    known = {tuple(r['key']): r for r in retained()}
    source = {r['n']: r['bullet'] for r in docket.archive()}
    selected = {}
    for r in rows:
        key = tuple(r['key'])
        if known.get(key) != r:
            raise ValueError('conflicting offer')
        if (r['actor'], key[3]) != (owner, episode):
            continue
        if list(identities) != [docket.PERSON]:
            raise ValueError('identity unverified or ambiguous')
        selected[key] = dict(r, retained_at=BASE, prior_issue_novelty=None,
                             committee_record=101 if '(RC#101)' in source[key[6]] else None)
    offers = sorted(selected.values(), key=lambda r: r['listing_order'])
    return dict(owner=owner, parent=episode, offers=offers, distinct_parent_episodes=int(bool(offers)),
                dispositions=dict(Counter(r['disposition'] for r in offers)),
                retrieved=dict(committee_offers=len(offers), house_rolls=0, sponsorships=0),
                scope='retained committee offers only', coverage_complete=None,
                new_vs_issue_inventory=None, implementation=None)


class Episode(unittest.TestCase):
    def test_frames(self):
        f = frame()
        self.assertEqual((f['seed_discovery'], f['batches'], f['house_questions']), (676,137,70))
        self.assertEqual(f['explicit_parent_links'], [])
        self.assertFalse(f['comparable_committee_ledger'])

    def test_lookup(self):
        rows = retained()
        q = query(F, BILL, rows, [docket.PERSON])
        self.assertEqual(q, query(F, BILL, rows[::-1]+rows, [docket.PERSON]))
        self.assertEqual(q['retrieved'], dict(committee_offers=5, house_rolls=0, sponsorships=0))
        self.assertEqual(q['distinct_parent_episodes'], 1)
        self.assertEqual(q['dispositions'], dict(voice_not_agreed=3, withdrawn=1, recorded_not_agreed=1))
        self.assertEqual([(r['key'][6], r['committee_record']) for r in q['offers']],
                         [('064',None),('065',None),('063',None),('061',101),('066',None)])
        self.assertIsNone(q['new_vs_issue_inventory'])
        peer = query(M, BILL, rows, [])
        self.assertEqual(peer['offers'], [])
        self.assertIsNone(peer['coverage_complete'])
        self.assertNotIn(F, json.dumps(peer))

    def test_reject(self):
        rows = retained()
        for ids in ([], ['Foushee'], [docket.PERSON, (M,*docket.PERSON[1:])]):
            with self.assertRaises(ValueError):
                query(F, BILL, rows, ids)
        with self.assertRaises(ValueError):
            query(F, '119hr8871', rows, [docket.PERSON])
        for change in (dict(actor=M), dict(disposition='voice_not_agreed'), dict(role='sponsor'),
                       dict(document=rows[0]['document']), dict(key=rows[1]['key']),
                       dict(meeting_date='2026-05-27')):
            with self.assertRaises(ValueError):
                query(F, BILL, rows+[dict(rows[3], **change)], [docket.PERSON])


if __name__ == '__main__':
    owner, episode = sys.argv[1:]
    result = query(owner, episode, retained(), [docket.PERSON] if owner == F else [])
    print(json.dumps(dict(inventory=frame(), result=result), sort_keys=True, indent=2))
