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


# Public GPO text spans as archived. Hashes cover each UTF-8 span, not the HTML file.
PACKAGE = 'BILLS-119hr7733ih'
READ = 'Read archived introduction'
HEADER = '[Congressional Bills 119th Congress] [From the U.S. Government Publishing Office] [H.R. 7733 Introduced in House (IH)]'
INTRO = 'February 26, 2026 Mrs. Foushee (for herself, Ms. Ansari, Ms. Kamlager-Dove, Mr. Johnson of Georgia, Ms. Norton, Mrs. McIver, Mr. Veasey, Mr. Evans of Pennsylvania, Ms. Randall, Ms. Lee of Pennsylvania, and Mr. Goldman of New York) introduced the following bill; which was referred to the Committee on the Judiciary'


def source(owner, detail, excerpt, heading=HEADER):
    obs = json.loads(health.inv.pinned(ROOT/'checkpoints/role-controls/observations.json', OBS))[KEY]
    if (owner != F or detail != evidence(owner, INDEX)[1] or obs['document'] != 'IH'
            or detail['original'] != obs['sources']['print_url']):
        raise ValueError('wrong source or actor')
    data = dict(edition=PACKAGE, original=detail['original'], locator=detail['locator'],
                attribution='U.S. Government Publishing Office, GovInfo', live_opened=False)
    for name, text in [('print', heading), ('introduced', excerpt)]:
        if not isinstance(text, str) or hashlib.sha256(text.encode()).hexdigest() != obs['span_sha256'][name]:
            return dict(data, access='Link only. Verified offline excerpt unavailable.')
    return dict(data, access='Offline excerpt', heading=heading, excerpt=excerpt,
                excerpt_sha256=obs['span_sha256']['introduced'], heading_sha256=obs['span_sha256']['print'])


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


def navigate(view, owner, area, *path, entry=INDEX, excerpt=INTRO):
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
    if path[:2] != ('Evidence', KEY) or not detail:
        raise ValueError('unavailable detail')
    page = source(owner, detail, excerpt)
    available = 'excerpt' in page
    if len(path) == 2:
        return dict(detail, source_access=page['access'], open=[READ] if available else [])
    if path[2:] != (READ,) or not available:
        raise ValueError('unavailable source')
    return page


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

    def test_local_selection(self):
        from unittest.mock import patch
        args = (self.view, F, 'Health', 'Evidence', KEY)
        with patch('socket.socket', side_effect=AssertionError('network')):
            card = navigate(*args)
            self.assertEqual(card['open'], [READ])
            self.assertNotIn('excerpt', card)
            page = navigate(*args, READ)
        self.assertFalse(page['live_opened'])
        self.assertEqual(page['original'], INDEX[-1])
        self.assertEqual(page['edition'], 'BILLS-119hr7733ih')
        self.assertEqual(hashlib.sha256(page['excerpt'].encode()).hexdigest(),
                         'c14d36ce3bfd23f1331fcec73268446e13b39da1e4adae0b7c682b8789280a04')
        for bad in (None, '', INTRO.replace('Mrs. Foushee', 'Ms. Ansari'), INTRO+' '):
            fallback = navigate(*args, excerpt=bad)
            self.assertEqual(fallback['open'], [])
            self.assertTrue(fallback['source_access'].startswith('Link only'))
            self.assertEqual(fallback['original'], INDEX[-1])
            with self.assertRaises(ValueError):
                navigate(*args, READ, excerpt=bad)

    def test_source_identity(self):
        detail = evidence(F, INDEX)[1]
        for change in [dict(stage='Enrolled'), dict(actor=M), dict(role='cosponsor'),
                       dict(original=INDEX[-1].replace('ih', 'eh')), dict(party='unverified')]:
            with self.assertRaises(ValueError):
                source(F, dict(detail, **change), INTRO)
        self.assertNotIn('excerpt', source(F, detail, INTRO, HEADER.replace('IH','EH')))
        with self.assertRaises(ValueError):
            navigate(self.view, M, 'Health', 'Evidence', KEY, READ)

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
