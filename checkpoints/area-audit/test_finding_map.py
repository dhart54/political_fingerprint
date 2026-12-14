"""Test-only projection from an existing public comparison. No member ballots."""
from dataclasses import replace
import json
import unittest

import assistance as src
from member_first import (Action, Binding, Review, Trust, OWNERS, _admit_catalog,
                          checked, encode)

EDITION = 'synthetic-assistance-v1'
LEFT, STUDY, RIGHT = src.A, src.B, src.C
PAIR = (LEFT, RIGHT)


def reviewed():
    proof = src.packet()
    src.compare(proof)
    decisions = src.decisions(proof)
    return {key: Action(key, d.episode, d.measure, 'amendment decision', d.question,
                        d.stage, d.clerk, d.digest(), d.limitation)
            for key, d in decisions.items()}


def fixture(owner, keys=PAIR):
    return certificates(owner, keys, reviewed(), EDITION)


def certificates(owner, keys, actions, edition):
    bindings = [Binding(owner, edition, k, actions[k].pin(), 'fixture-' + owner + k) for k in keys]
    reviews = [Review(b.key, b.pin(), actions[b.key].question, 'direct', actions[b.key].limit)
               for b in bindings]
    return bindings, reviews, Trust({(owner, edition, b.key): b.pin() for b in bindings},
                                    {(owner, edition, r.key): r.pin() for r in reviews})


def finding(owner, edition, selected, bindings, reviews, trust):
    """No peer partition, prose, role or caller-provided URLs accepted as proof."""
    if set(selected) != set(PAIR):
        return None
    admitted = json.loads(_admit_catalog(reviewed(), owner, edition, bindings, reviews, trust))
    if any(admitted['variants'][key]['relevance'] != 'eligible' for key in PAIR):
        return None
    p = src.packet()
    ds = src.decisions(p)
    if len({ds[key].episode for key in PAIR}) != 2:
        return None
    # Verify the operative reach instead of using a topical label or shared outcome.
    a, c = ds[LEFT], ds[RIGHT]
    auth, supp = p['authorization'], p['supplemental']
    name = 'Ukraine Security Assistance Initiative'
    if not ('no Federal funds may be made available to provide security assistance to Ukraine' in a.wording
            and name.upper() in auth['extension']['text'] and 'Section 1250' in auth['extension']['text']
            and 'SEC. 1250. ' + name.upper() in auth['origin']['text']
            and 'security forces of the Government of Ukraine' in auth['origin']['text']
            and c.wording == 'Each dollar amount in this Act is hereby reduced to $0.'
            and '$13,772,460,000, to remain available until September 30, 2025, shall be for the ' + name
            in supp['account']['text'] and 'section 8148' in supp['account']['text']
            and 'Sec. 8148.' in supp['terms']['text']
            and 'national security forces of Ukraine' in supp['terms']['text']):
        return None
    text = checked('ASSISTANCE.md', '8ff6bca002fe0b92c38fe860efa45b13fe8f523266930bc41ae5c5f6eda5142b').decode()
    claim, first, second, _, exception, limit = next(
        line for line in text.splitlines() if line.startswith('Both proposals')).split('. ', 5)
    evidence = []
    for d, reason, refs in [(a, first, [auth['extension'], auth['origin']]),
                            (c, second, [supp['account'], supp['terms']])]:
        session = int(d.day[:4]) - 2022
        roll = int(d.roll[4:])
        number = int(d.measure[5:])
        row = dict(canonical_action_id=f'house:118:{session}:{roll}', congress=118,
                   chamber='house', session=session, rollcall_number=roll, vote_date=d.day,
                   measure_reference=dict(congress=118, type='hr', number=number),
                   question=d.question, vote_type='amendment', final_result=d.result.capitalize() + ' in Committee of the Whole',
                   action_label=f'H.R. {number} · {d.locator}', source_url=d.clerk,
                   plain_english_summary=d.wording, uncertainty_note=d.limitation)
        evidence.append(dict(row=row, reason=reason+'.', offer=d.source,
                             question=p[d.roll]['question']['url'], result=d.disposition,
                             basis=[ref['url'] for ref in refs]))
    return dict(claim=claim+'.', exception=exception+'.', limit=limit, evidence=evidence)


class MapTest(unittest.TestCase):
    def test_independent(self):
        for owner, peer in (OWNERS, OWNERS[::-1]):
            b, r, t = fixture(owner)
            expected = finding(owner, EDITION, PAIR, b, r, t)
            self.assertEqual(len(expected['evidence']), 2)
            for scope in [(), (STUDY,), PAIR]:
                _, _, other = fixture(peer, scope)
                both = Trust(t.bindings | other.bindings, t.reviews | other.reviews)
                self.assertEqual(finding(owner, EDITION, PAIR*2, b+b, r+r, both), expected)
            self.assertIsNone(finding(owner, EDITION, PAIR, *fixture(peer)))
            self.assertNotIn(owner, encode(expected).decode())

    def test_withhold(self):
        owner = OWNERS[0]
        b, r, t = fixture(owner)
        for keys in [(LEFT,), (LEFT,LEFT), (STUDY, RIGHT), PAIR + (STUDY,)]:
            self.assertIsNone(finding(owner, EDITION, keys, *fixture(owner, keys)))
        for bindings, reviews in [(b[:1],r), (b,r[:1]), (b,r+[replace(r[0], relevance='context')]),
                                   ([replace(b[0],edition='old'),b[1]],r)]:
            self.assertIsNone(finding(owner, EDITION, PAIR, bindings, reviews, t))
        for patch in [dict(stage='passage'), dict(source=reviewed()[RIGHT].source), dict(limit=''), dict(role='sponsor')]:
            wrong = replace(reviewed()[LEFT], **patch)
            bad = replace(b[0], action_pin=wrong.pin())
            bad_review = replace(r[0], binding_pin=bad.pin(), limitation=wrong.limit)
            slot = (owner, EDITION, LEFT)
            # Even a self-consistent certificate for another action version must fail.
            stale = Trust(t.bindings | {slot: bad.pin()}, t.reviews | {slot: bad_review.pin()})
            self.assertIsNone(finding(owner, EDITION, PAIR, [bad, b[1]], [bad_review, r[1]], stale))

    def test_peer_cannot_supply_second_action(self):
        a, b = OWNERS
        x, y, t = fixture(a)
        u, v, other = fixture(b)
        shared = Trust(t.bindings | other.bindings, t.reviews | other.reviews)
        self.assertIsNone(finding(a, EDITION, PAIR, [x[0],u[1]], [y[0],v[1]], shared))
        self.assertIsNone(finding(a, EDITION, PAIR, x, [y[0],v[1]], shared))
        self.assertIsNone(finding(a, 'other-edition', PAIR, x, y, shared))
        self.assertEqual(finding(a, EDITION, PAIR, x, y, shared),
                         finding(b, EDITION, PAIR[::-1], u, v, shared))


if __name__ == '__main__':
    print(json.dumps([finding(o, EDITION, PAIR, *fixture(o, keys))
                      for o, keys in [(OWNERS[0], PAIR), (OWNERS[1], (RIGHT,))]]))
