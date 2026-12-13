"""Fixture-only audit. Run PYTHONPATH=../../backend python -B selection_diff.py here.

Pass trusted pins separately from the inventory and selection. Hashes check
content, not authority. Absent means an explicitly checked missing inventory
record only. Unobserved means outside the captured inventory. A reviewed
omission stays unexplained without a sealed same-group replacement link.
No inference about actual participation or policy preference follows.
"""
from collections import defaultdict
from dataclasses import asdict, dataclass, replace
import json

from member_first import OWNERS, catalog, digest
from selector_shadow import EDITION, shadow, synthetic


@dataclass(frozen=True)
class Inventory:
    owner: str
    edition: str
    data: dict
    absent: tuple = ()  # explicitly checked missing records in this inventory only

    unreviewed: tuple = ()

    def pin(self):
        rows = self.data
        trust = rows['trust']
        return digest(['inventory-v1', self.owner, self.edition, self.absent, self.unreviewed,
                       rows['stages'], rows['batches'],
                       [asdict(x) for x in rows['bindings']],
                       [asdict(x) for x in rows['reviews']],
                       sorted(trust.bindings.items()), sorted(trust.reviews.items())])


@dataclass(frozen=True)
class Selection:
    owner: str
    edition: str
    inventory_pin: str
    shadow_pin: str
    selected: tuple
    # Paired omitted and retained IDs, independently sealed with the selection.
    represented_by: tuple = ()

    def pin(self):
        return digest(['selection-v1', asdict(self)])


def require(ok, field):
    if not ok:
        raise ValueError(field)


def ids(values, allowed):
    require(type(values) is tuple and all(type(x) is str and x in allowed for x in values)
            and len(values) == len(set(values)), 'invalid or duplicate evidence ID')
    return set(values)


def compare(owner, inv, sel, pins):
    require(owner in OWNERS and owner == inv.owner == sel.owner
            and inv.edition == sel.edition == EDITION, 'owner or edition')
    require(pins.get((owner, EDITION, 'inventory')) == inv.pin() == sel.inventory_pin
            and pins.get((owner, EDITION, 'selection')) == sel.pin(), 'seal mismatch')
    data = inv.data
    require(set(data) == {'stages','batches','bindings','reviews','trust'}, 'inventory fields')
    universe = set(catalog())
    observed = set(data['stages'])
    absent = ids(inv.absent, universe)
    require(observed <= universe and observed.isdisjoint(absent), 'observation conflict')
    unreviewed = ids(inv.unreviewed, observed)
    for b in data['bindings']:
        require((b.owner,b.edition) == (owner,EDITION) and b.key in observed, 'foreign binding')
    for r in data['reviews']:
        require(r.key not in unreviewed and any(b.key == r.key and b.pin() == r.binding_pin for b in data['bindings']),
                'unbound review')
    for index in (data['trust'].bindings, data['trust'].reviews):
        require(all(o == owner and e == EDITION and k in observed for o,e,k in index),
                'foreign trust partition')
    replay = json.loads(shadow(owner, {owner:data}, index_pins=pins))
    require(sel.shadow_pin == digest(replay), 'shadow drift')
    groups = replay['packet']['groups']
    units = {k:i for i,g in enumerate(groups) for k in g['variants']}
    selected = ids(sel.selected, units)
    require(len({units[k] for k in selected}) == len(selected), 'repeated proposal')
    represented = {}
    for omitted, kept in sel.represented_by:
        require(omitted in units and omitted not in selected and omitted not in represented
                and kept in selected and units[omitted] == units[kept], 'invalid omission reason')
        represented[omitted] = kept

    withheld = defaultdict(list)
    unexplained = []
    for k in sorted(observed - selected):
        reason = replay['trace'][k]['after']
        if k in units:
            label = 'reviewed-not-selected'
            if k not in represented:
                unexplained.append(k)
        elif reason in ('stage mismatch', 'source mismatch', 'missing projection'):
            label = 'held source'
        elif reason == 'owner binding unknown':
            bindings = {b.pin() for b in data['bindings'] if b.key == k}
            label = 'conflicting attribution' if len(bindings) > 1 else 'attribution unverified'
        elif reason == 'direct review unverified':
            label = 'unreviewed' if k in unreviewed else 'review unverified'
        else:
            require(reason in ('known irrelevant','context only','procedure only'), 'unknown reason')
            label = reason
        withheld[label].append(k)
    return dict(selected={'direct review verified': sorted(selected)}, withheld=dict(withheld),
                represented_by=represented, unexplained_omissions=unexplained,
                confirmed_absent=sorted(absent), unobserved=sorted(universe-observed-absent))


def example(owner):
    data = synthetic(owner, {'2023236':'direct', '202532':'direct', '202533':'irrelevant',
                             'mock-offer':None, 'mock-sponsor':'direct', 'mock-cosign':'direct'})
    data['stages']['mock-sponsor'] = 'wrong stage'
    b = next(x for x in data['bindings'] if x.key == 'mock-cosign')
    data['bindings'].append(replace(b, receipt='conflicting synthetic receipt'))
    inv = Inventory(owner, EDITION, data, unreviewed=('mock-offer',))
    sel = Selection(owner, EDITION, inv.pin(), digest(json.loads(shadow(owner,{owner:data}))),
                    ('202532',))
    return inv, sel


# Frozen independently of replay. No live issuer or authentication is simulated.
FIXTURE_PINS = {
    ('fixture-A', 'fixture-shadow-v1', 'inventory'):
        '88b9f50824c55aed1335a54555b9fca12ec8aeb03ba1169848c94c0868a985cb',
    ('fixture-A', 'fixture-shadow-v1', 'selection'):
        '599f1f61d318e54a55ae7d6da0aa6446cbe297addac06d5f1b6ea2a8407f1043',
    ('fixture-B', 'fixture-shadow-v1', 'inventory'):
        '34e0bf5ae76eee54a9b7872cfb3091bcc537bbdb71b6bfe34cbaadfc1b3ef618',
    ('fixture-B', 'fixture-shadow-v1', 'selection'):
        '919465b1b13cb20b8d34d713334717893d00bf534200d3db62edf82a9e47f3bf',
}


if __name__ == '__main__':
    a = OWNERS[0]
    print(json.dumps(compare(a, *example(a), FIXTURE_PINS), indent=2, sort_keys=True))
