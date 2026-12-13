"""Two H.R. 7567 questions. Offline procedural evidence only."""
import json
import re
import sys
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent
QUEUE = '0421ed1dd84b43a0f7e4899072d896074ca2e78c8159c5e7f92fac1091890a81'
PIN = '1d3497849e9a4b27ec793debc0a22b103a8de76b91731fd49121fac16b64e794'
OFFERS = 'https://www.govinfo.gov/content/pkg/CREC-2026-04-29/html/CREC-2026-04-29-pt1-PgH3169.htm'
VOTES = 'https://www.govinfo.gov/content/pkg/CREC-2026-04-30/html/CREC-2026-04-30-pt1-PgH3299-3.htm'
REPORT = 'https://www.govinfo.gov/content/pkg/CRPT-119hrpt628/html/CRPT-119hrpt628.htm'
EH = 'https://www.govinfo.gov/content/pkg/BILLS-119hr7567eh/html/BILLS-119hr7567eh.htm'
# Positions in the bounded GovInfo text views, used only to preserve order.
CLOCK = {22207:'2350', 22424:'0000', 22669:'0010', 23560:'0050', 23832:'0100'}
PAGES = {22299:'H3269', 22459:'H3270', 23602:'H3277', 23752:'H3278', 23904:'H3279',
         584:'H3303', 731:'H3304', 1493:'H3305', 2166:'H3306'}
# printed number, offer, postponement, redesignation, roll marker, result clock
CASES = {'144': ('2', 22360, 22498, 715, 736, 1182),
         '146': ('20', 23638, 23787, 1676, 1695, 2145)}


def require(ok, reason):
    if not ok:
        raise ValueError('unresolved: ' + reason)


def hash_text(s):
    return sha256(s.encode()).hexdigest()


def page(pos):
    return PAGES[max(k for k in PAGES if k <= pos)]


def interval(pos):
    low = max(k for k in CLOCK if k < pos)
    high = min(k for k in CLOCK if k > pos)
    return dict(day_et='2026-04-29' if pos < 22424 else '2026-04-30',
                between_et=[CLOCK[low], CLOCK[high]], page=page(pos))


def selected(raw):
    require(sha256(raw).hexdigest() == QUEUE, 'frozen input drift')
    return {r['roll'][4:]: r for r in map(json.loads, raw.splitlines()) if r['roll'] in
            {'2026144', '2026146'}}


def sources():
    loc = {}
    for url, keys in [(OFFERS, 'offer2 offer20 offer22 post2 post20'),
                      (VOTES, 'roll144 roll146 roll147 end144 end146'),
                      (REPORT, 'printed2 printed8 printed20 printed22'),
                      (EH, 'eh4114 eh4115')]:
        loc.update(dict.fromkeys(keys.split(), url))
    for n in [*CLOCK, *PAGES, 1182, 2145]:
        loc['anchor'+str(n)] = OFFERS if n > 10000 else VOTES
    for n in CASES:
        loc['clerk'+n] = 'https://clerk.house.gov/Votes/2026'+n
    return loc


def section(s):
    require('SEC. ' in s, 'section absent')
    return 'SEC. ' + s.partition('SEC. ')[2]


def observe(parts):
    loc = sources()
    require(isinstance(parts, dict) and set(parts) == set(loc), 'incomplete passage set')
    text = {}
    for k, url in loc.items():
        obj = parts[k]
        require(isinstance(obj, dict) and obj.get('url') == url and isinstance(obj.get('s'), str)
                and obj['s'].strip(), 'wrong source or absent text ' + k)
        text[k] = ' '.join(obj['s'].split())
    for n, value in CLOCK.items():
        require(text['anchor'+str(n)] == '{time} '+value, 'clock drift')
    for n, value in PAGES.items():
        require(text['anchor'+str(n)] == '[[Page '+value+']]', 'page drift')
    hashes = {k: hash_text(v) for k, v in text.items()}
    evidence = {'sources': {k: dict(url=v, sha256=hashes[k]) for k, v in loc.items()},
                'prints': {}, 'offers': {}, 'questions': {}, 'clerks': {}}
    for num in ('2', '8', '20', '22'):
        print_text = text['printed'+num]
        match = re.fullmatch(num + r'\. An Amendment To Be Offered by Representative (\w+) of '
                             r'(\w+) or (?:His|Her) Designee, Debatable for 10 Minutes (.+)', print_text)
        require(match, 'report heading')
        body = match[3].replace('wildland- urban', 'wildland-urban')
        evidence['prints'][num] = dict(name=match[1], state=match[2], body=hash_text(body),
                                      section=hash_text(section(body)))
        if num == '8':
            continue
        floor = text['offer'+num]
        m = re.fullmatch(r'Amendment No\. (\d+) Offered by Mr\. (\w+) .*?consider amendment No\. '
                         r'(\d+) printed in part B of House Report 119-628\. Mr\. (\w+)\. (.+?) '
                         r'The text of the amendment is as follows: (.+)', floor)
        require(m and m[1] == m[3] == num and m[2].upper() == m[4], 'offer heading')
        evidence['offers'][num] = dict(number=num, presenter=m[2], designee='designee' in m[5],
                                      body=hash_text(m[6]))
        if num == '2':
            require("clause (iv) to read as follows: ``(vi) Trees" in m[6], 'clause labels changed')
        if num == '20':
            require(section(m[6]).startswith('SEC. 4114. '), 'wrong offered number')
            evidence['renumbered'] = hash_text(section(m[6]).replace('SEC. 4114.', 'SEC. 4115.', 1))
    for num, (printed, *_, stamp) in CASES.items():
        post = text['post'+printed]
        require('ayes appeared to have it' in post and 'I demand a recorded vote.' in post
                and post.endswith('will be postponed.') and
                '(Mr. '+evidence['offers'][printed]['presenter']+')' in post, 'postponement')
        header = text['clerk'+num]
        m = re.fullmatch(r'# Roll Call (\d+) \| Bill Number: H\. R\. 7567 Apr 30, 2026, '
                         r'(10):(\d\d) AM \| 119th Congress, 2nd Session Vote Question: (.+?) '
                         r'Amendment Author: (.+?) Vote Type: Recorded Vote Status: (Failed|Agreed to) '
                         r'VOTES Aye: (\d+) No: (\d+) present: 0 not voting: (\d+)', header)
        require(m and m[1] == num, 'Clerk header')
        evidence['clerks'][num] = dict(roll=m[1], time=m[2]+m[3], question=m[4], author=m[5],
            result=m[6], totals=list(map(int, m.groups()[-3:])))
        require(text['anchor'+str(stamp)] == '{time} '+m[2]+m[3], 'result clock')
        decision = 'rejected' if m[6] == 'Failed' else 'agreed to'
        require(text['end'+num].startswith('So the amendment was '+decision+'.'), 'result')
    for num in ('144', '146', '147'):
        q = text['roll'+num]
        m = re.fullmatch(r'Amendment No\. (\d+) Offered by Mr\. (\w+) .*?recorded vote on amendment '
                         r'No\. (\d+), printed in part B of House Report 119-628, offered by the '
                         r'gentleman from (\w+) \(Mr\. (\w+)\), on which further proceedings were '
                         r'postponed and on which the (ayes|noes) prevailed by voice vote\..*?'
                         r'A recorded vote was ordered\..*?were--ayes (\d+), noes (\d+), not voting '
                         r'(\d+), as follows: (?:\[\[Page H\d+\]\] )?\[Roll No\. (\d+)\]', q)
        require(m and m[1] == m[3] and m[2] == m[5] and m[10] == num, 'redesignation')
        evidence['questions'][num] = dict(printed=m[1], presenter=m[2], state=m[4],
            voice=m[6], totals=list(map(int, m.groups()[6:9])), roll=m[10])
    return evidence


def match(rows, e):
    result = []
    for num, (printed, offer, voice, start, marker, _) in CASES.items():
        r = rows[num]
        p, o = e['prints'][printed], e['offers'][printed]
        q, c = e['questions'][num], e['clerks'][num]
        require(r['measure'] == '119hr7567' and r['report'] == '119-628' and r['part'] == 'B'
                and r['printed'] == printed == o['number'] == q['printed'], 'wrong printed item')
        require(r['speaker'] == o['presenter'] == p['name'] == q['presenter']
                and p['state'] == q['state'] and not o['designee'], 'role mismatch')
        require(o['body'] == p['body'], 'different text')
        require(r['offered'] == interval(offer)['day_et'] and r['recorded'] == '2026-04-30',
                'wrong Eastern day')
        require(r['descriptor'] == c['author'] and r['question'] == c['question']
                and q['roll'] == c['roll'] == num and q['totals'] == c['totals']
                and q['voice'] == 'ayes', 'Clerk and Record disagree')
        if printed == '20':
            require(e['renumbered'] == e['sources']['eh4115']['sha256']
                    and e['prints']['8']['section'] == e['sources']['eh4114']['sha256']
                    and p['section'] != e['prints']['8']['section'], 'substituted section')
        result.append(dict(frozen=r, offer_issue='2026-04-29', offer=interval(offer),
            postponement=interval(voice), presenter=o['presenter'], preliminary_voice=q['voice'],
            text_sha256=o['body'], question_page=page(start), roll_page=page(marker),
            recorded_et=c['time'], recorded_result=c['result'], ayes=c['totals'][0],
            noes=c['totals'][1], present=0, not_voting=c['totals'][2],
            text_limit='instruction (iv), replacement (vi); construction unresolved' if printed == '2'
                       else 'offered 4114, House-engrossed 4115',
            state='offer and recorded question matched; member verification pending',
            proposal_credit=0, review_credit=0))
    control = e['offers']['22']
    require(control['designee'] and control['presenter'] == 'Grothman'
            and e['prints']['22']['name'] == 'Hageman'
            and control['body'] == e['prints']['22']['body']
            and e['questions']['147']['printed'] == '22', 'wrong control')
    return result


def replay(raw, receipt, parts=None):
    rows = selected(raw)
    require(sha256(receipt).hexdigest() == PIN, 'receipt drift')
    e = json.loads(receipt)
    if parts is not None:
        require(observe(parts) == e, 'source drift')
    return match(rows, e)


if __name__ == '__main__':
    require(len(sys.argv) in (2, 3), 'offers.py next.ndjson [passages.json]')
    parts = json.loads(Path(sys.argv[2]).read_bytes()) if len(sys.argv) == 3 else None
    require(len(sys.argv) == 2 or isinstance(parts, dict), 'invalid source bundle')
    for row in replay(Path(sys.argv[1]).read_bytes(), (ROOT/'evidence.json').read_bytes(), parts):
        print(json.dumps(row, sort_keys=True, separators=(',', ':')))
