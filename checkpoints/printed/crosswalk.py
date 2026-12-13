"""Join a frozen Clerk order to an independently printed and designated question."""
from datetime import datetime
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'presentation'))
import verify as previous
from triage import pinned, require

SCOPE = 'b7f3d904cf9f2200c0412f734c58f77f7fa31f9bc1242fc95d793bcd19979db4'
PROOF = '88cd6a5dd854c6f87dc24b78d069d440284314cbbcfc244be612e294d5c72fc0'
# Order comes from the frozen Clerk XML. It is never the report lookup key.
CASES = {
    '2023219': ('2', '118-59', 'B', '2', '118-5', 'H2402–03'),
    '2023341': ('5', '118-147', 'A', '10', '118-11', 'H3841'),
    '2024268': ('19', '118-551', 'B', '43', '118-36', 'H4041–42'),
}


def load(directory):
    old, rows, packets = previous.load(directory)
    for row in rows:
        previous.verify(row, packets[row['roll']])
    before = old['matched'] + len(rows)
    pending, _, _ = previous.prior.four.load(directory)
    all_rows, _ = previous.prior.baseline(directory)
    selected = [all_rows[k] for k, family in sorted(pending['pending'].items())
                if family == 'printed identity' and all_rows[k]['flags'] == ['missing-printed-key']]
    frozen = [json.loads(x) for x in pinned(HERE/'scope.ndjson', SCOPE).splitlines()]
    proof = json.loads(pinned(HERE/'proof.json', PROOF))
    require(before == 44 and frozen == selected and {r['roll'] for r in frozen}
            == proof.keys() == CASES.keys(), 'selection drift')
    return old, before, frozen, proof


def resolve(row, p, packages):
    key = row['roll']
    order, report, part, number, base, page = CASES[key]
    bill = row['measure'].split('hr')[1]
    speaker = row['speaker'].upper()
    date, roll = row['recorded'], key[4:]
    header = p['header']
    require(p['clerk'] == 'https://clerk.house.gov/Votes/' + key and order == row['clerk_order']
            and header[0] == f'# Roll Call {roll} | Bill Number: H. R. {bill}'
            and datetime.strptime(header[1][:12], '%b %d, %Y').date().isoformat() == date
            and header[2:] == ['Vote Question: ' + row['question'], 'Amendment Author: ' + row['descriptor'],
                               'Status: Agreed to']
            and row['descriptor'].endswith(f'Part {part} Amendment No. {number}'), 'Clerk')
    for field in ['baseSource','offerSource','delaySource','questionSource','resultSource']:
        require('/CREC-' + date + '/' in p[field] and date == row['offered'], 'floor date')
    require('H.R. ' + bill in p['base'] and 'Committee Print ' + base in p['authority']
            and f'part {part} of the report' in p['authority'], 'base print')
    require(p['part'] == f'PART {part}—TEXT OF AMENDMENTS TO H.R. {bill} MADE IN ORDER'
            and all('/CRPT-' + report.replace('-', 'hrpt') + '/' in p[k] for k in ('partSource','printSource'))
            and p['heading'].startswith(f'{number}. AN AMENDMENT TO BE OFFERED BY REPRESENTATIVE {speaker} OF '),
            'report')
    start = f'AMENDMENT NO. {number} OFFERED BY MR. {speaker} '
    label = f'printed in part {part} of House Report ' + report.replace('-', '–')
    for field, sep in [('designation', ' '), ('question', ', ')]:
        require(p[field].startswith(start) and 'en bloc' not in p[field].lower()
                and 'amendment No. ' + number + sep + label in p[field], field)
    require('I have an amendment at the desk.' in p['designation']
            and 'The Clerk will designate the amendment.' in p['designation'], 'offer')
    for group in packages:
        require(key != group['roll'] and not (group['measure'] == row['measure']
                and group['report'].split('/html/')[0] == p['printSource'].split('/pdf/')[0]
                and int(number) in group['componentNumbers']), 'known package collision')
    voice = re.search(r'(ayes|noes) appeared to have it', p['delay'])
    require(voice and speaker in p['delay'] and 'demand a recorded vote' in p['delay']
            and 'will be postponed' in p['delay'] and 'were postponed' in p['question']
            and voice[1] + ' prevailed by voice vote' in p['question']
            and p['question'].endswith('A recorded vote was ordered.')
            and p['result'] == 'So the amendment was agreed to.', 'recorded stage')
    yes, no, present, absent = [int(v.split(': ')[1]) for v in p['aggregate']]
    require(present == 0 and yes > no and p['tally'].endswith(
        f'ayes {yes}, noes {no}, not voting {absent}, as follows: [Roll No. {roll}]'), 'roll')
    require(p['offer'] and p['offer'] == p['printed'], 'body mismatch')
    action = f"house:118:{row['session']}:{roll}"
    pin = dict(action=action, parent=row['measure'], stage='floor', clerkOrder=order,
               report=report, part=part, printed=number, recorded=date, question=row['question'],
               voteSources=[p['clerk'], row['xml']], authority=p['rule'], printing=p['printSource'],
               scope='individual-amendment', decision=dict(action=action, stage='recorded', page=page,
               source=p['questionSource'], resultSource=p['resultSource'], result='agreed to'))
    holds = []
    if key == '2024268':
        require('modified by the amendment printed in part A' in p['authority'], 'modified substitute')
        holds.append('section placeholder glyph and statutory citation discrepancy')
    else:
        pin['offer'] = dict(action=action, stage='offered', page=row['page'], date=date,
                            source=p['offerSource'], text=p['offer'])
    if key == '2023341':
        require('243 ayes to 139 noes' in p['digest']['text'] and no == 191, 'Digest discrepancy')
        holds.append('Digest no count conflicts with Clerk and Record')
        ref = p['reference']
        require('Print 118–11, shall be considered as adopted' in p['base']
                and p['offer'].startswith('Strike section 546 (')
                and ref['text'].startswith('SEC. 546. ADVANCED SIMULATION TRAINING.')
                and ref['next'].startswith('SEC. 547.')
                and ref['source'].split('#')[0] == p['baseSource'].split('#')[0], 'substitute section')
        pin['offer']['reference'] = dict(source=ref['source'], label='Section 546 in Rules Committee Print 118–11')
    return pin, holds


def run(directory, write=False):
    old, before, rows, packets = load(directory)
    pins, holds = [], {}
    for row in rows:
        pin, gaps = resolve(row, packets[row['roll']], old['packages'])
        pins.append(pin)
        holds[row['roll']] = gaps
    output = """// Generated by checkpoints/printed/crosswalk.py after source replay.
function freeze(value) {
  if (value && typeof value === "object") {
    Object.values(value).forEach(freeze);
    Object.freeze(value);
  }
  return value;
}
export default freeze(""" + json.dumps(pins, indent=2) + ');\n'
    target = HERE.parents[1]/'frontend/lib/printedOffers.mjs'
    if write:
        target.write_text(output)
    require(target.read_text() == output, 'projection drift')
    return dict(frozen=old['frozen'], before=before, matched=before + len(pins),
                unresolved=old['frozen'] - before - len(pins), holds=holds)


if __name__ == '__main__':
    print(json.dumps(run(Path(sys.argv[1]), sys.argv[2:] == ['--write'])))
