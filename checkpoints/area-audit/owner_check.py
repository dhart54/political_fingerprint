"""Synthetic trust model and aggregate-only public declaration check."""
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
import re
from area_audit import HERE, check, declarations
from second_episode import reviewed

TARGETS = {'2023225': 'house:118:1:225', '202523': 'house:119:1:23'}


def public_fields():
    check(sha256((HERE/'owner-scope.md').read_bytes()).hexdigest() ==
          '5ccb165be443472d9af411b63cc611d63351ad145feba1940897cbad8d3d5549', 'scope')
    # Reuse only the allowlisted historical source projection and its prior digest.
    values = declarations('four-area-reader', 'pin',
                          'member|clerk|text|stage|locator|question|text_sha|roll|result|clerk_sha')
    check(sha256(json.dumps(values).encode()).hexdigest() ==
          'b66ffeb8771c0c2ffd2c83ae2ac14b058428c9ba51088152495d4d36bcfef462', 'declaration')
    rows, _ = reviewed()
    check(len(values) == 21 and values[0][0] == 'member', 'shape')
    selected = [dict(values[i:i+10]) for i in (1, 11)]
    for x in selected:
        if x['roll'] not in TARGETS:
            continue
        d = rows[x['roll']]
        check(x['member'] == values[0][1] and x['clerk'] == d.clerk and x['text'] == d.source
              and x['question'] == d.question and x['result'] == d.result
              and x['stage'] == '118 H.R.2494 House-passed text' and x['locator'] == 'Section 2'
              and all(re.fullmatch('[a-f0-9]{64}', x[k]) for k in ('clerk_sha','text_sha')), 'join')
    check([x['roll'] for x in selected if x['roll'] in TARGETS] == ['2023225'], 'scope drift')
    return 'Source declaration corroborated. Independently trusted owner receipts unavailable.'


@dataclass(frozen=True)
class Fixture:
    owner: str
    action: str
    decision_digest: str
    clerk_url: str
    source_digest: str

    def fingerprint(self):
        return sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()


def evaluate(owner, items, source_pins, owner_pins):
    # Both maps are independent test oracles, never taken from submitted rows.
    rows, _ = reviewed()
    result = dict.fromkeys(TARGETS, 'unknown')
    if type(items) not in (list, tuple) or owner not in ('fixture-A', 'fixture-B') or any(
            type(x) is not Fixture or x.owner != owner or x.action not in TARGETS.values() for x in items):
        return result
    for key, action in TARGETS.items():
        hits = [x for x in items if x.action == action]
        if len(hits) != 1:
            continue
        x, decision = hits[0], rows[key]
        if (x.clerk_url == decision.clerk and x.decision_digest == decision.digest()
                and isinstance(x.source_digest, str) and re.fullmatch('[a-f0-9]{64}', x.source_digest)
                and source_pins.get((action, x.clerk_url)) == x.source_digest
                and owner_pins.get((owner, action)) == x.fingerprint()):
            result[key] = 'fixture binding verified'
    return result


if __name__ == '__main__':
    print(public_fields())
