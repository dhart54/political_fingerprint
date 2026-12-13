"""Explicit offline experiment. No selector imports this module."""
import json
from app.editorial_presentations import selector
from house_index import QUESTIONS, reconcile
from member_first import OWNERS, Binding, Review, Trust, admit, catalog, encode

EDITION = 'fixture-shadow-v1'
ISSUE = 'JUSTICE_PUBLIC_SAFETY'
BALLOTS = {key: q.congress for key, q in QUESTIONS.items()}
ROLES = {'mock-sponsor', 'mock-voice', 'mock-offer', 'mock-cosign'}


def identity(owner, congress):
    return dict(member_id=owner, issue_id=ISSUE, congress=congress,
                artifact_id=f'{EDITION}/{owner}/{congress}')


def projection(owner, congress, keys, actions):
    """Minimal inputs for the actual selector's receipt consistency check."""
    subject = identity(owner, congress)
    artifact = dict(artifact_identity=subject, evidence_metadata=dict(
        coverage=dict(eligible_substantive_actions=len(keys)),
        action_accounting=dict(behavioral_proposition_action_ids=[],
                               non_proposition_reasons=[dict(action_id=k) for k in keys])),
        compiled_semantic_meaning=dict(presentation_boundaries=[
            dict(boundary_type='reviewed_evidence_coverage', action_ids=keys)]))
    receipts = [dict(canonical_action_id=k, member_id=owner, issue_id=ISSUE,
                     congress_scope=[congress], published_artifact_identity=subject['artifact_id'],
                     interpretation_status='interpreted', vote_sources=[actions[k].source],
                     action_meaning_sources=[actions[k].evidence]) for k in keys]
    return artifact, {}, dict(exact_action_receipts=receipts, total_recorded_actions=len(keys),
                              procedural_context_actions=0)


def synthetic(owner, scope):
    if owner not in OWNERS or not scope.keys() <= BALLOTS.keys() | ROLES:
        raise ValueError('synthetic partition required')
    actions = catalog()
    bindings, reviews, stages = [], [], {}
    for key, relevance in scope.items():
        a = actions[key]
        stages[key] = a.stage
        b = Binding(owner, EDITION, key, a.pin(), 'synthetic/'+owner+'/'+key)
        bindings.append(b)
        if relevance:
            reviews.append(Review(key, b.pin(), a.question, relevance, a.limit))
    # Simulate frozen external expectations before perturbing any input.
    trust = Trust(*({(owner, EDITION, x.key): x.pin() for x in rows}
                    for rows in (bindings, reviews)))
    batches = {}
    for congress in sorted(set(BALLOTS.values())):
        keys = sorted(k for k in scope if BALLOTS.get(k) == congress)
        if keys:
            batches[congress] = projection(owner, congress, keys, actions)
    return dict(batches=batches, stages=stages, bindings=bindings, reviews=reviews, trust=trust)


def baseline(owner, partitions):
    """Run the unchanged public selector with inactive envelopes, never activation data."""
    rows = [dict(member_bioguide_id=k, publicly_active=False, artifact_payload=batch[0])
            for k, part in partitions.items() for batch in part['batches'].values()]
    return selector.select_public_presentations(rows, legislator_id=owner,
        member_bioguide_id=owner, scope='119', review_states=[])


def shadow(owner, partitions, *, index_pins=None):
    data = partitions[owner]
    actions = catalog()
    stages = data['stages']
    if owner not in OWNERS or not stages.keys() <= actions.keys():
        raise ValueError('outside synthetic scope')
    before = {k:'separate role record' if k in ROLES else 'missing projection' for k in stages}
    holds = {}
    for congress, batch in data['batches'].items():
        artifact, display, state = batch
        keys = {k for k in stages if BALLOTS.get(k) == congress}
        if (not keys or artifact['artifact_identity'] != identity(owner, congress)
                or not selector._receipt_projections_agree(artifact, display, state)
                or set(selector._reviewed_action_ids(artifact)) != keys
                or {r['canonical_action_id'] for r in state['exact_action_receipts']} != keys):
            raise ValueError('invalid selector projection')
        for receipt in state['exact_action_receipts']:
            k = receipt['canonical_action_id']
            a = actions[k]
            before[k] = 'receipt consistent'
            if (reconcile(a, receipt, EDITION, index_pins or {}) is None
                    or receipt['action_meaning_sources'] != [a.evidence]
                    or receipt['congress_scope'] != [congress]):
                holds[k] = 'source mismatch'
    for k, stage in stages.items():
        if stage != actions[k].stage:
            holds[k] = 'stage mismatch'
        elif before[k] == 'missing projection':
            holds[k] = 'missing projection'
    allowed = stages.keys() - holds.keys()
    packet = json.loads(admit(owner, EDITION,
        [b for b in data['bindings'] if b.key in allowed],
        [r for r in data['reviews'] if r.key in allowed], data['trust']))
    trace = {}
    for k in stages:
        v = packet['variants'][k]
        reason = holds.get(k)
        if not reason:
            if v['available'] != 'verified':
                reason = 'owner binding unknown'
            elif v['relevance'] == 'unknown':
                reason = 'direct review unverified'
            elif k == 'mock-voice':
                reason = 'procedure only'
            elif v['relevance'] in ('context only', 'known irrelevant'):
                reason = v['relevance']
            else:
                reason = 'direct review verified'
        trace[k] = dict(before=before[k], after=reason)
    # Families are the admission units. Preserve all versions without choosing a winner.
    for group in packet['groups']:
        if len(group['variants']) > 1:
            for k in group['variants']:
                trace[k]['after'] = 'one recurring group'
    return encode(dict(trace=trace, packet=packet))


def replay():
    a, b = OWNERS
    mine = synthetic(a, {'2023236':'direct', '202532':'direct', '202533':'context',
                         'mock-sponsor':'direct', 'mock-voice':'direct', 'mock-offer':'direct'})
    peer = synthetic(b, {'202532':'direct'})
    alone = shadow(a, {a:mine})
    together = shadow(a, {a:mine, b:peer})
    changed = shadow(a, {b:synthetic(b, {'mock-cosign':'direct'}), a:mine})
    if alone != together or alone != changed:
        raise ValueError('peer interference')
    return dict(peer_invariant=True, trace=json.loads(alone)['trace'])


if __name__ == '__main__':
    print(json.dumps(replay(), indent=2))
