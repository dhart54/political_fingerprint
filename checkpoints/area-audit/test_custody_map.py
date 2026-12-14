"""Two distinct immigration mechanisms. No ballot or stance comparison."""
from dataclasses import replace
import json
import unittest

import oversight
import second_episode as source
from member_first import Action, OWNERS, Trust, _admit_catalog
from test_finding_map import certificates

EDITION = 'synthetic-custody-v1'
SUPPORT, LIMIT, OUTSIDE = '202523', '2023225', '2024220'
PAIR = (SUPPORT, LIMIT)


def records():
    rows, review = source.reviewed()
    s, h = (rows[k] for k in PAIR)
    outside = oversight.verify(oversight.packet())
    source.check(source.pair(s, h, rows, review) == 'independent'
                 and s.stage == 'ES' and h.stage == 'EH'
                 and '212(a); and' in s.wording and 'is arrested for' in s.wording
                 and 'shall issue a detainer' in s.wording
                 and 'convicted of, who admits having committed' in h.wording
                 and 'is deportable' in h.wording and 'is arrested for' not in h.wording
                 and outside.digest() == oversight.REVIEW[1], 'scope')
    return {d.roll: d for d in (s, h, outside)}


def catalog():
    return {k: Action(k, d.episode, d.measure, d.kind, d.question, d.stage,
                      d.clerk, d.digest(), d.limitation) for k, d in records().items()}


def fixture(owner, keys=PAIR):
    return certificates(owner, keys, catalog(), EDITION)


def contrast(owner, selected, bindings, reviews, trust):
    if tuple(selected) != PAIR:
        return None
    packet = json.loads(_admit_catalog(catalog(), owner, EDITION, bindings, reviews, trust))
    if any(packet['variants'][k]['relevance'] != 'eligible' for k in PAIR):
        return None
    # The prison oversight provision is a public subject boundary only. Never an owner receipt.
    docs = records()
    evidence = []
    for k, label, role, reason in [
        (SUPPORT, 'S. 5', 'Detainer', 'An arrest for a listed offense can meet the offense condition. '
         'A listed inadmissibility ground must also apply.'),
        (LIMIT, 'H.R. 2494', 'Deportability', 'The separate proposal lists convictions and specified '
         'admissions. It does not list arrest alone. Clause (ii) also lists duty or status circumstances.')]:
        d = docs[k]
        congress = int(d.measure[:3])
        kind, number = ('s', 5) if k == SUPPORT else ('hr', 2494)
        row = dict(canonical_action_id=f'house:{congress}:1:{int(k[4:])}', congress=congress,
                   chamber='house', session=1, rollcall_number=int(k[4:]), vote_date=d.day,
                   measure_reference=dict(congress=congress, type=kind, number=number),
                   question=d.question, vote_type='passage', final_result=d.result,
                   action_label=label + ' · ' + role, source_url=d.clerk, bill_version=d.stage,
                   uncertainty_note=d.limitation)
        evidence.append(dict(row=row, reason=reason, role=role, qualification=k == LIMIT,
                             wording=d.wording, links=[
            (d.source, label + ' ' + d.locator), (d.disposition, 'Passage result'),
            (d.limitation_source, 'Floor text')]))
    return dict(topic='Immigration', claim='What can an arrest for assaulting an officer trigger?',
                exception='A detainer and a ground for deportability have different conditions.',
                limit='Neither House vote shows that anyone was detained or removed.',
                evidence=evidence, outside=docs[OUTSIDE].source)


class Custody(unittest.TestCase):
    def test_roles(self):
        for owner in OWNERS:
            item = contrast(owner, PAIR, *fixture(owner))
            self.assertEqual([v['role'] for v in item['evidence']], ['Detainer', 'Deportability'])
            self.assertEqual(item, contrast(owner, PAIR, *fixture(owner, PAIR+(OUTSIDE,))))
            self.assertNotIn(owner, json.dumps(item))
            for selection in [(SUPPORT,SUPPORT), PAIR[::-1], (SUPPORT,OUTSIDE),
                              (SUPPORT,'2023224'), (LIMIT,'2023223')]:
                self.assertIsNone(contrast(owner, selection, *fixture(owner)))

    def test_unknown(self):
        a, b = OWNERS
        x, y, t = fixture(a)
        u, v, other = fixture(b)
        mixed = Trust(t.bindings | other.bindings, t.reviews | other.reviews)
        self.assertIsNone(contrast(a, PAIR, [x[0], u[1]], [y[0], v[1]], mixed))
        self.assertIsNone(contrast(a, PAIR, *fixture(a, (SUPPORT,))))
        weak = replace(y[1], relevance='context')
        trust = Trust(t.bindings, t.reviews | {(a, EDITION, LIMIT): weak.pin()})
        self.assertIsNone(contrast(a, PAIR, x, [y[0], weak], trust))
        actions = catalog()
        for patch in [dict(stage='ENR'), dict(source=actions[SUPPORT].source),
                      dict(evidence=actions[OUTSIDE].evidence), dict(episode=actions[SUPPORT].episode)]:
            changed = actions | {LIMIT:replace(actions[LIMIT], **patch)}
            self.assertIsNone(contrast(a, PAIR, *certificates(a, PAIR, changed, EDITION)))


if __name__ == '__main__':
    print(json.dumps([contrast(o, PAIR, *fixture(o, keys))
                      for o, keys in [(OWNERS[0], PAIR), (OWNERS[1], (SUPPORT,))]]))
