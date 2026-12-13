"""Resolve report part, floor question and body independently for a frozen cohort."""
from datetime import datetime
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'printed'))
import crosswalk
from triage import pinned, require

SCOPE = 'ca9b8a3e9dd279ef45a2b287606717e5371e0dc170a861e21cfa95fc1df24260'
PROOF = 'cd250b41ee75970f57e060e31e433b18bfdc3c233fe48aaad0e38ec18571d3a6'
CASES = {
    '2023287': ('B', 'A', 'H3126', 'rejected'),
    '2023575': ('A', None, 'H5312', 'agreed to'),
    '2024144': ('E', 'D', 'H2615–16', 'agreed to'),
}


def load(directory):
    before = crosswalk.run(directory)
    require(before['matched'] == 47 and set(before['holds']) == set(crosswalk.CASES)
            and before['holds']['2023341'] and before['holds']['2024268'], 'prior holds')
    old, _, _ = crosswalk.previous.prior.four.load(directory)
    rows, _ = crosswalk.previous.prior.baseline(directory)
    selected = [rows[k] for k, family in sorted(old['pending'].items())
                if family == 'printed identity' and rows[k]['flags'] == ['printed-conflict']]
    frozen = [json.loads(s) for s in pinned(HERE/'scope.ndjson', SCOPE).splitlines()]
    proof = json.loads(pinned(HERE/'proof.json', PROOF))
    require(frozen == selected and {r['roll'] for r in selected} == CASES.keys() == proof.keys(), 'scope')
    return before, frozen, proof


def stage(row, p):
    key = row['roll']
    part, deemed, _, _ = CASES[key]
    bill = 'H.R. ' + row['measure'].split('hr')[1]
    label = f"part {part} of House Report " + row['report'].replace('-', '–')
    require(bill in p['rule'] and bill in p['base'] and 'part ' + part + ' of' in p['rule']
            and p['part'] == f'PART {part}—TEXT OF AMENDMENTS TO {bill} MADE IN ORDER', 'made in order')
    report = '/CRPT-' + row['report'].replace('-', 'hrpt') + '/'
    require(all(report in p[k] for k in ['partSource','otherSource','printSource']), 'report source')
    if deemed:
        require(p['other'].startswith(f'PART {deemed}—TEXT OF AMENDMENT TO {bill} CONSIDERED AS ADOPTED')
                and f'part {deemed} of' in p['rule'] and f'part {deemed.lower()} of' in p['base'].lower()
                and 'shall be considered as adopted' in p['base'] and label in p['instruction'], 'deemed base')
        if key == '2023287':
            require('Committee Print 118– 8, modified' in p['base'] and 'House Resolution 524' in p['opening'],
                    'modified substitute')
    else:
        require('House Resolution 838' in p['base'] and 'No amendment to H.R. 4821' in p['rule']
                and p['other'] == 'PART B—TEXT OF AMENDMENTS TO H.R. 4820 MADE IN ORDER', 'different bill')
    return label


def question(row, p):
    key, n, name = row['roll'], row['printed'], row['speaker'].upper()
    part, _, _, result = CASES[key]
    label = stage(row, p)
    h = p['header']
    require(h[0] == f"# Roll Call {key[4:]} | Bill Number: H. R. {row['measure'].split('hr')[1]}"
            and datetime.strptime(h[1][:12], '%b %d, %Y').date().isoformat() == row['recorded']
            and h[2:] == ['Vote Question: ' + row['question'], 'Amendment Author: ' + row['descriptor'],
                           'Status: ' + ('Failed' if result == 'rejected' else 'Agreed to')]
            and p['clerk'] == 'https://clerk.house.gov/Votes/' + key, 'Clerk')
    for field in ['offerSource','baseSource','delaySource','questionSource','resultSource']:
        require('/CREC-' + row['recorded'] + '/' in p[field] and row['offered'] == row['recorded'], 'day')
    require(p['heading'].startswith(f'{n}. AN AMENDMENT TO BE OFFERED BY REPRESENTATIVE {name} OF ')
            and f'amendment No. {n} printed in {label}' in p['designation']
            and name in p['designation'] and 'I have an amendment at the desk' in p['designation']
            and 'The Clerk will designate the amendment.' in p['designation'], 'designation')
    require(name in p['initial'] and 'demand a recorded vote' in p['initial']
            and 'A recorded vote was ordered.' in p['question']
            and 'en bloc' not in (p['question'] + p['designation']).lower(), 'individual')
    if key == '2023287':
        require(p['question'] == p['initial'] + ' A recorded vote was ordered.', 'immediate')
    else:
        require('will be postponed' in p['initial'] and 'were postponed' in p['question']
                and f'amendment No. {n}, printed in {label}' in p['question']
                and name in p['question'] and 'redesignated the amendment' in p['question'], 'resumed')
    yes, no, present, absent = [int(x.split(': ')[1]) for x in p['counts']]
    require(not present and (yes > no) == (result == 'agreed to')
            and p['tally'].endswith(f'ayes {yes}, noes {no}, not voting {absent}, as follows: [Roll No. {key[4:]}]')
            and p['result'] == f'So the amendment was {result}.', 'decision')
    clerk_part = re.search(r' Part ([A-Z]) Amendment No\. (\d+)$', row['descriptor'])
    require(clerk_part and clerk_part[2] == n, 'Clerk number')
    if key == '2023575':
        require('No. 74 printed in part A of H. Rept. 118-261' in p['digest']
                and 'Roll No. 575' in p['digest'] and clerk_part[1] == 'B', 'keep contradiction')
    return clerk_part[1] == part


def body(key, p):
    if key == '2024144':
        # This exact terminal wrap alone is corroborated by both the unbroken
        # report PDF and the unbroken floor HTML. Retain the literal hyphen.
        end = 'al-\nShabaab.'
        report = p['htmlPrint']
        if (not report.endswith(end) or not p['printed'].endswith('al-Shabaab.')
                or 'No. 2 printed in part E of House Report 118-466' not in p['htmlHeading']
                or '/CRPT-118hrpt466/' not in p['htmlPrintSource']
                or '/CREC-2024-04-20/' not in p['htmlOfferSource']):
            return None
        expected = ' '.join((report[:-len(end)] + end.replace('\n', '')).split())
        if expected == p['htmlOffer']:
            return p['htmlOffer'], p['htmlOfferSource']
    elif p['printed'] and p['printed'] == p['offer']:
        return p['offer'], p['offerSource']
    return None


def resolve(row, p):
    key = row['roll']
    part, _, page, result = CASES[key]
    consistent = question(row, p)
    text = body(key, p)
    audit = dict(inherited=row.get('part'), floor=part, question=consistent, bodyVerified=bool(text))
    if not consistent:
        return audit, None
    action = f"house:118:{row['session']}:{key[4:]}"
    pin = dict(action=action, parent=row['measure'], stage='floor', clerkOrder=row['clerk_order'],
               report=row['report'], part=part, printed=row['printed'], recorded=row['recorded'],
               question=row['question'], voteSources=[p['clerk'], row['xml']], authority=p['authority'],
               printing=p['printSource'], scope='individual-amendment',
               decision=dict(action=action, stage='recorded', page=page, source=p['questionSource'],
                             resultSource=p['resultSource'], result=result))
    if text:
        pin['offer'] = dict(action=action, stage='offered', page=row['page'], date=row['offered'],
                            source=text[1], text=text[0])
    return audit, pin


def run(directory, write=False):
    before, rows, proof = load(directory)
    pins, audit = [], {}
    for row in rows:
        key = row['roll']
        audit[key], pin = resolve(row, proof[key])
        if pin:
            pins.append(pin)
    output = """// Generated by checkpoints/parts/resolve.py from verified public sources.
function freeze(value) {
  if (value && typeof value === "object") {
    Object.values(value).forEach(freeze);
    Object.freeze(value);
  }
  return value;
}
export default freeze(""" + json.dumps(pins, indent=2) + ');\n'
    target = HERE.parents[1]/'frontend/lib/reportParts.mjs'
    if write:
        target.write_text(output)
    require(target.read_text() == output, 'projection drift')
    return dict(frozen=before['frozen'], matched=before['matched'] + len(pins),
                unresolved=before['unresolved'] - len(pins), audit=audit)


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]), sys.argv[2:] == ['--write'])))
