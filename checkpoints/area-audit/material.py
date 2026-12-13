"""Material overlap, separate episodes, and attribution are different tests."""
from dataclasses import dataclass, asdict, replace
import json
import re

from independence import Decision, HERE, catalog, check, pair, read, sha256
import oversight

SECTION = 'eb0990fa984e6279c36706cfc4ad1112077dbc9bb84466ab7389c2a3d03976c7'


def packet():
    check(sha256((HERE/'material-scope.md').read_bytes()).hexdigest() ==
          'b390411de233f7c6de85fd893bbe01dc97786fbe2d93a670ab8d4d91004b012c', 'rubric')
    return read('material.json', '291480ccef767dd0f7f6e3c72c0e1a5cf025cb43b539ae3ec7e1e74a4b6a58b4')


def provision(doc, congress, number, stamp, rule):
    package = f'BILLS-{congress}hr{number}eh'
    check(doc['url'] == f'https://www.govinfo.gov/content/pkg/{package}/html/{package}.htm'
          and doc['version'] == f'[H.R. {number} Engrossed in House (EH)]'
          and doc['stamp'] == 'Passed the House of Representatives ' + stamp + '.', 'stage')
    body = ' '.join(doc['section'])
    check(doc['next'].startswith('SEC. 3.') and sha256(body.encode()).hexdigest() == SECTION, 'full §2')
    check('Section 202(c) of the Controlled Substances Act' in body and 'end of schedule I' in body
          and 'is controlled by action of the Attorney General under section 201' in body
          and 'otherwise expressly listed in a schedule other than this schedule' in body
          and 'does not negate the control status' in body, 'scope')
    check(f'rules required by section {rule} are finalized' in doc['timing']
          and doc['timing'].endswith('apply beginning as of the enactment of this Act.'), 'timing')
    return body


def verify(p):
    clerk = p['clerk']
    check(clerk['url'] == 'https://clerk.house.gov/Votes/2023237' and clerk['header'] == [
        '# Roll Call 237 | Bill Number: H. R. 467', 'May 25, 2023, 10:28 AM | 118th Congress, 1st Session',
        'Vote Question: On Passage', 'HALT Fentanyl Act', 'Status: Passed'], 'Clerk')
    issue = 'CREC-2023-05-25'
    for key in ('returned', 'question', 'result'):
        check(p[key]['url'] == f'https://www.govinfo.gov/content/pkg/{issue}/pdf/{issue}-house.pdf#page=6', 'Record')
    returned = p['returned']['text']
    check('(H.R. 467)' in returned and 'House Resolution 429' in returned
          and 'The amendments were agreed to.' in returned
          and 'ordered to be engrossed' in p['question']['text']
          and 'question is on passage of the bill.' in p['question']['text']
          and p['question']['text'].endswith('[Roll No. 237]')
          and p['result']['text'] == 'So the bill was passed.', 'passage')
    early = provision(p['early'], 118, 467, 'May 25, 2023', 4)
    late = provision(p['late'], 119, 27, 'February 6, 2025', 5)
    original = catalog()['202533']
    check(late.startswith(original.wording) and original.source == p['late']['url']
          and 'subsection (e)(2) of schedule I of section 202(c)' in p['crossReference']
          and early == late and p == packet(), 'comparison')
    limit = 'Proposed Schedule I (e)(3) exceptions and (e)(4) listing rule apply. Timing depends on enactment.'
    first = Decision('Justice/Public Safety', 'HALT scheduling', '2023237', '118hr467', '2023-05-25',
                     'passage', 'On Passage', 'EH', 'Passed', clerk['url'], p['result']['url'],
                     p['early']['url'], '§2 and §6(a)', early, limit, p['early']['url'])
    second = replace(original, wording=late, locator='§2 and §7(a)', limitation=limit,
                     limitation_source=p['late']['url'])
    return first, second


@dataclass(frozen=True)
class Review:
    decisions: tuple
    same_material_question: bool
    independent: bool


def findings():
    a, b = verify(packet())
    rows = {d.roll: d for d in (a, b)}
    check(pair(a, b, rows, {}) == 'related legislative episode', 'repeat')
    check(oversight.relationship() == 'independent', 'near miss episode')
    c = oversight.verify(oversight.packet())
    check('periodic inspections' in c.wording and 'Section 413 of title 5' in oversight.packet()['eh']['section'],
          'different statutory lever')
    return Review((a, b), True, False), Review((b, c), False, True)


@dataclass(frozen=True)
class Binding:
    edition: str
    owner: str
    roll: str
    decision_digest: str
    source: str
    source_digest: str

    def fingerprint(self):
        return sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()


def eligibility(review, edition=None, owner=None, items=(), *, source_pins=None, owner_pins=None, review_pins=None):
    """Synthetic adapter. Reviews and all trust maps must be supplied independently of candidates."""
    out = dict(owner_binding='unknown', pair_eligible=False, member_pattern=None)
    if (owner not in ('fixture-A', 'fixture-B') or edition != 'fixture-v1'
            or type(items) not in (tuple, list) or len(items) != 2
            or not source_pins or not owner_pins or type(review) is not Review
            or len(review.decisions) != 2):
        return out
    expected = {d.roll:d for d in review.decisions}
    if len(expected) != 2:
        return out
    for entry in items:
        if type(entry) is not Binding or entry.owner != owner or entry.edition != edition:
            return out
        if type(entry.roll) is not str:
            return out
        d = expected.pop(entry.roll, None)
        if (not d or d.digest() != entry.decision_digest or d.clerk != entry.source
                or not isinstance(entry.source_digest, str) or not re.fullmatch('[0-9a-f]{64}', entry.source_digest)
                or source_pins.get((d.roll, d.clerk)) != entry.source_digest
                or owner_pins.get((edition, owner, d.roll)) != entry.fingerprint()):
            return out
    out['owner_binding'] = 'synthetic match'
    a, b = review.decisions
    key = tuple(sorted((a.digest(), b.digest())))
    if not review_pins or review_pins.get(key) != review:
        return out
    out['pair_eligible'] = (review.same_material_question is True and review.independent is True
                            and a.area == b.area and a.episode != b.episode and a.measure != b.measure
                            and a.wording != b.wording and all(d.limitation and d.limitation_source
                                                            for d in (a, b)))
    return out


if __name__ == '__main__':
    for review in findings():
        print(json.dumps(dict(rolls=[d.roll for d in review.decisions],
                              same_material_question=review.same_material_question,
                              independent=review.independent, **eligibility(review))))
