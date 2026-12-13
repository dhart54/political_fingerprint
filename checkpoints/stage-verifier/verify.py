"""Offline pre-mark scanner for the fixed ordinary House amendment queue."""
import argparse
from collections import Counter
from datetime import date, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
INPUT = '0421ed1dd84b43a0f7e4899072d896074ca2e78c8159c5e7f92fac1091890a81'
PIN = '363090dbc198b26926204dacb21a67c0e28bd377d34c25602c3d4bce94232ab2'
FIELDS = set(('report_url report_heading report offer_url offer_bill offer_page before after '
              'midnight floor record_url record_bill question_page question result_page at '
              'result clerk_url clerk').split())
PAGE = r'\[\[Page H\d+\]\]'
TITLE = r'(?:Mr|Mrs|Ms|Miss)\.?'
HEADING = rf'Amendment No\. (\d+) Offered by {TITLE} ([\w-]+)'
ORDINARY = 'On Agreeing to the Amendment'


def digest(b):
    return sha256(b).hexdigest()


def fp(text):
    return digest(text.encode())


def enc(data):
    return (json.dumps(data, sort_keys=True, separators=(',', ':'))+'\n').encode()


def clean(s):
    return ' '.join(s.split())


class Missing(ValueError):
    pass


def check(ok, why):
    if not ok:
        raise ValueError(why)


def scope(raw):
    check(digest(raw) == INPUT, 'queue drift')
    selected = [r for r in map(json.loads, raw.splitlines())
                if r['route'] == 'locate' and r['printed'] and r.get('page')
                and r.get('report') and r['question'] == ORDINARY]
    rows = {r['roll']: r for r in selected}
    check(len(selected) == len(rows) == 484, 'scope drift')
    return rows


def parse(pattern, text, why):
    m = re.fullmatch(pattern, text)
    check(m, why)
    return m.groups()


def time(marker):
    value, = parse(r'\{time\} (\d{4})', marker, 'clock')
    datetime.strptime(value, '%H%M')
    return value


def page(marker):
    val, = parse(r'\[\[Page (H\d+)\]\]|\[Pages (?:H\d+)-H\d+\]', marker, 'page')
    return val or marker.split()[1].split('-')[0]


def issue(url):
    day, = parse(r'https://www\.govinfo\.gov/content/pkg/CREC-(\d{4}-\d\d-\d\d)/html/'
                 r'CREC-\1-pt\d+-PgH\d+(?:-\d+)?\.htm', url, 'Record locator')
    return date.fromisoformat(day)


def body(s):
    return clean(re.sub(PAGE, ' ', s))


def typography(s):
    # Diagnostic only. Never accept a mismatch via this comparison.
    return s.replace("`` `", "```").replace("' ''", "'''")


def offer(s):
    floor = s['floor']
    check(not re.search(r'as modified|modification to|en bloc|amendment in the nature of|'
                        r'withdraw the amendment', floor, re.I), 'nonordinary floor stage')
    check(len(re.findall(HEADING, floor)) == 1, 'ambiguous offer')
    num, who, number, citation, opening, operative, debate = parse(
        HEADING + r'.*?consider amendment No\. (\d+) printed in (.*?)\. (.*?)'
        r'The text of the amendment is as follows: (.+?) '
        r'(The Acting CHAIR\. Pursuant to House Resolution .+)', floor, 'offer boundary')
    check(num == number and who.upper() in opening and 'amendment at the desk' in opening,
          'floor designation')
    proxy = re.findall(r'as the designee of '+TITLE+r' ([\w-]+)', opening)
    check(len(proxy) == int('designee' in opening), 'ambiguous designee')
    state, speaker, voice = parse(
        r'.*?The question is on the amendment offered by the gentle(?:man|woman) from '
        r'([\w ]+) \('+TITLE+r' ([\w-]+)\)\. The question was taken; and the Acting Chair '
        r'announced that the (ayes|noes) appeared to have it\..*?I demand a recorded vote\.'
        r'.*?further proceedings on the amendment offered by the .*? will be postponed\.',
        body(debate), 'postponement')
    check(speaker == who, 'voice speaker')
    return dict(number=num, presenter=who, state=state, voice=voice, citation=citation,
                designee_for=proxy[0] if proxy else None), body(operative)


def question(s):
    q = s['question']
    check(len(re.findall(HEADING, q)) == 1 and '[Roll No.' in q and
          'The Clerk redesignated the amendment.' in q, 'redesignation')
    num, who, number, citation, state, speaker, voice, yes, no, absent, roll = parse(
        HEADING + r'.*?unfinished business is the demand for a recorded vote on amendment No\. '
        r'(\d+), printed in (.*?), offered by the gentle(?:man|woman) from ([\w ]+) '
        r'\('+TITLE+r' ([\w-]+)\), on which further proceedings were postponed and on which '
        r'the (ayes|noes) prevailed by voice vote\..*?A recorded vote was ordered\..*?'
        r'were--ayes (\d+), noes (\d+), not voting (\d+), as follows: \[Roll No\. (\d+)\]',
        body(q), 'recorded question')
    check(num == number and who == speaker, 'recorded speaker or number')
    result, = parse(r'So the amendment was (agreed to|rejected)\.', s['result'], 'result')
    pages = re.findall(r'\[\[Page (H\d+)\]\]', q)
    return dict(number=num, presenter=who, state=state, voice=voice, citation=citation,
                totals=list(map(int, (yes, no, absent))), roll=roll, result=result,
                time=time(s['at']), question_page=page(s['question_page']),
                roll_page=pages[-1] if pages else page(s['question_page']),
                result_page=page(s['result_page']))


def clerk(text):
    roll, bill, day, congress, session, question_text, author, status, yes, no, absent = parse(
        r'# Roll Call (\d+) \| Bill Number: H\. R\. (\d+) (.+?) \| (\d+)th Congress, '
        r'([12])(?:st|nd) Session Vote Question: (.+?) Amendment Author: (.+?) '
        r'Vote Type: Recorded Vote Status: (Failed|Agreed to) VOTES Aye: (\d+) No: (\d+) '
        r'present: 0 not voting: (\d+)', text, 'Clerk header')
    stamp = datetime.strptime(day, '%b %d, %Y, %I:%M %p')
    return dict(roll=roll, measure=congress+'hr'+bill, session=session, question=question_text,
                descriptor=author, day=stamp.date().isoformat(), time=stamp.strftime('%H%M'),
                result='rejected' if status == 'Failed' else 'agreed to',
                totals=list(map(int, (yes, no, absent))))


def extract(packet):
    if not isinstance(packet, dict) or FIELDS-set(packet):
        raise Missing('incomplete source packet')
    check(set(packet) == FIELDS, 'unexpected fields')
    if any(not isinstance(v, str) or (not v.strip() and k != 'midnight') for k,v in packet.items()):
        raise Missing('empty passage')
    s = {k: clean(v) for k,v in packet.items()}
    num, name, state, operative = parse(
        r'(\d+)\. An Amendment To Be Offered by Representative ([\w-]+) of (.+?) '
        r'or (?:His|Her) Designee, Debatable for \d+ Minutes (.+)', s['report'], 'report item')
    part, bill = parse(r'(?:PART ([A-Z])--)?TEXT OF AMENDMENTS TO H\.R\. (\d+) MADE IN ORDER',
                       s['report_heading'], 'report part')
    for field in ['offer_bill', 'record_bill']:
        check(re.findall(r'H\.R\. (\d+)', s[field]) == [bill], 'wrong bill')
    o, text = offer(s)
    printed = body(operative)
    o.update(page=page(s['offer_page']), before=time(s['before']), after=time(s['after']),
             midnight=time(s['midnight']) if s['midnight'] else None, text_sha256=fp(text))
    return dict(urls={k:s[k] for k in FIELDS if k.endswith('_url')},
                hashes={k:fp(v) for k,v in s.items() if not k.endswith('_url')},
                report=dict(number=num, name=name, state=state, part=part, bill=bill,
                            text_sha256=fp(printed)), offer=o, question=question(s),
                clerk=clerk(s['clerk']), quote_spacing_only=(
                    printed != text and typography(printed) == typography(text)))


def match(r, e):
    p, o, q, c, u = (e[k] for k in ('report','offer','question','clerk','urls'))
    package = 'CRPT-'+r['report'].replace('-', 'hrpt')
    check(u['report_url'] == f'https://www.govinfo.gov/content/pkg/{package}/html/{package}.htm'
          and u['clerk_url'] == 'https://clerk.house.gov/Votes/'+r['roll'], 'wrong locator')
    day = issue(u['offer_url'])
    check(o['before'] < o['after'], 'clock interval crosses midnight or is reversed')
    if o['midnight'] is not None:
        check(o['midnight'] == '0000' and o['after'] < '1200', 'midnight anchor')
        day += timedelta(days=1)
    check(day.isoformat() == r['offered'] and o['page'] == r['page'], 'offer day or page')
    check(issue(u['record_url']).isoformat() == c['day'] == r['recorded'], 'recorded day')
    check(p['part'] == r['part'] and 'hr'+p['bill'] == r['measure'][3:], 'report part or bill')
    citation = ('part '+p['part']+' of ' if p['part'] else '')+'House Report '+r['report']
    check(p['number'] == o['number'] == q['number'] == r['printed']
          and o['citation'] == q['citation'] == citation, 'printed number or report')
    check(o['voice'] == q['voice'] and o['presenter'] == q['presenter'] == r['speaker']
          and o['state'] == q['state'], 'redesignation or voice mismatch')
    if o['designee_for']:
        check(o['designee_for'] == p['name'] and o['presenter'] != p['name'], 'wrong designee')
    else:
        check(o['presenter'] == p['name'] and o['state'] == p['state'], 'unproved role')
    expected = o['presenter']+' of '+o['state']+(' Part '+p['part'] if p['part'] else '')
    check(c['descriptor'] == r['descriptor'] == expected+' Amendment No. '+p['number']
          and c['measure'] == r['measure'] and c['session'] == r['session']
          and c['question'] == r['question'] == ORDINARY, 'Clerk identity')
    check(q['roll'] == c['roll'] == r['roll'][4:] and
          all(q[k] == c[k] for k in ('totals','time','result')), 'Clerk result')
    check(p['text_sha256'] == o['text_sha256'],
          'nested quote spacing differs' if e['quote_spacing_only'] else 'operative text differs')


def pinned():
    raw = (ROOT/'evidence.json').read_bytes()
    check(digest(raw) == PIN, 'pilot evidence drift')
    return json.loads(raw)


def run(raw, packets=None, extra=()):
    rows, baseline = scope(raw), pinned()
    pilot = {k for k,r in rows.items() if r['measure'] == '119hr7567'}
    check(pilot == set(baseline) and len(pilot) == 6, 'pilot drift')
    targets = pilot | set(extra)
    check(targets <= rows.keys(), 'outside frozen population')
    if packets is not None:
        check(isinstance(packets, dict) and set(packets) <= targets, 'unexpected packet')
    else:
        check(not extra, 'additional cases require fresh input')
    queue, accepted, observations = [], [], {}
    for key, row in rows.items():
        entry = dict(roll=key, measure=row['measure'], report=row['report'], part=row['part'],
                     printed=row['printed'], status='discovery', proposal_credit=0, review_credit=0)
        queue.append(entry)
        if key not in targets:
            continue
        try:
            if packets is None:
                e = baseline[key]
            else:
                if key not in packets:
                    raise Missing('no packet')
                e = extract(packets[key])
            observations[key] = e
            match(row, e)
            if key not in baseline:
                entry['status'] = 'candidate_exact_pending_source_review'
                continue
            check(e == baseline[key], 'source drift')
            entry['status'] = 'exact'
            accepted.append(dict(frozen=row, offer_issue=issue(e['urls']['offer_url']).isoformat(),
                                 offer=e['offer'], printed_role=e['report'], question=e['question'],
                                 clerk=e['clerk'], sources=e['urls'], observation_sha256=digest(enc(e)),
                                 proposal_credit=0, review_credit=0))
        except Missing as exc:
            entry.update(status='no_match', reason=str(exc))
        except ValueError as exc:
            entry.update(status='unresolved', reason=str(exc))
    return queue, accepted, observations


def unique(pairs):
    d = dict(pairs)
    check(len(d) == len(pairs), 'duplicate source key')
    return d


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('queue', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('--fresh', type=Path)
    parser.add_argument('--also', action='append', default=[])
    args = parser.parse_args()
    packets = None
    if args.fresh:
        packets = json.loads(args.fresh.read_bytes(), object_pairs_hook=unique)
        check(isinstance(packets, dict), 'invalid fresh bundle')
    queue, accepted, obs = run(args.queue.read_bytes(), packets, args.also)
    args.out.mkdir(exist_ok=False)
    for name, entries in [('queue',queue), ('accepted',accepted)]:
        (args.out/(name+'.ndjson')).write_bytes(b''.join(map(enc, entries)))
    (args.out/'observations.json').write_bytes(enc(obs))
    summary = dict(mode='fresh passages' if args.fresh else 'pinned observations',
                   counts=Counter(x['status'] for x in queue), scope=len(queue),
                   reviewed_delta=0, proposal_delta=0)
    (args.out/'summary.json').write_bytes(enc(summary))
    print(enc(summary).decode(), end='')


if __name__ == '__main__':
    main()
