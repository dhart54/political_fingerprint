"""Four special-rule questions. No profile joins or ballot inputs."""
from pathlib import Path
from datetime import datetime
from hashlib import sha256
import json
import re
import sys
from triage import HERE, baseline, pinned, replay, require

SCOPE = '57812b1e8814342fcb24f2b7d91080b60fd929153f7d404313e8df99e545c57e'
PROOF = '979f9d10e79b5140c60cd21a5568982d8a9ebbf012e72aff8b5c079ce2a9ea3a'
# Explicit Clerk identity, resolution roll, Record issue, presenter, outcome.
CASES = {
    '2023293': ('2023294','2023-07-12','MR. COLE',True),
    '2025188': ('2025189','2025-07-02','MS. FOXX',True),
    '202640': ('202641','2026-01-22','MS. FOXX',True),
    '2026123': ('2026124','2026-04-16','MR. AUSTIN SCOTT OF GEORGIA',False),
}
BASE = 'https://www.govinfo.gov/content/pkg/'
ADD = 'At the end of the resolution, add the following: '


def doc(code):
    return f'{BASE}BILLS-{code}/html/BILLS-{code}.htm'


def load(directory):
    old = replay(directory)
    rows, _ = baseline(directory)
    selected = {k: rows[k] for k, v in old['pending'].items() if v == 'resolution amendment'}
    frozen = pinned(HERE/'four.ndjson', SCOPE)
    require(frozen == b''.join((json.dumps(selected[k], sort_keys=True)+'\n').encode()
                               for k in sorted(selected)), 'frozen subset')
    packets = json.loads(pinned(HERE/'four.json', PROOF))
    require(set(packets) == set(selected) == set(CASES), 'subset drift')
    return old, selected, packets


def header(source, key, measure, day, question, status, author=None):
    year, roll = key[:4], key[4:]
    session = {'2023':'118th Congress, 1st Session','2025':'119th Congress, 1st Session',
               '2026':'119th Congress, 2nd Session'}[year]
    h = source['header']
    require(source['url'] == 'https://clerk.house.gov/Votes/' + key
            and h[0] == f'# Roll Call {roll} | Bill Number: {measure}'
            and h[1].startswith(day + ', ') and h[1].endswith(' | ' + session)
            and h[2:] == ['Vote Question: ' + question] +
            (['Amendment Author: ' + author] if author else []) + ['Status: ' + status], 'Clerk question')


def identity(row, p):
    key = row['roll']
    resolution, issue, presenter, passed = CASES[key]
    measure = 'H. Res. ' + row['measure'].split('hres')[1]
    day = {'2023293':'Jul 12, 2023','2025188':'Jul 02, 2025',
           '202640':'Jan 22, 2026','2026123':'Apr 17, 2026'}[key]
    header(p['clerk'], key, measure, day, row['question'], 'Agreed to' if passed else 'Failed',
           row['descriptor'])
    header(p['resolution'], resolution, measure, 'Jul 03, 2025' if key == '2025188' else day,
           'On Agreeing to the Resolution' + (', as Amended' if passed else ''), 'Passed' if passed else 'Failed')
    rec, digest = p['record'], p['digest']
    pkg = BASE + 'CREC-' + issue + '/pdf/CREC-' + issue
    require(rec['url'] == pkg + '-house.pdf' and digest['url'] == pkg + '-dailydigest.pdf', 'issue')
    require(rec['offer'].startswith('AMENDMENT OFFERED BY ' + presenter + ' ')
            and 'amendment' in rec['question'] and rec['roll'] == '[Roll No. ' + key[4:] + ']'
            and rec['result'] == ('So the amendment was agreed to.' if passed else 'So the amendment was rejected.')
            and rec['nextRoll'] == '[Roll No. ' + resolution[4:] + ']'
            and rec['next'] == ('question is on the resolution, as amended.' if passed else 'question is on the resolution.')
            and rec['nextResult'] == ('So the resolution, as amended, was agreed to.' if passed
                                      else 'So the resolution was not agreed to.'), 'discrete questions')
    bridge = digest['bridge']
    # The Digest places the resolution first. Bind the mover to the specific
    # amendment clause, even when a previous-question roll intervenes.
    numbers = re.findall(r'Roll No[.] (\d+)', bridge)
    mover = row['descriptor'].split(' of ')[0]
    require(numbers and numbers[0] == resolution[4:] and bridge.count(mover) == 1, 'resolution bridge')
    clause = bridge.split(mover)[1]
    require(measure in bridge and re.findall(r'Roll No[.] (\d+)', clause)[:1] == [key[4:]]
            and (mover == 'Cole' or mover.upper() in rec['question'])
            and ('was agreed to' in clause.split('Roll No.')[0] if passed else 'rejected the ' + mover in bridge)
            and ('was agreed to' in bridge if passed else 'failed to agree' in bridge and 'rejected' in bridge),
            'Daily Digest')
    return resolution, passed


def scope(row, p):
    key, code = row['roll'], row['measure']
    rh, eh, link = p['reported'], p['adopted'], p['related']
    require(rh['url'] == doc(code+'rh') and 'Reported in House (RH)' in rh['label'], 'reported')
    text = p['record']['offer'].partition('Clerk read as follows: ')[2]
    if key == '2026123':
        require(eh is None and 'bill (H.R. 8035)' in rh['body'] and 'Print 119' not in rh['body']
                and text.startswith('Strike the first section after the resolving clause')
                and 'bill (H.R. 8035)' in text
                and 'Print 119–25 shall be considered as adopted.' in text
                and 'pass H.R. 8322' in link['differentBill'] and 'April 30, 2026' in link['differentBill'],
                'failed proposal')
        return 'failed proposal only'
    require(eh and eh['url'] == doc(code+'eh') and 'Engrossed in House (EH)' in eh['label'], 'adopted')
    if key in ('2023293', '2025188'):
        addition = text.removeprefix(ADD).replace('SEC. 5.', 'Sec. 5.').replace('118–141','118-141')
        require(text.startswith(ADD) and rh['body'] + ' ' + addition == eh['body'], 'append')
        if key == '2023293':
            require('H.R. 2670' in addition and 'shall not be in order to consider amendment number 60 printed in part B of House Report 118-141.' in addition
                    and link['url'] == BASE+'CRPT-118hrpt141/html/CRPT-118hrpt141.htm'
                    and link['item'].startswith('60. An Amendment') and 'PAROLE IN PLACE' in link['item']
                    and link['next'].startswith('61. '), 'excluded amendment')
            return 'exclusion from consideration'
        require('House concur in the Senate amendment' in rh['body'] and 'bill (H.R. 1)' in rh['body']
                and 'July 3 (legislative day, July 2), 2025.' == eh['date']
                and addition == 'The previous question shall be considered as ordered on the motion to its adoption without intervening motion.', 'motion procedure')
        header(link, '2025190', 'H. R. 1', 'Jul 03, 2025', 'On Motion to Concur in the Senate Amendment', 'Passed')
        return 'procedure for concurrence motion'
    require(key == '202640' and 'bill (H.R. 7147)' in rh['body'] and 'section 7' not in rh['body']
            and 'bill (H.R. 7147)' in eh['body'] and 'section 7 of this resolution shall be considered as adopted.' in eh['body'],
            'deemed amendment')
    prefix = 'Strike section 2 of the resolution and insert the following: ‘‘'
    first, sep, second = text.partition('.’’. ' + ADD + '‘‘')
    require(sep and first == prefix + eh['body'][:-1], 'section 2')
    # The section blank differs in the two extracts. Check operative words separately.
    start, sep, body = second.partition('SEC. ll. ')
    before, marker, end = eh['end'].partition(chr(96)*2 + 'SEC. ___. ')
    require(sep and marker and start.replace('‘At the end', 'At the end') == before
            and body.removesuffix('’’’.') == end.replace(chr(96)*2, '').removesuffix("''."), 'section 7')
    header(link['clerk'], '202642', 'H. R. 7147', 'Jan 22, 2026', 'On Passage', 'Passed')
    require(link['url'] == doc('119hr7147eh') and ' Sec. 554. ' in link['body']
            and 'Section 213 of title II' in body
            and 'Section 213 ' + body.split('Section 213 ')[1].removesuffix('’’’.') ==
            link['body'].split(' Sec. 554. ')[1] and link['correction'] == doc('119hres1016eh')
            and 'In section 230(b)' in link['order'], 'engrossment')
    return 'deemed amendment to H.R. 7147'


def report(directory):
    old, rows, packets = load(directory)
    matches = {}
    for key, row in rows.items():
        p = packets[key]
        rule, agreed = identity(row, p)
        matches[key] = dict(resolution=rule, amendment_agreed=agreed, boundary=scope(row, p),
                            inherited=row['amendment'], holds=row['flags'])
    remaining = set(old['pending']) - matches.keys()
    previous = old['previous'] + 1
    require(previous + len(matches) + len(remaining) == old['frozen'], 'partition')
    return dict(frozen=old['frozen'], previous=previous, matched=matches, unresolved=len(remaining))


def compile_bridges(directory):
    """Emit actor-free paths only after replay of both questions and the document checks."""
    _, rows, packets = load(directory)
    bridges = []
    for key, row in rows.items():
        p = packets[key]
        rule, passed = identity(row, p)
        boundary = scope(row, p)
        prefix = f"house:{row['measure'][:3]}:{row['session']}:"
        action, companion = prefix + key[4:], prefix + rule[4:]
        rec = p['record']
        # Dates are local Clerk dates. The Record issue can be the preceding day.
        def clerk(item, code):
            h = item['header']
            return dict(stage='clerk', action=code, source=item['url'],
                        date=datetime.strptime(h[1][:12], '%b %d, %Y').date().isoformat(),
                        question=h[2].removeprefix('Vote Question: '),
                        result=h[-1].removeprefix('Status: '))

        def step(stage, code, source, excerpt):
            return dict(stage=stage, action=code, source=source,
                        sha256=sha256(excerpt.encode()).hexdigest())

        original = clerk(p['clerk'], action)
        require(original['date'] == row['recorded'], 'Clerk date')
        pages = {'2023293':19, '2025188':18, '202640':9, '2026123':27}
        floor = rec['url'] + '#page=' + str(pages[key])
        first = [
            step('reported-rule', action, p['reported']['url'], p['reported']['body']),
            step('offered', action, floor, rec['offer']),
            step('recorded', action, rec['url'], rec['question'] + rec['roll'] + rec['result']),
            original,
        ]
        second = [
            step('recorded', companion, rec['url'], rec['next'] + rec['nextRoll'] + rec['nextResult']),
            clerk(p['resolution'], companion),
            step('rule-digest', companion, p['digest']['url'], p['digest']['bridge']),
        ]
        if passed:
            doc = p['adopted']
            second.append(step('adopted-rule', companion, doc['url'], doc['body'] + doc.get('end', '')))
        bridges.append(dict(action=action, parent=row['measure'], stage='rule-amendment',
                            recorded=row['recorded'], question=row['question'],
                            voteSources=[original['source'], row['xml']], page=row['page'],
                            amendment=first, resolution=second, boundary=boundary))
    return ('// Generated from verified House sources by checkpoints/rule-questions/four.py.\n'
            'function freeze(value) {\n  if (value && typeof value === "object") {\n'
            '    Object.values(value).forEach(freeze);\n    Object.freeze(value);\n  }\n  return value;\n}\n'
            'export default freeze(' + json.dumps(bridges, indent=2) + ');\n')


if __name__ == '__main__':
    directory = Path(sys.argv[1])
    if sys.argv[2:]:
        target = HERE.parents[1]/'frontend/lib/ruleBridges.mjs'
        source = compile_bridges(directory)
        if sys.argv[2:] == ['--write']:
            target.write_text(source)
        else:
            require(sys.argv[2:] == ['--check'] and target.read_text() == source, 'bridge drift')
    else:
        print(json.dumps(report(directory), sort_keys=True))
