"""Offline admission contract. Only synthetic owners, no direction or scores."""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNERS = ('fixture-A', 'fixture-B')


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def digest(value):
    return sha256(encode(value)).hexdigest()


def checked(name, pin):
    raw = (HERE / name).read_bytes()
    if sha256(raw).hexdigest() != pin:
        raise ValueError(name)
    return raw


@dataclass(frozen=True)
class Action:
    key: str
    episode: str
    family: str
    role: str
    question: str
    stage: str
    source: str
    evidence: str
    limit: str

    def pin(self):
        return digest(asdict(self))


def catalog():
    checked('member-first-scope.md', '81258f96afaceee5db6d38a7111addfa59e44943eb9a30803098f3d6e5b926cb')
    condition = json.loads(checked('certification.json',
        '252c0b41b2e5faccbd7bf957a8cff584d3fc05c9c71dde1c79ac7e08b6f488b9'))
    passage = json.loads(checked('house-passage.json',
        '3c4fc4435e5d258760394d23e95e73046b7969d69b68124d43257a14c98d81c8'))['33']
    rows = {}
    for key, version, stage, limit in [
        ('2023236', 'early', '118hr467 offered 3', 'Added condition alongside existing timing clause.'),
        ('202532', 'late', '119hr27 offered B2', 'Joint publication required. A forecast cannot show actual effects.')]:
        doc = condition[version]
        rows[key] = Action(key, 'HALT', 'certification', 'amendment decision',
                           'overdose forecast prerequisite', stage, doc['header']['url'], digest(doc), limit)
    rows['202533'] = Action('202533', 'HALT', 'bill', 'passage decision', 'whole bill passage',
                            '119hr27 EH', passage['clerk']['url'], digest(passage),
                            'No separate determination on an individual provision.')
    # No real role evidence is attached to these fixture-only events.
    for key, role, question, stage, limit in [
        ('mock-sponsor', 'sponsorship', 'formal sponsorship', 'introduction',
         'Sponsorship cannot establish a recorded vote.'),
        ('mock-voice', 'voice procedure', 'chamber procedure', 'voice disposition',
         'A voice decision supplies no individual ballot.'),
        ('mock-offer', 'presentation', 'who presented the proposal', 'floor offer',
         'Presentation alone cannot establish formal sponsorship.'),
        ('mock-cosign', 'cosponsorship', 'formal cosponsorship', 'recorded addition',
         'Cosponsorship alone cannot establish presentation or a vote.')]:
        rows[key] = Action(key, 'mock-episode', 'mock-proposal', role, question, stage,
                           'fixture://'+key, digest([key, stage]), limit)
    return rows


@dataclass(frozen=True)
class Binding:
    owner: str
    edition: str
    key: str
    action_pin: str
    receipt: str

    def pin(self):
        return digest(asdict(self))


@dataclass(frozen=True)
class Review:
    key: str
    binding_pin: str
    question: str
    relevance: str
    limitation: str

    def pin(self):
        return digest(asdict(self))


@dataclass(frozen=True)
class Trust:
    # Supplied independently of submissions, keyed by owner, edition and action.
    bindings: dict
    reviews: dict


def unique(rows, key):
    hits = {x for x in rows if x.key == key}
    return next(iter(hits)) if len(hits) == 1 else None


def admit(owner, edition, bindings, reviews, trust):
    """Single owner partition only. Variant details never contribute extra units."""
    return _admit_catalog(catalog(), owner, edition, bindings, reviews, trust)


def _admit_catalog(actions, owner, edition, bindings, reviews, trust):
    if owner not in OWNERS or type(edition) is not str or not edition.strip():
        raise ValueError('fixture scope')
    for rows, kind in ((bindings, Binding), (reviews, Review)):
        if type(rows) not in (tuple, list) or any(
                type(x) is not kind or any(type(v) is not str for v in asdict(x).values())
                or x.key not in actions for x in rows):
            raise ValueError('invalid partition')
    variants = {}
    families = {}
    episodes = set()
    for key, action in actions.items():
        slot = (owner, edition, key)
        b = unique(bindings, key)
        r = unique(reviews, key)
        available = bool(b and (b.owner, b.edition, b.key) == slot and b.receipt.strip()
                         and b.action_pin == action.pin() and trust.bindings.get(slot) == b.pin())
        state = 'unknown'
        if (available and r and r.binding_pin == b.pin() and trust.reviews.get(slot) == r.pin()
                and r.question == action.question and r.limitation == action.limit):
            if action.role == 'voice procedure':
                state = 'context only'
            elif r.relevance == 'direct':
                state = 'eligible'
                episodes.add(action.episode)
                families.setdefault((action.episode, action.family, action.role), []).append(key)
            elif r.relevance == 'irrelevant':
                state = 'known irrelevant'
            elif r.relevance == 'context':
                state = 'context only'
        variants[key] = dict(action=asdict(action), available='verified' if available else 'unknown',
                             relevance=state)
    return encode(dict(owner=owner, edition=edition, variants=variants, episodes=sorted(episodes),
                       groups=[dict(episode=e, family=f, role=r, variants=sorted(keys))
                               for (e, f, r), keys in sorted(families.items())]))


def overlap(first, second):
    """Diagnostic only, never consumed by admit."""
    a, b = map(json.loads, (first, second))
    if a['edition'] != b['edition'] or {a['owner'], b['owner']} != set(OWNERS):
        raise ValueError('incomparable partitions')
    return sorted(k for k, v in a['variants'].items() if v['available'] == 'verified'
                  and b['variants'][k]['available'] == 'verified'
                  and v['action'] == b['variants'][k]['action'])
