"""Offline validator for a stripped export. No archive discovery, writes or member lookup."""
from dataclasses import dataclass
from hashlib import sha256
import json
import re

FROZEN = 'frozen-reader@7e6706fd5d7cd9236084c1ecad40a6fdf1f800b8'
PROFILES = {'F000477': 40, 'M001184': 38}
HOLDS = frozenset({'house:118:1:507', 'house:119:2:193', 'house:118:2:493'})
AREAS = {'education', 'health', 'justice', 'immigration'}
STAGES = {
    'passage': {'house-passed', 'senate-passed', 'floor-substitute'},
    'amendment': {'offered', 'modified'},
    'concurrence': {'senate-amendment'},
    'rule': {'house-rule'},
    'recommit': {'motion'},
    'override': {'veto-message'},
}
FIELDS = {'source', 'change', 'outcome', 'role', 'reader'}
DIGEST = re.compile('[a-f0-9]{64}')


def check(value, reason):
    if not value:
        raise ValueError(reason)


def exact(obj, keys):
    check(type(obj) is dict and obj.keys() == keys, 'schema')


def unique(pairs):
    result = dict(pairs)
    check(len(result) == len(pairs), 'duplicate key')
    return result


@dataclass(frozen=True)
class Authority:
    # File hash supplied separately by the authorized producer, never read from the file.
    profile: str
    file_sha256: str
    synthetic: bool = False

    @property
    def edition(self):
        return 'synthetic-v1' if self.synthetic else FROZEN


def validate(data, authority):
    allowed = {'fixture-A':40, 'fixture-B':38} if authority.synthetic else PROFILES
    owner = authority.profile
    check(owner in allowed and sha256(data).hexdigest() == authority.file_sha256, 'file binding')
    doc = json.loads(data.decode('utf8'), object_pairs_hook=unique)
    exact(doc, {'edition','profile','questions'})
    check(doc['edition'] == authority.edition and doc['profile'] == owner, 'edition or owner')
    rows = doc['questions']
    check(type(rows) is list and len(rows) == 245, 'partition')
    seen, held = set(), set()
    linked = 0
    for row in rows:
        exact(row, {'profile','action','measure','question','stage','areas','state','proof'})
        check(row['profile'] == owner, 'row owner')
        action = row['action']
        check(type(action) is str and action not in seen, 'duplicate action')
        seen.add(action)
        match = re.fullmatch(r'house:(118|119):([12]):([1-9][0-9]{0,2})', action)
        check(match and int(match[3]) <= {('118','1'):724, ('118','2'):517,
              ('119','1'):362, ('119','2'):346}[match[1],match[2]], 'question identity')
        areas = row['areas']
        check(areas is None or (type(areas) is list and 0 < len(areas) <= 4
              and all(type(a) is str and a in AREAS for a in areas)
              and len(areas) == len(set(areas))), 'area')
        state, proof = row['state'], row['proof']
        exact(proof, FIELDS)
        for digest in proof.values():
            check(digest is None or (type(digest) is str and DIGEST.fullmatch(digest)), 'proof reference')
        measure = row['measure']
        check(measure is None or (type(measure) is str and re.fullmatch(
            match[1]+r'(hr|s|hres|hjres|sjres|hconres|sconres)[1-9][0-9]*',measure)), 'measure')
        if state == 'held':
            check(row['stage'] is None and row['question'] is None and not any(proof.values()), 'held evidence')
            held.add(action)
            continue
        check(state in ('linked','reviewed-not-linked') and measure is not None, 'review state')
        check(type(row['question']) is str and type(row['stage']) is str
              and row['stage'] in STAGES.get(row['question'], ()), 'unsupported question stage')
        if row['stage'] == 'senate-passed':
            check(measure[3:].startswith('s'), 'Senate vehicle')
        if row['stage'] == 'house-rule':
            check(measure[3:].startswith('hres'), 'rule vehicle')
        check(proof['source'] and (state == 'linked') == bool(proof['reader']), 'source or route')
        linked += state == 'linked'
    expected = {f'house:119:2:{n}' for n in (1,2,3)} if authority.synthetic else HOLDS
    check(held == expected and linked == allowed[owner], 'hold or route partition')
    return doc


def reopen(data, authority, action, field, verified):
    """Resolve only independently verified local evidence keyed to the same field and edition."""
    doc = validate(data, authority)
    owner = authority.profile
    if field not in FIELDS:
        return None
    for row in doc['questions']:
        if row['action'] != action or row['profile'] != owner or row['state'] == 'held':
            continue
        digest = row['proof'][field]
        key = (doc['edition'],owner,action,row['measure'],row['question'],row['stage'],field)
        passage = verified.get(key)
        if digest and type(passage) is bytes and passage and sha256(passage).hexdigest() == digest:
            return passage
    return None
