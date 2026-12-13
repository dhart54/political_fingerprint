"""Offline decision-level support only. No member data or external inputs."""
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import combinations
import json

from area_audit import HERE, check, read
import house_passage as house
import locators
import passage
import renewal

DESIGN = '8392162539e2a32528e7ecbc14e4c17c7ada11fcb9b08986ec72e7738f4ae9b3'


@dataclass(frozen=True)
class Decision:
    area: str
    episode: str
    roll: str
    measure: str
    day: str
    kind: str
    question: str
    stage: str
    result: str
    clerk: str
    disposition: str
    source: str
    locator: str
    wording: str
    limitation: str
    limitation_source: str

    def digest(self):
        return sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()


def pair(left, right, catalog, reviews):
    """Only preverified immutable records and a separate, content-bound pair review."""
    for item in (left, right):
        if type(item) is not Decision or catalog.get(item.roll) != item:
            return 'unverified'
        if item.kind not in ('passage', 'amendment', 'suspension-passage', 'package'):
            return 'not a separate substantive question'
        if any(not isinstance(v, str) or not v.strip() for v in asdict(item).values()):
            return 'incomplete'
    if left.area != right.area:
        return 'different topics'
    if left.roll == right.roll:
        return 'same decision'
    if left.measure == right.measure:
        return 'same measure'
    if left.episode == right.episode:
        return 'related legislative episode'
    if left.wording == right.wording:
        return 'repeated text'
    key = tuple(sorted([left.digest(), right.digest()]))
    return 'independent' if reviews.get(key) == 'same topic, separate proposals and episodes' else 'unknown'


def catalog():
    check(sha256((HERE/'independence.md').read_bytes()).hexdigest() == DESIGN, 'design')
    packets = house.load()
    base, after = passage.load()
    passage.passage(base, after)
    health = house.health.packet()
    previous = renewal.s.read('suspension.json', renewal.s.PACKET)
    renew = renewal.packet()
    renewal.compare(renew)
    # The locator index supplies the precise clause and version, never another decision.
    references = {p['roll']: p for p in locators.entries() if p['source'].endswith('.htm')}
    out = {}
    def add(d):
        check(d.roll not in out and d.clerk == 'https://clerk.house.gov/Votes/' + d.roll, 'decision key')
        out[d.roll] = d

    for n, topic, episode, note, evidence in [
        (83, 'Education', 'foreign disclosures',
         'The $50,000 test in (A)(i) does not exhaust the disclosure triggers. See (A)(ii) and (B).',
         packets['83']['eh']['url']),
        (151, 'Health', 'SUPPORT renewal',
         'The replacement concerns §392A(a)(2)(D). The separate §103(c) authorization covers FY2026–30 and does not establish disbursement.',
         renew['later']['url']),
        (33, 'Justice/Public Safety', 'HALT scheduling',
         'The Schedule I clause expressly excepts specifically exempted substances and those listed in another schedule.',
         packets['33']['start']['url']),
        (23, 'Immigration', 'Laken Riley custody',
         'The custody provision requires both (E)(i) and (ii). A charge alone does not establish both.',
         after['call']['url'])]:
        ref = references[n]
        p = after if n == 23 else packets[str(n)]
        clerk = (base if n == 23 else health if n == 151 else p)['clerk']
        result = p['result' if n == 23 else 'outcome']
        check(clerk['header'][2] == 'Vote Question: On Passage' and result['text'] == 'So the bill was passed.', 'passage')
        add(Decision(topic, episode, '2025'+str(n), '119'+ref['measure'], ref['date'], 'passage',
                     'On Passage', ref['version'], 'Passed', clerk['url'], result['url'], ref['source'],
                     ref['section'], '\n'.join(ref['paragraphs']), note, evidence))
    a = packets['83']['rejected']
    add(Decision('Education', 'foreign disclosures', '202580', '119hr1048', '2025-03-27', 'amendment',
                 'On Agreeing to the Amendment', 'offered March 25', 'Rejected', a['clerk']['url'],
                 a['result']['url'], a['offer']['url'], 'Amendment 4, p. 2 line 5',
                 a['offer']['text'].split('as follows: ')[1],
                 'The apparent voice majority was followed by recorded rejection. The $1 substitution failed.',
                 a['question']['url']))
    add(Decision('Health', 'SUPPORT renewal', '2023715', '118hr4531', '2023-12-12', 'suspension-passage',
                 renew['clerk']['header'][2].removeprefix('Vote Question: '), 'EH', 'Passed',
                 renew['clerk']['url'], previous['decision']['url'], previous['engrossed']['url'],
                 '§103(a)–(c)', previous['engrossed']['section'],
                 'The suspension text authorizes FY2024–28. The 2025 law names a different bill and period.',
                 renew['law']['url']))
    return out


def report():
    rows = catalog()
    result = {}
    for area in dict.fromkeys(d.area for d in rows.values()):
        relevant = [d for d in rows.values() if d.area == area]
        comparisons = [{'rolls': [a.roll, b.roll], 'finding': pair(a, b, rows, {})}
                       for a, b in combinations(relevant, 2)]
        result[area] = dict(decisions=[asdict(d) for d in relevant], comparisons=comparisons,
                            independent_pairs=sum(c['finding'] == 'independent' for c in comparisons))
    # Keep neighboring references visible without creating another action.
    adjacent = house.load()['33']
    base, after = passage.load()
    result['Justice/Public Safety']['held'] = dict(
        roll='202532', reason='Part B rejection, missing full offered text and independent Clerk header here',
        question=adjacent['adjacent']['url'], result=adjacent['returnToHouse']['url'])
    result['Immigration']['held'] = dict(
        measure='119hr29', reason='Same short title, different offense conditions, no verified House question here',
        comparison=base['control']['url'], later_context_only=[after[k]['url'] for k in ('enrolled', 'law')])
    return dict(areas=result, member_support=None, initiative=None, first_read=None)


if __name__ == '__main__':
    print(json.dumps(report(), ensure_ascii=False, indent=2))
