"""One decision per designated package. No ballots or member joins."""
from datetime import datetime
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'rule-questions'))
import four
from triage import baseline, pinned, require

SCOPE = '5fa5c99ffe08acc3964323f3a0a251adf8456d2483cbdc8d19372d0a86b9bc60'
PROOF = 'e712716d68ee54bd51f29c3cd6a225e69912037511728b48547e314d77c9ee56'
TEXT = 'e9889b2ff43bceb0d01c02d33b42dfce7e37045730ebde487fde1835ed380ec7'
# Rule, report, part, package number, first House page, later House date
CASES = {
    '2023297': (582, '118–141', 'B', 5, 3465, '2023-07-14'),
    '2023361': (597, '118–147', 'A', 4, 3863, '2023-07-20'),
    '2025180': (530, '119–167', '', 2, 2953, '2025-06-25'),
}


def digest(body):
    return sha256(body.encode()).hexdigest()


def compare(offered, printed):
    require(offered and printed, 'empty provision')
    edits = []
    if offered != printed:
        for op, i, j, a, b in SequenceMatcher(None, offered, printed, autojunk=False).get_opcodes():
            if op != 'equal':
                edits.append([i, offered[i:j], printed[a:b]])
    return dict(record=digest(offered), report=digest(printed), edits=edits)


def extract(folder, key):
    """Operator-supplied bounded official extracts only. Never read a voting list."""
    def read(prefix):
        return json.loads((folder / (prefix + key + '.json')).read_text())

    def body(lines):
        return ' '.join(' '.join(x for _, _, x in lines if not x.startswith('[[Page')).split())

    html, pdf, report = read('ht'), read('ho'), read('rep')
    starts = [i for i, x in enumerate(html) if x[2].upper().startswith('AMENDMENT NO.')]
    headings = [(int(x.split()[2]), int(page)) for _, page, x in pdf
                if x.upper().startswith('AMENDMENT NO.')]
    require(len(headings) == len(starts) > 0, 'heading count')
    locators = {}
    for i, (_, _, line) in enumerate(report):
        if re.match(r'^\d+\. An Amendment', line):
            number = int(line.split('.')[0])
            require(number not in locators, 'ambiguous report')
            locators[number] = i

    result = []
    for (number, page), i, end in zip(headings, starts, starts[1:] + [len(html)]):
        require(int(html[i][2].split()[2]) == number, 'PDF vs HTML')
        start = locators[number]
        while 'minutes' not in report[start][2].lower():
            start += 1
        start += 1
        stop = start
        while stop < len(report) and report[stop][2] not in ('----------', '[all]') and not report[stop][2].startswith('PART B'):
            require(stop not in locators.values(), 'unbounded report')
            stop += 1
        result.append(dict(number=number, page=CASES[key][4] + page - headings[0][1],
                           **compare(body(html[i+1:end]), body(report[start:stop]))))
    return result


def verify(row, proof, components):
    key = row['roll']
    rule, report, part, package, first, house_day = CASES[key]
    bill = row['measure'].split('hr')[1]
    clerk = proof['clerk']
    h = clerk['header']
    require(clerk['url'] == 'https://clerk.house.gov/Votes/' + key and
            h[0] == f'# Roll Call {key[4:]} | Bill Number: H. R. {bill}' and
            datetime.strptime(h[1][:12], '%b %d, %Y').date().isoformat() == row['recorded'] and
            h[2:] == ['Vote Question: ' + row['question'], 'Amendment Author: ' + row['descriptor'],
                      'Status: Agreed to'], 'Clerk')
    mark = f'en bloc No. {package}'
    require(row['descriptor'].lower().endswith(mark.lower()), 'order is not package')
    for field, day in [('floor', row['offered']), ('record', row['offered']),
                       ('decision', row['recorded']), ('house', house_day)]:
        require('/CREC-' + day + '/' in proof[field], 'stage date')
    offer = proof['designation']
    label = ('part ' + part + ' of ' if part else '') + 'House Report ' + report
    require(f'pursuant to House Resolution {rule},' in offer and
            'shall not be subject to amendment' in proof['authority'] and
            'shall not be subject to a demand for division' in proof['authority'], 'rule')
    if rule == 530:
        require('for the purpose of debate' in proof['authority'] and
                'House agreed to H. Res. 530' in proof['adoption']['text'], 'pro forma')
    if rule == 582:
        require('further consideration of the bill (H.R. 2670)' in proof['resume']['authority']
                and 'H. Res. 583' in proof['resume']['adoption']
                and 'pursuant to House Resolution 583' in proof['later'], 'resumption')
    prefix = mark + ' consisting of amendment Nos. '
    require(offer.count(prefix) == 1 and ' printed in ' + label in offer, 'designation')
    numbers = offer.split(prefix)[1].split(' printed in ' + label)[0]
    ids = [int(s) for s in numbers.rstrip(',').replace('and ', '').split(', ')]
    require(ids == sorted(set(ids)) == [c['number'] for c in components], 'membership')
    require(components[0]['page'] == first, 'page')
    q = proof['question'].replace('118– 141', '118–141')
    for event in (offer, proof['postponed'], q):
        require(row['speaker'].upper() in event.upper(), 'presenter')
    require('I demand a recorded vote' in proof['postponed'] and
            'will be postponed' in proof['postponed'] and 'were postponed' in q and
            mark.upper() in q.upper() and label in q and 'A recorded vote was ordered.' in q and
            proof['roll'] == f'[Roll No. {key[4:]}]' and
            proof['result'] == 'So the en bloc amendments were agreed to.', 'decision')
    require(f'(H.R. {bill})' in proof['later'] and 'adopted in the Committee of the Whole' in proof['later']
            and 'put them en gros.' in proof['later'] and proof['later'].endswith('The amendments were agreed to.'), 'House')
    for c in components:
        require((c['report'] != c['record']) == bool(c['edits']), 'strict text')
    return dict(roll=key, measure=row['measure'], package=package, componentNumbers=ids,
                offered=row['offered'], recorded=row['recorded'], question=row['question'],
                rule=proof['rule'], designation=proof['floor'], decision=proof['decision'],
                stage='committee-of-the-whole-en-bloc', result='agreed', source=clerk['url'],
                houseEnGros=proof['house'], record=proof['record'], report=proof['report'],
                componentProof=digest(json.dumps(components, sort_keys=True)),
                textHolds=[c['number'] for c in components if c['edits']])


def accepts(directory, candidate):
    """Only a complete package can carry this decision."""
    return any(json.dumps(candidate, sort_keys=True) == json.dumps(item, sort_keys=True)
               for item in replay(directory)['packages'])


def replay(directory, sources=None):
    previous = four.report(directory)
    prior, _, _ = four.load(directory)
    rows, _ = baseline(directory)
    selected = {k: rows[k] for k, family in prior['pending'].items()
                if family == 'en bloc' and k not in previous['matched']}
    frozen = [json.loads(line) for line in pinned(HERE/'scope.ndjson', SCOPE).splitlines()]
    proof = json.loads(pinned(HERE/'proof.json', PROOF))
    items = json.loads(pinned(HERE/'components.json', TEXT))
    require(selected.keys() == CASES.keys() == proof.keys() == items.keys() and
            frozen == [selected[k] for k in sorted(selected)], 'scope')
    if sources:
        require(items == {k: extract(sources, k) for k in CASES}, 'official text drift')
    packages = [verify(row, proof[row['roll']], items[row['roll']]) for row in frozen]
    remaining = previous['unresolved'] - len(packages)
    return dict(frozen=previous['frozen'], matched=previous['frozen'] - remaining,
                unresolved=remaining, packages=packages)


if __name__ == '__main__':
    print(json.dumps(replay(*map(Path, sys.argv[1:])), indent=2))
