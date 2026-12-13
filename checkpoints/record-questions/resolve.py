"""Four frozen House questions. No member inputs or network access."""
from datetime import datetime
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
QUEUE = '0421ed1dd84b43a0f7e4899072d896074ca2e78c8159c5e7f92fac1091890a81'
PINS = 'cad66aefbe4137b3df9d642ef9cfda6a8d67ddd3ffc49bc5843b919eb0db00e5'
# roll, offer, forum, question pages, Eastern result time, aye/no/not voting
QUESTIONS = {
    '2023311': ('norman', 'Committee of the Whole', 'H3562-H3563', '2229', 216, 216, 7),
    '2023312': ('norman', 'House de novo', 'H3563', '2238', 214, 213, 6),
    '2025247': ('mace', 'Committee of the Whole', 'H4217', '1657', 227, 201, 9),
    '2026150': ('scholten', 'Committee of the Whole', 'H3307-H3308', '1052', 233, 194, 8),
}
# Offer issue, text page, postponed voice procedure page, engrossed section
OFFERS = {
    'norman': ('2023-07-13', 'H3534', 'H3535', '570F'),
    'mace': ('2025-09-10', 'H4180', 'H4181', '549K'),
    'scholten': ('2026-04-29', 'H3287', 'H3288', '7125'),
}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def frozen(raw):
    need(digest(raw) == QUEUE, 'frozen queue drift')
    rows = [json.loads(line) for line in raw.splitlines()]
    selected = {r['roll']: r for r in rows if r['roll'] in QUESTIONS}
    need(selected.keys() == QUESTIONS.keys(), 'missing question')
    return selected


def extract(rows, spans):
    """Validate transient, bounded official passages and return only fingerprints."""
    s = {key: ' '.join(v['s'].split()) for key, v in spans.items()}
    for key in ('norman', 'mace'):
        body = s[key + '_body']
        need(s[key].endswith(body) and body == s[key + '_eh'], 'body mismatch')
    need(s['definition'] in s['scholten'] and s['definition'] == s['definition_eh'],
         'definition mismatch')
    need(s['scholten'].endswith(s['research']) and s['research'].endswith('.')
         and s['research'][:-1] + ';' == s['research_eh'], 'research clause mismatch')
    need('as the designee of Mr. Neguse' in s['scholten']
         and s['scholten'].count('Page 430') == 3
         and 'Page 431, strike lines 15 through 25' in s['scholten']
         and "Strike ``Page 430'' each time it appears, and insert ``Page 431''." in s['change']
         and 'There was no objection.' in s['change']
         and 'The amendment is modified.' in s['change']
         and 'as modified' in s['scholten_voice'], 'modified text not established')
    need('119-22' in s['rule'] and '9 termined by the Secretary.’’; and' in s['floor']
         and '13 project’’;' in s['floor'] and '15 (A) in paragraph (2)' in s['floor'],
         'wrong print')
    need('clause 6(h) of rule XVIII' in s['q312']
         and 'Delegates and the Resident Commissioner were decisive' in s['q312']
         and 'put the question to the House de novo' in s['q312']
         and 'That result has since been rejected by the House.' in s['resume'],
         'missing de novo bridge')
    for roll, (key, _, _, time, aye, no, absent) in QUESTIONS.items():
        row = rows[roll]
        num = roll[4:]
        q, end, clerk = (s[p + num] for p in ('q', 'end', 'clerk'))
        issue = OFFERS[key][0]
        need('CREC-' + issue + '/' in spans[key]['url']
             and 'CREC-' + row['recorded'] + '/' in spans['q' + num]['url']
             and spans['clerk' + num]['url'] == 'https://clerk.house.gov/Votes/' + roll,
             'locator mismatch')
        heading = 'Amendment No. ' + row['printed'] + ' Offered by '
        need(s[key].startswith(heading) and row['report'] in s[key]
             and row['speaker'] in q and (num == '312' or q.startswith(heading)),
             'wrong offer')
        voice = 'noes' if key == 'scholten' else 'ayes'
        need(voice + ' appeared to have it' in s[key + '_voice']
             and 'will be postponed' in s[key + '_voice'], 'voice stage')
        need(q.endswith('[Roll No. ' + num + ']')
             and f'ayes {aye}, noes {no}, not voting {absent},' in q, 'Record roll')
        result = 'rejected' if num == '311' else 'agreed to'
        need(end.startswith('{time} ' + time + ' So the amendment was ' + result + '.'),
             'Record outcome')
        date = datetime.strptime(row['recorded'] + time, '%Y-%m-%d%H%M')
        status = 'Failed' if num == '311' else 'Agreed to'
        for field in ('Roll Call ' + num + ' | Bill Number: H. R. ' + row['measure'][5:],
                      date.strftime('%b %d, %Y, %I:%M %p'), row['descriptor'],
                      'Vote Question: ' + row['question'] + ' Amendment Author:',
                      'Recorded Vote Status: ' + status,
                      f'Aye: {aye} No: {no} present: 0 not voting: {absent}'):
            need(field in clerk, 'Clerk mismatch ' + field)
    s['modified'] = s['scholten'].replace('Page 430', 'Page 431')
    return {k: dict(url=spans[k if k != 'modified' else 'scholten']['url'],
                    sha256=digest(v.encode())) for k, v in s.items()}


def resolve(raw, pins, spans=None):
    rows = frozen(raw)
    need(digest(pins) == PINS, 'evidence drift')
    evidence = json.loads(pins)
    if spans is not None:
        need(isinstance(spans, dict) and set(spans) == set(evidence) - {'modified'},
             'no match: incomplete or unexpected passage set')
        for name, span in spans.items():
            need(isinstance(span, dict) and set(span) == {'url', 's'}
                 and isinstance(span['s'], str) and span['s'].strip(),
                 'no match: missing passage ' + name)
            need(span['url'] == evidence[name]['url'], 'wrong source ' + name)
        need(extract(rows, spans) == evidence, 'source drift')
    for roll, (key, forum, pages, time, aye, no, absent) in QUESTIONS.items():
        row = rows[roll]
        issue, page, voice_page, section = OFFERS[key]
        num = roll[4:]
        proof = [key, key + '_voice', 'q' + num, 'end' + num, 'clerk' + num]
        if key == 'scholten':
            proof += ['change', 'rule', 'floor', 'modified', 'definition', 'definition_eh',
                      'research', 'research_eh']
            route = 'retain modification and designee; use previous issue for overnight offer'
        else:
            proof += [key + '_body', key + '_eh']
            if key == 'norman':
                proof += ['resume', 'q312' if num == '311' else 'q311',
                          'end312' if num == '311' else 'end311']
                route = 'keep both questions linked; only House result controls'
            else:
                route = 'missing page recovered from offer heading and text'
        yield dict(frozen=row, record_issue=issue, offer_page=page, voice_page=voice_page,
                   voice_before_postponement='noes' if key == 'scholten' else 'ayes',
                   de_novo_voice='ayes' if num == '312' else None,
                   supersedes='2023311' if num == '312' else None,
                   superseded_by='2023312' if num == '311' else None,
                   forum=forum, recorded_pages=pages, eastern_time=time,
                   ayes=aye, noes=no, present=0, not_voting=absent,
                   result='rejected, superseded' if num == '311' else 'agreed to',
                   house_engrossed_section=section, route_note=route, evidence_keys=proof,
                   operative_sha256=evidence['modified' if key == 'scholten' else key]['sha256'],
                   state='question matched; member verification pending',
                   proposal_credit=0, review_credit=0)


if __name__ == '__main__':
    if len(sys.argv) not in (2, 3):
        raise SystemExit('resolve.py next.ndjson [official-spans.json]')
    source = json.loads(Path(sys.argv[2]).read_bytes()) if len(sys.argv) == 3 else None
    if len(sys.argv) == 3:
        need(isinstance(source, dict), 'invalid source bundle')
    for item in resolve(Path(sys.argv[1]).read_bytes(), (HERE / 'evidence.json').read_bytes(), source):
        print(json.dumps(item, sort_keys=True, separators=(',', ':')))
