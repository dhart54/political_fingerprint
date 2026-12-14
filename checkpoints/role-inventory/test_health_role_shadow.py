"""Private analyst route. Run python -B test_health_role_shadow.py F000477 Health
then append Evidence and finally the returned document key. No profile projection.
"""
import hashlib
from pathlib import Path
import importlib.util
import json
import sys
import unittest

import test_health_coverage as health


ROOT = Path(__file__).resolve().parents[2]
F, M = 'F000477', 'M001184'
DOMAIN = 'HEALTH_SOCIAL'
KEY = '119hr7733'
# Previously independently attested public sponsor tuple from later member index.
# This is a replay of that observation, not raw index validation or a Sept snapshot.
INDEX = (F, KEY, '2026-02-26', 'IH', 'sponsor',
         'https://www.govinfo.gov/content/pkg/BILLS-119hr7733ih/html/BILLS-119hr7733ih.htm')
PIN = 'e7a70b37616134d1ad3d7334c27e6e2899b490153e50f1a3882e5d5520ab0308'
OBS = 'c606ca9debbe43fecc076b8338050ba0a6e0a59ba2cf8cf2399369e2fe20e4ca'


def baseline():
    p = ROOT/'docs/editorial/shared_candidates/house_119_health_20260916/generated'
    core, mapping = [json.loads(health.inv.pinned(p/('shared_'+name+'.json'), pin))
                     for name, pin in [('action_core', health.CORE), ('issue_mapping', health.MAP)]]
    spec = importlib.util.spec_from_file_location(
        'shared_corpus', ROOT/'backend/app/semantic_ir/shared_corpus.py')
    corpus = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(corpus)
    return corpus.adapt_to_semantic_ir_input(ROOT, core, mapping, [])


def evidence(owner, entry):
    if owner not in (F, M):
        raise ValueError('unknown owner')
    if entry is None:
        return 'index unavailable', None
    if entry == ():
        return 'empty extract, coverage unknown', None
    if hashlib.sha256(json.dumps(entry, separators=(',', ':')).encode()).hexdigest() != PIN:
        return 'uncorroborated identity or stage', None
    actor, bill, day, stage, role, url = entry
    if actor != owner:
        return 'no match in retained sample', None
    row, = (x for x in health.inv.controls() if x['measure'] == bill)
    obs = json.loads(health.inv.pinned(ROOT/'checkpoints/role-controls/observations.json', OBS))[bill]
    if (row['day'], row['stage'], row['evidence'][0]['url'], obs['document'],
        obs['sources']['print_url'], obs['field'], obs['role_label']) != (
            day, stage, url, stage, url, 'Sponsors', 'Valerie P. Foushee (NC)'):
        return 'conflicting source', None
    return 'matched', dict(measure='H.R. 7733 (119th Congress)', actor=actor, role=role,
        date=day, stage='Introduced in House', original=url, locator='Introduction, opening paragraph',
        metadata=obs['sources']['metadata_url'], field=obs['field'],
        provenance='Later member index confirmation and introduced print',
        limit='This entry establishes introduction only. Individual voting and later outcomes require separate evidence.')


def order_for(view, owner):
    rows = view['shared_semantics']['actions']
    if owner not in (F, M) or view['members'] or not rows or any(
            r['eligibility']['domain'] != DOMAIN for r in rows):
        raise ValueError('outside frozen Health sample')
    return tuple(r['action_id'] for r in rows)


def navigate(view, owner, area, *path, entry=INDEX):
    if area != 'Health':
        raise ValueError('outside scope')
    base = order_for(view, owner)
    page = dict(area=area, owner=owner, house_questions=len(base),
                edition='House candidates 2026-09-16', open=['Evidence'])
    if not path:
        return page
    if path[0] != 'Evidence':
        raise ValueError('unknown route')
    status, detail = evidence(owner, entry)
    page.update(sample=status, history_complete=None, open=[KEY] if detail else [])
    if len(path) == 1:
        return page
    if path != ('Evidence', KEY) or not detail:
        raise ValueError('unavailable detail')
    return detail


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.view = baseline()

    def test_unchanged(self):
        before = json.dumps(self.view)
        order = order_for(self.view, F)
        self.assertEqual(len(set(order)), 115)
        self.assertEqual(navigate(self.view, F, 'Health')['open'], ['Evidence'])
        self.assertEqual(navigate(self.view, F, 'Health','Evidence')['open'], [KEY])
        d = navigate(self.view, F, 'Health','Evidence',KEY)
        self.assertEqual((d['actor'], d['role'], d['date'], d['original']), (F,'sponsor',INDEX[2],INDEX[5]))
        self.assertEqual(json.dumps(self.view), before)
        self.assertEqual(order_for(self.view, M), order)

    def test_peer(self):
        result = navigate(self.view, M, 'Health','Evidence')
        self.assertEqual(result['open'], [])
        self.assertNotIn(F, json.dumps(result))
        with self.assertRaises(ValueError):
            navigate(self.view, M, 'Health','Evidence',KEY)
        with self.assertRaises(ValueError):
            navigate(self.view, F, 'Justice','Evidence',KEY)

    def test_hold(self):
        for i, bad in enumerate(['Foushee','119hr6789','2026-02-27','EH','cosponsor',INDEX[-1]+'x']):
            altered = INDEX[:i]+(bad,)+INDEX[i+1:]
            with self.assertRaises(ValueError):
                navigate(self.view, F, 'Health','Evidence',KEY,entry=altered)
        self.assertEqual(evidence(M, (M,)+INDEX[1:])[1], None)
        for entry, expected in [(None,'index unavailable'), ((),'empty extract, coverage unknown')]:
            page = navigate(self.view, F, 'Health','Evidence',entry=entry)
            self.assertEqual((page['sample'],page['open'],page['history_complete']), (expected,[],None))


if __name__ == '__main__':
    print(json.dumps(navigate(baseline(), *sys.argv[1:]), indent=2))
