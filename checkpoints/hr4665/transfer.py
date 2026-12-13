"""Bounded Part D adapter. Never read individual votes."""
from pathlib import Path
import sys
import json
import re
import argparse
from collections import Counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'stage-verifier'))
import verify as base
from verify import check, clean, enc, fp, digest, parse, page, body, TITLE, HEADING, Missing

FROZEN = 'b936733d696c6d81f7af79751231460c8d6725cfc1951ae8dde53a7437a4d682'
PILOT = frozenset('2023'+n for n in '462 463 484 489 498'.split())
PIN = 'b11baa55b6c7f5a5ff665dbd9c3cb323a08ecefd7606583baabdb489c9db56d3'
FIELDS = base.FIELDS - {'midnight'}


def cohort(raw):
    rows = {k:r for k,r in base.scope(raw).items() if
            (r['measure'], r['report'], r['part']) == ('118hr4665', '118-216', 'D')}
    frozen = b''.join(map(enc, rows.values()))
    check(len(rows) == 37 and digest(frozen) == FROZEN and
          frozen == (HERE/'frozen.ndjson').read_bytes(), 'freeze drift')
    return rows


def offered(s):
    floor = s['floor']
    check(not re.search(r'as modified|modification to|en bloc|amendment in the nature of|'
                        r'withdraw the amendment|amendment is modified', floor, re.I), 'stage variant')
    check(len(re.findall(HEADING, floor)) == 1, 'multiple offer headings')
    num, name, number, cite, opening, text, debate = parse(
        HEADING + r'.*?consider amendment No\. (\d+) printed (?:in )?(part [A-Z] of House Report '
        r'\d+-\d+)\. (.*?)The text of the amendment is as follows: (.+?) '
        r'(The Acting CHAIR\. Pursuant to House Resolution .+)', floor, 'offer boundary')
    check(num == number and name.upper() in opening and
          ('amendment at the desk' in opening or 'offer amendment No. '+num+' ' in opening),
          'floor designation')
    proxies = re.findall(r'as the designee of '+TITLE+r' ([\w-]+)', opening)
    delegated = re.findall(r'as the designee of the gentleman from ([\w ]+) \('+TITLE+r' ([\w-]+)\)', opening)
    proxies.extend(person for _,person in delegated)
    check(len(proxies) == int('designee' in opening), 'unclear designee')
    state, speaker, voice = parse(
        r'.*?The question is on the amendment offered by the gentle(?:man|woman) from '
        r'([\w ]+) \('+TITLE+r' ([\w-]+)\)\. The question was taken; and the Acting Chair '
        r'announced that the (ayes|noes) appeared to have it\..*?I demand a recorded vote\.'
        r'.*?further proceedings on the amendment offered by the .*? will be postponed\.',
        body(debate), 'postponement')
    check(speaker == name, 'postponement identity')
    start = page(s['offer_page'])
    # A page marker after the last instruction belongs to subsequent proceedings.
    pages = re.findall(r'\[\[Page (H\d+)\]\](?=\s*\S)', text.rstrip())
    if state == 'the Virgin Islands':
        state = 'Virgin Islands'
    return dict(number=num, presenter=name, state=state, voice=voice, citation=cite,
                delegated_state=delegated[0][0] if delegated else None, designee_for=proxies[0] if proxies else None, page=start,
                text_pages=[start]+pages, midnight=None, before=base.time(s['before']), after=base.time(s['after']), text_sha256=fp(body(text)))


def recorded(s):
    q = s['question']
    check(len(re.findall(HEADING, q)) == 1 and q.count('[Roll No.') == 1 and
          'The Clerk redesignated the amendment.' in q, 'ambiguous question')
    num, who, number, cite, state, speaker, voice, yes, no, present, absent, roll = parse(
        HEADING + r'.*?unfinished business is the demand for a recorded vote on amendment No\. '
        r'(\d+), printed in (part [A-Z] of House Report \d+-\d+),? offered by the '
        r'gentle(?:man|woman) from ([\w ]+) \('+TITLE+r' ([\w-]+)\), on which further proceedings '
        r'were postponed and on which the (ayes|noes) prevailed by voice vote\..*?'
        r'A recorded vote was ordered\..*?were--ayes (\d+), noes (\d+), '
        r"(?:answered ``present'' (\d+), )?not voting (\d+), as follows: \[Roll No\. (\d+)\]",
        body(q), 'recorded question')
    check(num == number and who == speaker, 'question identity')
    result, = parse(r'So the amendment was (agreed to|rejected)\.', s['result'], 'outcome')
    pages = re.findall(r'\[\[Page (H\d+)\]\]', q)
    return dict(number=num, presenter=who, state=state, voice=voice, citation=cite,
                totals=list(map(int, (yes, no, present or 0, absent))), roll=roll, result=result,
                time=base.time(s['at']), question_page=page(s['question_page']),
                roll_page=pages[-1] if pages else page(s['question_page']),
                result_page=page(s['result_page']))


def clerk(s):
    # Parse the four aggregate fields independently, preserving Present.
    header, yes, no, present, absent = parse(
        r'(# Roll Call .+? VOTES) Aye: (\d+) No: (\d+) present: (\d+) not voting: (\d+)',
        s, 'Clerk totals')
    roll, stamp, desc, status = parse(
        r'# Roll Call (\d+) \| Bill Number: H\. R\. 4665 Sep 28, 2023, (\d\d:\d\d [AP]M) '
        r'\| 118th Congress, 1st Session Vote Question: On Agreeing to the Amendment '
        r'Amendment Author: (.+?) Vote Type: Recorded Vote Status: (Failed|Agreed to) VOTES',
        header, 'Clerk identity')
    return dict(roll=roll, measure='118hr4665', session='1', question=base.ORDINARY,
                descriptor=desc, day='2023-09-28', time=base.datetime.strptime(stamp,'%I:%M %p').strftime('%H%M'),
                result='rejected' if status=='Failed' else 'agreed to',
                totals=list(map(int,(yes,no,present,absent))))


def extract(packet):
    if not isinstance(packet, dict) or FIELDS-set(packet):
        raise Missing('incomplete packet')
    check(set(packet)==FIELDS, 'unexpected input')
    if any(not isinstance(v,str) or not v.strip() for v in packet.values()):
        raise Missing('absent passage')
    s = {k:clean(v) for k,v in packet.items()}
    check(s['report_heading']=='PART D--TEXT OF AMENDMENTS TO H.R. 4665 MADE IN ORDER', 'part')
    for key in ['offer_bill','record_bill']:
        check(re.findall(r'H\.R\. (\d+)', s[key]) == ['4665'], 'bill')
    num, name, state, text = parse(
        r'(\d+)\. An Amendment To Be Offered by Representative ([\w-]+) of (.+?) '
        r'or (?:His|Her) Designee, Debatable for \d+ Minutes (.+)', s['report'], 'report heading')
    check('An Amendment To Be Offered' not in text and 'PART E--' not in text, 'report boundary')
    return dict(urls={k:v for k,v in s.items() if k.endswith('_url')},
                hashes={k:fp(v) for k,v in s.items() if not k.endswith('_url')},
                report=dict(number=num,name=name,state=state,part='D',bill='4665',text_sha256=fp(body(text))),
                offer=offered(s),question=recorded(s),clerk=clerk(s['clerk']),quote_spacing_only=False)


def compare(row, e):
    pages = e['offer']['text_pages']
    check([x if x.startswith('H') else 'H'+x for x in row['page'].split('-')] == pages, 'offer page range')
    # The shared matcher checks the start page after the complete range check.
    if e['offer']['delegated_state']:
        check(e['offer']['delegated_state'] == e['report']['state'], 'designee state')
    reasons = []
    try:
        base.match(dict(row,page=pages[0]), e)
    except ValueError as exc:
        reasons.append(str(exc))
    if e['question']['citation'] != e['offer']['citation']:
        reasons.append('offer and question cite different report parts')
    if e['offer']['text_sha256'] != e['report']['text_sha256'] and 'operative text differs' not in reasons:
        reasons.append('operative text differs')
    check(not reasons, ' / '.join(reasons))


def pinned():
    raw = (HERE/'evidence.json').read_bytes()
    check(digest(raw) == PIN, 'evidence drift')
    return json.loads(raw, object_pairs_hook=base.unique)


def shared_amendments(rows):
    by_amendment = {}
    for r in rows:
        by_amendment.setdefault(r['amendment'], set()).add(r['roll'])
    return {k for k,v in by_amendment.items() if len(v)>1}


def run(raw, packets=None, pilot_only=False):
    cohort_rows = cohort(raw)
    shared = shared_amendments(map(json.loads,raw.splitlines()))
    old_queue, _, _ = base.run(raw)
    prior = {r['roll']:r for r in old_queue}
    check(prior['2026149']['status']=='unresolved', 'lost earlier hold')
    observations = pinned()
    check(observations.keys() == cohort_rows.keys(), 'evidence coverage')
    targets = PILOT if pilot_only else set(cohort_rows)
    if packets is not None:
        check(isinstance(packets,dict) and set(packets)<=cohort_rows.keys(), 'packet scope')
    receipts = []
    for key, row in cohort_rows.items():
        item = prior[key]
        check(item['status']=='discovery', 'unexpected prior result')
        if key not in targets:
            continue
        item['phase'] = 'calibration' if key in PILOT else 'expansion'
        try:
            if packets is not None:
                if key not in packets:
                    raise Missing('no packet')
                e = extract(packets[key])
                check(e == observations[key], 'fresh passage drift')
            else:
                e = observations[key]
            check(row['amendment'] not in shared, 'multiple questions require procedural review')
            compare(row,e)
            item['status']='exact'
            receipts.append(dict(roll=key, amendment_inherited=row['amendment'],
                observation_sha256=digest(enc(e)), printed=e['report'], floor=e['offer'],
                recorded=e['question'], clerk=e['clerk'], sources=e['urls'],
                review_credit=0, proposal_credit=0))
        except Missing as exc:
            item.update(status='no_match',reason=str(exc))
        except ValueError as exc:
            item.update(status='unresolved',reason=str(exc))
    return old_queue, receipts


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('queue',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--fresh',type=Path)
    parser.add_argument('--pilot-only',action='store_true')
    args=parser.parse_args()
    packets=None
    if args.fresh:
        packets=json.loads(args.fresh.read_bytes(),object_pairs_hook=base.unique)
        check(isinstance(packets,dict),'bad packet bundle')
    data=args.queue.read_bytes()
    queue, receipts=run(data,packets,args.pilot_only)
    keys=cohort(data)
    subset=[r for r in queue if r['roll'] in keys]
    summary={'mode':'fresh H.R. 4665 passages' if args.fresh else 'pinned metadata',
             'all_484':Counter(r['status'] for r in queue),'review_credit':0,'proposal_credit':0}
    for phase, group in [('calibration',PILOT),('expansion',keys.keys()-PILOT)]:
        summary[phase]=Counter(r['status'] for r in subset if r['roll'] in group)
    args.out.mkdir(exist_ok=False)
    for file, rows in [('queue',queue),('part-d',subset),('accepted',receipts)]:
        (args.out/(file+'.ndjson')).write_bytes(b''.join(map(enc,rows)))
    (args.out/'summary.json').write_bytes(enc(summary))
    print(enc(summary).decode(),end='')


if __name__ == '__main__':
    main()
