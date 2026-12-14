"""Offline test only, from checkpoints/role-inventory. No selection changes.
python -B -m unittest test_relevance_counter
python -B test_relevance_counter.py

Freeze after the earlier A/B exercise (b08e37f09f3dea1fbcfeaf71d491772917313028).
Test whether a role alone can displace a substantive explanation. No winner
is required. The role question and statutory question are different predicates,
not two factors to weight. "Only" means sole sufficient record in supplied set.
Do not infer a person's impact on a law from roles elsewhere. Role-only evidence
remains available as history. Duplicated source rows are not additional acts.

Development: A offer 063, sponsor 7733, shared oversight law. B's two
authorization proposals test grouping, with docket 115787 testing identity.
Reserve the previously reviewed Health renewal law from rule tuning. Apply
the same rule to that law alongside the weak introduction, then duplicate it.
Sources are independently frozen records, not complete comparable inventories.
"""
from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import permutations
from pathlib import Path
import json
import sys
import unittest
import test_blind_relevance as base

PROTOCOL = (
    'Unit: independently identified action, grouped by policy mechanism before selection.',
    'Personal proposal: exact owner, role, proposal stage, material operation and limitation.',
    'Enacted consequence: exact enacted provision, material operation and limitation.',
    'A personal role on a different instrument cannot qualify an enacted claim.',
    'Report no match or multiple families without breaking ties. Never prefer novelty.',
    'Controls: duplicates, permutations, removal of the strong offer, added weak sponsor, '
    'name-only docket and role transfer. Hold out the Health law plus weak sponsor.',
)


@dataclass(frozen=True)
class Item:
    key: str
    family: str
    stage: str
    owner: str | None
    role: str | None
    operation: str | None
    limit: str | None


def evaluate(owner, rows, registry):
    """Accept only full matches to independently replayed dependencies."""
    if owner not in ('A','B'):
        raise ValueError('unknown scope')
    unique = {}
    for r in rows:
        if registry.get(r.key) != r:
            raise ValueError('unbound or conflicting record')
        unique[r.key] = r
    groups = {}
    excluded = {}
    for key,r in sorted(unique.items()):
        if r.owner is not None and r.owner != owner:
            excluded[key]='other owner'
        elif not r.operation or not r.limit:
            excluded[key]='role history only' if r.owner else 'insufficient scope'
        elif r.stage=='law':
            groups.setdefault(('enacted',r.family),[]).append(key)
        elif r.owner==owner and (r.stage,r.role) in {
            ('ANS','offered'),('IH','sponsor'),('IH','original cosponsor')}:
            groups.setdefault(('proposal',r.family),[]).append(key)
        else:
            excluded[key]='no independent role binding'
    result={}
    for task in ('enacted','proposal'):
        matches={family:ids for (kind,family),ids in groups.items() if kind==task}
        result[task]=dict(families=matches, sole=next(iter(matches)) if len(matches)==1 else None)
    return dict(distinct_records=len(unique), excluded=excluded, **result)


RULE_PIN = '0e2adfdadb88ecbd5a2093434e59ead9ea3077155d8f84dd13e1624a91ccedbf'


def freeze():
    rules=Path(__file__).read_bytes().split(b'PROTOCOL = ',1)[1].split(b'RULE_PIN = ',1)[0].rstrip()
    base.inv.check(sha256(rules).hexdigest()==RULE_PIN, 'changed protocol')
    base.inv.pinned(Path(base.__file__),'620432356cf3d7d3f23e27aa563312bd2f0722b2160c48a9b62bfe6d0ef516d0')


def development():
    freeze()
    a,b=base.a_records(),base.b_records()
    oversight=base.shared()
    docket=base.held.contrast()
    base.inv.check(docket['independent_person_id'] is None and docket['exact_attachment'] is None
                   and docket['disposition']=='adopted-by-voice','docket changed')
    rows=[
        Item('119hr8870:119211:063','materials','ANS','A','offered',a['materials'][0],'withdrawn'),
        Item('119hr7733','unknown','IH','A','sponsor',None,a['referral'][0]),
        Item('PL118-71','oversight','law',None,None,oversight[0],oversight[1]),
        Item('119hconres38','section 5(c)','IH','B','sponsor',b['first'][0],
             'introduction only in this extract, imminent-attack exception'),
        Item('119hconres68','section 5(c)','IH','B','original cosponsor',b['second'][0],
             'introduction only in this extract, specific authorization exception'),
        Item('118hr2640:115787:6','unknown','ANS',None,None,None,
             'voice adoption, no independently verified actor or attachment')]
    return {r.key:r for r in rows}


def holdout():
    freeze()
    import importlib.util
    path=base.inv.HERE.parent/'area-audit/test_offline_pairs.py'
    base.inv.pinned(path,'41537c78aa66b0e8e692534ab3706f711c3935d717170477f921ac9254d6dc35')
    spec=importlib.util.spec_from_file_location('pair_control',path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pair=module.export('Health')
    law=pair['caveat']
    base.inv.check(law['event']=='PL119-44' and law['kind']=='public_law'
                   and law['date']=='2025-12-01' and '2026 through 2030' in law['excerpt']
                   and pair['implementation']=='unverified','wrong law or period')
    return Item(law['event'],'annual authorization','law',None,None,
                law['excerpt'],pair['qualification'])


def trial():
    known=development()
    offer,weak,shared,first,second,named=known.values()
    cases={
        'shared_only':('A',[shared]),
        'shared_plus_sponsor':('A',[shared,weak]),
        'positive':('A',[shared,offer]),
        'positive_plus_sponsor':('A',[shared,offer,weak]),
        'name_only':('B',[shared,named]),
        'same_mechanism':('B',[shared,first,second]),
        'peer_transfer':('B',[shared,offer]),
    }
    out={k:evaluate(who,rows,known) for k,(who,rows) in cases.items()}
    other=holdout()
    known[other.key]=other
    for name,rows in [('held_alone',[other]),('held_plus_sponsor',[other,weak]),
                      ('two_laws',[other,weak,shared])]:
        cases[name]=('A',rows)
        out[name]=evaluate('A',rows,known)
    variants=0
    for name,(who,rows) in cases.items():
        for order in permutations(rows):
            for test in (order,order+order,order+order[:1]*8):
                base.inv.check(evaluate(who,test,known)==out[name],'order or frequency changed result')
                variants+=1
    # Counterfactual shortcuts only. These are not existing production rules.
    traps={}
    for name,(who,rows) in cases.items():
        identified={r.key for r in rows if r.owner==who and r.role}
        substantive={k for ids in out[name]['proposal']['families'].values() for k in ids}
        if identified-substantive:
            traps[name]=sorted(identified-substantive)
    return dict(protocol_sha256=RULE_PIN, scenarios=out, invariant_replays=variants,
                role_alone_would_overadmit=traps,
                roles={k:r.role for k,r in known.items()},
                limits={k:r.limit for k,r in known.items()},
                private_headline_selection='withheld: no same-edition owner baseline or review permission')


class Robustness(unittest.TestCase):
    def test_predictions(self):
        result=trial()['scenarios']
        for name in ('shared_only','shared_plus_sponsor','positive','positive_plus_sponsor',
                     'same_mechanism','peer_transfer','name_only'):
            self.assertEqual(result[name]['enacted']['sole'],'oversight')
        for name in ('shared_only','shared_plus_sponsor','peer_transfer','name_only',
                     'held_alone','held_plus_sponsor','two_laws'):
            self.assertEqual(result[name]['proposal']['families'],{})
        for name in ('positive','positive_plus_sponsor'):
            self.assertEqual(result[name]['proposal']['sole'],'materials')
        self.assertEqual(result['same_mechanism']['proposal']['families'],
                         {'section 5(c)':['119hconres38','119hconres68']})
        self.assertEqual(result['held_alone']['enacted'],result['held_plus_sponsor']['enacted'])
        self.assertEqual(result['held_alone']['enacted']['sole'],'annual authorization')
        self.assertEqual(result['held_plus_sponsor']['excluded']['119hr7733'],'role history only')
        self.assertIsNone(result['two_laws']['enacted']['sole'])
        self.assertEqual(len(result['two_laws']['enacted']['families']),2)

    def test_role_alone_is_insufficient(self):
        result=trial()
        self.assertEqual(result['invariant_replays'],90)
        self.assertEqual(result['role_alone_would_overadmit'],
                         {k:['119hr7733'] for k in ('shared_plus_sponsor','positive_plus_sponsor',
                                                    'held_plus_sponsor','two_laws')})
        self.assertEqual(result['roles']['119hconres38'],'sponsor')
        self.assertEqual(result['roles']['119hconres68'],'original cosponsor')

    def test_conflicts(self):
        known=development()
        offer,weak,shared,first,second,named=known.values()
        for false in [replace(offer,limit=None),replace(offer,stage='law'),
                      replace(weak,operation=offer.operation),replace(shared,owner='A'),
                      replace(second,role='sponsor'),replace(named,owner='B',role='offered'),
                      replace(first,family='second family')]:
            with self.assertRaises(ValueError):
                evaluate('A',[known[false.key],false],known)


if __name__=='__main__':
    print(json.dumps(trial(),indent=2,ensure_ascii=False))
