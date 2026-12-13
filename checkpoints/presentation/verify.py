"""Three individual recorded questions. No formal roles or member joins."""
from datetime import datetime
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'en-bloc'))
import packages as prior
from triage import pinned, require

SCOPE = '1f18c80475c469ac056770843f271b6df64d511c7916384a5440673c9aa38026'
PROOF = 'ccc0466bf0c4ade929bd0716c13cdb7fa2963cff18bcc3de0521aeaaa10bf760'
CASES = {
    '202360': ('ROBERT GARCIA OF CALIFORNIA', 'ayes', 199, 230, 'H400–401'),
    '2023259': ('GREEN OF TEXAS', 'ayes', 207, 225, 'H2917–18'),
    '2023260': ('GREEN OF TEXAS', 'noes', 213, 221, 'H2918–19'),
}


def verify(row, p):
    key = row['roll']
    name, voice, yes, no, page = CASES[key]
    bill = row['measure'].split('hr')[1]
    n, roll = row['printed'], key[4:]
    date = row['recorded']
    h = p['header']
    require(h[0] == f'# Roll Call {roll} | Bill Number: H. R. {bill}' and
            datetime.strptime(h[1][:12], '%b %d, %Y').date().isoformat() == date and
            h[2:] == ['Vote Question: ' + row['question'], 'Amendment Author: ' + row['descriptor'],
                      'Status: Failed'] and row['descriptor'].endswith('Amendment No. ' + n)
            and p['clerk'] == 'https://clerk.house.gov/Votes/' + key, 'Clerk')
    for field in ['openingSource','offerSource','delaySource','questionSource','resultSource']:
        require('/CREC-' + date + '/' in p[field] and date == row['offered'], 'floor day')
    heading = f'AMENDMENT NO. {n} OFFERED BY MR. {name}'
    require(p['designation'].startswith(heading + ' ') and p['question'].startswith(heading + ' ')
            and 'I have an amendment at the desk.' in p['designation']
            and 'The Clerk will designate the amendment.' in p['designation']
            and 'en bloc' not in (p['designation'] + p['question']).lower(), 'single question')
    require('Committee of the Whole' in p['opening'] and 'H.R. ' + bill + '.' in p['opening']
            and '(H.R. ' + bill + ')' in p['authority'], 'bill')
    if bill == '21':
        require('House Resolution 5 ' in p['opening'] and 'dated at least one day before' in p['authority']
                and '/CREC-2023-01-25/' in p['printSource']
                and p['heading'] == 'H.R. 21 OFFERED BY: MR. GARCIA OF CALIFORNIA AMENDMENT NO. 53:'
                and 'reservation of the point of order is withdrawn' in p['withdrawn'], 'preprint')
    else:
        require('House Resolution 495 ' in p['opening'] and 'Rules Committee Print 118-6' in p['authority']
                and 'part A of the report' in p['authority'] and '118hrpt108.pdf#page=8' in p['printSource']
                and p['heading'].startswith(n + '. AN AMENDMENT TO BE OFFERED BY REPRESENTATIVE GREEN OF TEXAS OR HIS DESIGNEE')
                and all('part A of House Report 118–108' in p[k] for k in ('designation','question'))
                and 'Roll No. ' + roll + ')' in p['digest'], 'report')
    require(p['offer'] and p['printed'] == p['offer'], 'wording')
    require(voice + ' appeared to have it' in p['delay'] and 'demand a recorded vote' in p['delay']
            and 'will be postponed' in p['delay'] and 'were postponed' in p['question']
            and voice + ' prevailed by voice vote' in p['question']
            and p['question'].endswith('A recorded vote was ordered.')
            and f'ayes {yes}, noes {no},' in p['tally'] and p['tally'].endswith(f'[Roll No. {roll}]')
            and p['result'] == 'So the amendment was rejected.', 'recorded disposition')
    action = 'house:118:1:' + roll
    return dict(action=action, parent=row['measure'], stage='floor', printed=n,
                part=row['part'], report=row['report'], question=row['question'], recorded=date,
                voteSources=[p['clerk'], row['xml']], printing=p['printSource'],
                authority=p['rule'], scope='individual-amendment',
                offer=dict(action=action, stage='offered', date=date, source=p['offerSource'],
                           page=row['page'], text=p['offer']),
                decision=dict(action=action, stage='recorded', source=p['questionSource'],
                              resultSource=p['resultSource'], page=page, result='rejected'))


def load(directory):
    previous = prior.replay(directory)
    old, _, _ = prior.four.load(directory)
    rows, _ = prior.baseline(directory)
    selected = [rows[k] for k, family in sorted(old['pending'].items()) if family == 'presentation']
    scope = [json.loads(line) for line in pinned(HERE/'scope.ndjson', SCOPE).splitlines()]
    proof = json.loads(pinned(HERE/'proof.json', PROOF))
    require(selected == scope and {r['roll'] for r in scope} == proof.keys() == CASES.keys()
            and not set(CASES).intersection(q['roll'] for q in previous['packages']), 'partition')
    return previous, scope, proof


if __name__ == '__main__':
    previous, rows, proof = load(Path(sys.argv[1]))
    pins = [verify(r, proof[r['roll']]) for r in rows]
    target = HERE.parents[1]/'frontend/lib/individualOffers.mjs'
    source = """// Generated by checkpoints/presentation/verify.py from pinned House sources.
function freeze(value) {
  if (value && typeof value === "object") {
    Object.values(value).forEach(freeze);
    Object.freeze(value);
  }
  return value;
}
export default freeze(""" + json.dumps(pins, indent=2) + ');\n'
    if sys.argv[2:] == ['--write']:
        target.write_text(source)
    require(target.read_text() == source, 'source projection drift')
    print(json.dumps(dict(frozen=previous['frozen'], matched=previous['matched'] + len(pins),
                          unresolved=previous['unresolved'] - len(pins),
                          individual=[p['action'] for p in pins], formalRolesVerified=0)))
