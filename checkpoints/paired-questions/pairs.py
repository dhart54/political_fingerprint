"""Bounded House procedural matches. Inputs contain no member votes."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
FROZEN = '0421ed1dd84b43a0f7e4899072d896074ca2e78c8159c5e7f92fac1091890a81'
PINS = 'f67df0e4524327e9286e3e9a8eb6e0c15945612f37b2adcaffca1510199ef265'
# Record offer, postponed voice vote, committee question/result, House question/result, EH section
SCOPE = {
    '2023549': ('2023550', 'H5135', 'H5136', 'H5145-H5146', 'H5146', '629'),
    '2024266': ('2024267', 'H3994', 'H3995', 'H4040-H4041', 'H4041', '528'),
    '2024290': ('2024291', 'H4199', 'H4200', 'H4211-H4212', 'H4212-H4213', '566'),
}
KEYS = set('offer voice committee rejection house agreement recap engrossed first second'.split())


def require(ok, why):
    if not ok:
        raise ValueError('unresolved: ' + why)


def digest(raw):
    return sha256(raw).hexdigest()


def select(raw):
    require(digest(raw) == FROZEN, 'queue drift')
    rows = {r['roll']: r for r in map(json.loads, raw.splitlines())}
    return {k: rows[k] for a, (b, *_) in SCOPE.items() for k in (a, b)}


def vote(row, clerk, question, result, second):
    roll = row['roll']
    num = roll[4:]
    yn = roll == '2023550'
    mode = 'Yea-And-Nay' if yn else 'Recorded Vote'
    status = 'Agreed to' if second else 'Failed'
    decision = 'agreed to' if second else 'rejected'
    require(question.endswith('[Roll No. ' + num + ']'), 'roll number')
    require(('The yeas and nays were ordered.' if yn else 'A recorded vote was ordered.')
            in question, 'vote procedure')
    labels = ('yeas', 'nays') if yn else ('ayes', 'noes')
    match = re.search(r'were--%s (\d+), %s (\d+), not voting (\d+), as follows:' % labels,
                      question)
    require(match, 'aggregate missing')
    yes, no, absent = map(int, match.groups())
    time = re.match(r'\{time\} (\d{4}) So the amendment was ' + decision + r'\.', result)
    require(time, 'wrong stage result')
    stamp = datetime.strptime(row['recorded'] + time[1], '%Y-%m-%d%H%M')
    session = '1st' if row['session'] == '1' else '2nd'
    totals = f'yea: {yes} nay: {no}' if yn else f'Aye: {yes} No: {no}'
    header = (f"# Roll Call {num} | Bill Number: H. R. {row['measure'][5:]} "
              f"{stamp:%b %d, %Y, %I:%M %p} | 118th Congress, {session} Session "
              f"Vote Question: {row['question']} Amendment Author: {row['descriptor']} "
              f"Vote Type: {mode} Status: {status} VOTES {totals} present: 0 not voting: {absent}")
    require(clerk == header, 'Clerk and Record disagree')
    return dict(roll=roll, time_et=time[1], procedure=mode, result=decision,
                totals={labels[0]: yes, labels[1]: no, 'present': 0, 'not_voting': absent})


def check_pair(rows, a, parts):
    b, page, voice_page, committee_pages, house_pages, section = SCOPE[a]
    first, second = rows[a], rows[b]
    require(set(parts) == KEYS, 'missing or unexpected passage')
    require(all(first[k] == second[k] for k in
                'measure amendment report printed part descriptor page offered recorded question'.split()),
            'pair identity')
    require(first['page'] == page and first['recorded'] == first['offered'], 'date or page')
    record = 'https://www.govinfo.gov/content/pkg/CREC-' + first['recorded'] + '/html/'
    urls = {k: v['url'] for k, v in parts.items()}
    s = {k: ' '.join(v['s'].split()) for k, v in parts.items()}
    for key in KEYS - {'first', 'second', 'engrossed'}:
        require(urls[key].startswith(record) and urls[key] == urls[
            'offer' if key in ('offer', 'voice') else 'committee'], 'wrong Record issue')
    for key, roll in [('first', a), ('second', b)]:
        require(urls[key] == 'https://clerk.house.gov/Votes/' + roll, 'wrong Clerk page')
    package = 'BILLS-' + first['measure'] + 'eh'
    require(urls['engrossed'] == f'https://www.govinfo.gov/content/pkg/{package}/html/{package}.htm',
            'wrong bill version')
    name = first['speaker']
    heading = f"Amendment No. {first['printed']} Offered by Mr. {name}"
    report = f"printed in part {first['part']} of House Report {first['report']}"
    for key in ('offer', 'committee'):
        require(s[key].startswith(heading) and report in s[key], 'wrong heading or report')
    require('ayes appeared to have it' in s['voice'] and 'will be postponed' in s['voice']
            and name in s['voice'] and 'ayes prevailed by voice vote' in s['committee'],
            'voice stage')
    body = s['offer'].partition('The text of the amendment is as follows: ')[2]
    placeholder = 'SEC. 5__.' if section == '528' else 'Sec. __.'
    require(placeholder in body, 'missing operative text')
    content = body[body.index(placeholder):]
    require(content.replace('__' if section != '528' else '5__', section, 1)
            == s['engrossed'], 'offered and engrossed sections disagree')
    bridge = s['house'].replace('6 (h)', '6(h)')
    require(bridge.count('clause 6(h) of rule XVIII') == 2 and 'Committee rises.' in bridge
            and 'Delegates and the Resident Commissioner were decisive' in bridge
            and 'put the question to the House de novo.' in bridge
            and '(H.R. ' + first['measure'][5:] + ')' in bridge
            and '(Mr. ' + name + ')' in bridge, 'no express procedural bridge')
    require('Committee will resume its sitting.' in s['agreement']
            and name in s['recap'] and s['recap'].endswith('That result has since been rejected by the House.'),
            'no confirmation on resumption')
    voice = re.search(r'(ayes|noes) appeared to have it', bridge)
    require(voice, 'missing House voice call')
    left = vote(first, s['first'], s['committee'], s['rejection'], False)
    right = vote(second, s['second'], bridge, s['agreement'], True)
    require(left['time_et'] < right['time_et'], 'out of order')
    return dict(offer_page=page, postponement_page=voice_page, section=section,
                operative_sha256=digest(body.encode()), initial_voice='ayes',
                committee=dict(left, pages=committee_pages), house=dict(right, pages=house_pages),
                house_voice=voice[1], rule='XVIII 6(h)', decisive_report=True,
                house_de_novo=True, result_displaced_on_resumption=True,
                recap_ambiguous='rejected and agreed to' in s['recap'],
                passages={k: dict(url=urls[k], sha256=digest(s[k].encode())) for k in KEYS})


def verify(rows, spans):
    require(isinstance(spans, dict) and set(spans) == {a[4:] for a in SCOPE}, 'scope')
    return {a: check_pair(rows, a, spans[a[4:]]) for a in SCOPE}


def resolve(raw, receipt, spans=None):
    rows = select(raw)
    require(digest(receipt) == PINS, 'receipt drift')
    checked = json.loads(receipt)
    if spans is not None:
        require(verify(rows, spans) == checked, 'changed passage')
    out = []
    for a, (b, *_) in SCOPE.items():
        p = checked[a]
        require(all(p[k] for k in ('decisive_report', 'house_de_novo',
                                    'result_displaced_on_resumption')), 'bridge missing')
        for roll, key, other in [(a, 'committee', b), (b, 'house', a)]:
            stage = p[key]
            require(stage['roll'] == roll, 'stage mismatch')
            out.append(dict(frozen=rows[roll], evidence_pair=a, stage=stage,
                            forum='House de novo' if key == 'house' else 'Committee of the Whole',
                            preliminary_voice=p['house_voice' if key == 'house' else 'initial_voice'],
                            supersedes=other if key == 'house' else None,
                            superseded_by=other if key == 'committee' else None,
                            operative_sha256=p['operative_sha256'], recap_ambiguous=p['recap_ambiguous'],
                            state='question matched; member verification pending',
                            review_credit=0, proposal_credit=0))
    return out


if __name__ == '__main__':
    require(len(sys.argv) in (2, 3), 'usage: pairs.py next.ndjson [passages.json]')
    data = json.loads(Path(sys.argv[2]).read_bytes()) if len(sys.argv) == 3 else None
    require(len(sys.argv) == 2 or isinstance(data, dict), 'invalid passages')
    for entry in resolve(Path(sys.argv[1]).read_bytes(), (ROOT / 'evidence.json').read_bytes(), data):
        print(json.dumps(entry, sort_keys=True, separators=(',', ':')))
