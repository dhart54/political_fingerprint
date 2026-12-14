"""Analyst-only. From checkpoints/role-inventory with backend dependencies:
python -B test_transport_shadow.py F000477
python -B -m unittest test_transport_shadow
No member projections. No profile, ranking, issue mapping or compiler writes.
"""
import importlib.util
import json
from pathlib import Path
import sys
import unittest

import test_transport_episode as episode

ROOT = Path(__file__).resolve().parents[2]
ROUTE = 'docs/editorial/shared_candidates/house_119_infrastructure_batch154_20260916/generated'
CONTROL = 'house:119:1:232'
F, M = episode.F, episode.M


def baseline():
    # Use the existing adapter directly without importing profile pipelines.
    spec = importlib.util.spec_from_file_location(
        'shared_corpus', ROOT/'backend/app/semantic_ir/shared_corpus.py')
    corpus = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(corpus)
    core, mapping = map(json.loads, episode.index.editions()[154])
    episode.index.labels(mapping, episode.DOMAIN)
    view = corpus.adapt_to_semantic_ir_input(ROOT, core, mapping, [])
    control, = (a for a in core['actions'] if a['action_id'] == CONTROL)
    source, = control['action_outcome_source_identities']
    return view, dict(action=CONTROL, date=control['action_date'], question=control['exact_question'],
                      stage=control['legislative_stage'], source=source)


def lookup(view, owner, rows, *, shadow=False, domain=episode.DOMAIN):
    """Same inputs on both paths. Only the side lookup changes. None means unavailable.
    An empty list cannot certify an empty history against a nonempty frozen archive.
    """
    if owner not in (F, M) or domain != episode.DOMAIN or view['members']:
        raise ValueError('unexpected owner, domain or projections')
    actions = view['shared_semantics']['actions']
    if not actions or any(a['eligibility']['domain'] != domain or
                          not a['action_id'].startswith('house:119:') for a in actions):
        raise ValueError('wrong issue or action lane')
    result = dict(issue=domain, owner=owner, house_questions=len(actions),
                  house_order=[a['action_id'] for a in actions], history_complete=None,
                  committee_route='not_indexed', offers=None)
    if not shadow:
        return result
    if rows is None:
        return dict(result, committee_route='unavailable')
    # Validate all rows, including nonmatching ones, before inferring an empty slice.
    rows = list(rows)
    hits = episode.query(owner, episode.BILL, rows,
                         [episode.docket.PERSON] if owner == F else [])['offers']
    inventory = {tuple(r['key']) for r in episode.retained()}
    complete_slice = {tuple(r['key']) for r in rows} == inventory
    state = ('matches' if hits else 'empty_in_retained_slice') if complete_slice else 'partial'
    return dict(result, committee_route=state, offers=hits)


def compare(view, owner, rows):
    frozen = tuple(rows) if rows is not None else None
    old = lookup(view, owner, frozen)
    new = lookup(view, owner, frozen, shadow=True)
    if old['house_order'] != new['house_order']:
        raise ValueError('changed House path')
    # Compare typed keys, never amendment suffixes or committee recording numbers.
    formerly = {('house', key) for key in old['house_order']}
    additional = None if new['offers'] is None else len({
        ('committee', *row['key']) for row in new['offers']} - formerly)
    return dict(route=ROUTE, manifest=episode.index.MANIFEST, owner=owner,
                issue=episode.DOMAIN, old_route=old['committee_route'],
                shadow_route=new['committee_route'], house_questions=new['house_questions'],
                distinct_parents=None if additional is None else len({r['key'][3] for r in new['offers']}),
                newly_retrievable_offers=additional, history_complete=None,
                new_interactions=None, offers=new['offers'])


class Shadow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.view, cls.control = baseline()
        cls.rows = episode.retained()

    def test_delivery(self):
        prior = json.dumps(self.view)
        before = lookup(self.view, F, self.rows)
        self.assertIsNone(before['offers'])
        self.assertEqual(len(set(before['house_order'])), 70)
        q = compare(self.view, F, self.rows*2)
        self.assertEqual((q['newly_retrievable_offers'], q['distinct_parents']), (5, 1))
        self.assertEqual([r['key'] for r in q['offers']], [r['key'] for r in self.rows])
        self.assertIsNone(q['new_interactions'])
        self.assertEqual(json.dumps(self.view), prior)
        self.assertEqual(lookup(self.view, F, self.rows), before)

    def test_control(self):
        c = self.control
        self.assertEqual((c['date'], c['stage'], c['question'], c['source']['source_id']),
                         ('2025-09-03','amendment','On Agreeing to the Amendment','clerk:119:1:232'))
        for owner in F, M:
            for on in False, True:
                result = lookup(self.view, owner, self.rows, shadow=on)
                self.assertEqual(result['house_order'].count(CONTROL), 1)
                self.assertEqual(result['house_questions'], 70)

    def test_history(self):
        for owner, rows, status, found in (
            (M, self.rows, 'empty_in_retained_slice', 0),
            (M, self.rows[:2], 'partial', 0), (F, [], 'partial', 0),
            (F, self.rows[1:], 'partial', 4), (F, None, 'unavailable', None)):
            q = compare(self.view, owner, rows)
            self.assertEqual((q['shadow_route'], q['newly_retrievable_offers']), (status, found))
            self.assertIsNone(q['history_complete'])
            if owner == M:
                self.assertNotIn(F, json.dumps(q))
                self.assertNotIn(episode.BILL, json.dumps(q))

    def test_refusal(self):
        with self.assertRaises(ValueError):
            compare(self.view, M, [dict(self.rows[0], actor=M)])
        with self.assertRaises(ValueError):
            lookup(self.view, F, self.rows, shadow=True, domain='HEALTH_SOCIAL')
        with self.assertRaises(ValueError):
            compare(self.view, 'Foushee', self.rows)


if __name__ == '__main__':
    who, = sys.argv[1:]
    base, control = baseline()
    print(json.dumps(dict(control=control, comparison=compare(base, who, episode.retained())),
                     sort_keys=True, indent=2))
