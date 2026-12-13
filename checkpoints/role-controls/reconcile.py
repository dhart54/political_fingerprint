"""Offline evidence delta for six historical controls. Never changes reader inputs."""
import argparse
from datetime import date
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'role-inventory'))
import inventory
from ledger import check, code, digest, enc, eastern

PINS = "c606ca9debbe43fecc076b8338050ba0a6e0a59ba2cf8cf2399369e2fe20e4ca"
COUNTS = {'2023615':'029','2023616':'030','2026243':'005','2026244':'006'}
PDF = 'https://www.govinfo.gov/content/pkg/CREC-2023-11-07/pdf/CREC-2023-11-07-house.pdf'
ROOT = 'https://www.govinfo.gov/content/pkg/'


def cases():
    rows = [x for x in inventory.controls() if x['kind'] in ('bill','floor')]
    return {x.get('roll',x['measure']):x for x in rows}


def sha(text):
    return digest(text.encode())


def bill(c, p):
    package = 'BILLS-'+c['measure']+'ih'
    check(p['print_url']==ROOT+package+'/html/'+package+'.htm'
          and p['metadata_url']=='https://www.govinfo.gov/app/details/'+package, 'wrong print URL')
    num = c['measure'][5:]
    day = date.fromisoformat(c['day']).strftime('%B %d, %Y')
    check(c['stage']=='IH' and p['print'].startswith('[Congressional Bills 119th Congress]')
          and p['print'].endswith('[H.R. '+num+' Introduced in House (IH)]'), 'wrong stage')
    check(p['introduced'].startswith(day+' Mrs. Foushee (for herself, ')
          and ') introduced the following bill;' in p['introduced'], 'introduction')
    details = p['metadata']
    check(details.startswith('119th Congress ') and day+' Action '+p['introduced'][len(day)+1:] in details
          and 'Bill Number H.R. '+num+' Bill Version Introduced in House (IH)' in details,
          'date or bill mismatch')
    [_,cos] = details.split(' Sponsors Valerie P. Foushee(NC) Cosponsors ')
    check(len(cos.split('; '))==c['separate_cosponsor_labels'] and 'Foushee' not in cos,'role conflict')
    return dict(role_label='Valerie P. Foushee (NC)',field='Sponsors',document='IH',
                cosponsor_labels=c['separate_cosponsor_labels'],text_check='introduction_and_metadata')


def floor(c, p):
    old = c['measure']=='118hr4820'
    n, part, report = c['printed'], c['part'], c['report']
    pkg = 'CRPT-'+report.replace('-','hrpt')
    record = ROOT+'CREC-2026-07-15/html/CREC-2026-07-15-pt1-PgH'
    check(p['report_url']==ROOT+pkg+'/html/'+pkg+'.htm' and
          p['offer_url']==(PDF if old else record+'4480.htm') and
          p['question_url']==(PDF if old else record+'4523-3.htm'), 'source conflict')
    header = n+'. An Amendment To Be Offered by Representative Massie of Kentucky or '
    header += ('His' if old else 'a')+' Designee, Debatable for 10 Minutes '
    check(p['report'].startswith(header), 'report item')
    printed = p['report'][len(header):]
    heading = 'Amendment No. '+n+' Offered by Mr. Massie'
    if old:
        heading = heading.upper()
        report = report.replace('-','–')
    designation = f'amendment No. {n} printed in part {part} of House Report {report}'
    start = heading+' The Acting CHAIR. It is now in order to consider '+designation+'. Mr. MASSIE. '
    start += ('Mr.' if old else 'Madam')+' Chair, I have an amendment at the desk. '
    start += 'The Acting CHAIR. The Clerk will designate the amendment. The text of the amendment is as '
    start += 'fol\x02lows: ' if old else 'follows: '
    end = ' The Acting CHAIR. Pursuant to House Resolution '+('838' if old else '1423')
    end += ', the gentleman from Kentucky (Mr. '+('MASSIE' if old else 'Massie')
    end += ') and a Member opposed each will control 5 minutes.'
    check(p['offer'].startswith(start) and p['offer'].endswith(end), 'offer or delegation')
    offered = p['offer'][len(start):-len(end)]
    q = p['question']
    voice = 'ayes' if old else 'noes'
    prefix = heading+' The Acting CHAIR. The unfinished business is the demand for a recorded vote on '
    prefix += f'amendment No. {n}, printed in part {part} of House Report {report}'+('' if old else ',')
    prefix += ' offered by the gentleman from Kentucky (Mr. '+('MASSIE' if old else 'Massie')
    prefix += '), on which further proceedings were postponed and on which the '+voice
    prefix += ' prevailed by voice vote. The Clerk will redesignate the amendment. The Clerk redesignated the '
    prefix += 'amend\x02ment. RECORDED VOTE' if old else 'amendment. Recorded Vote'
    check(q.startswith(prefix+' The Acting CHAIR. A recorded vote has been demanded. A recorded vote was ordered.')
          and re.findall(r'\[Roll No\. (\d+)\]',q)==[c['roll'][4:]]
          and q.endswith('[Roll No. '+c['roll'][4:]+']'), 'wrong question')
    if printed==offered:
        comparison='exact'
    elif printed.replace('NO FUNDS FOR ISRAEL','no funds for israel')==offered:
        comparison='heading_case_hold'
    elif old and 'SEC. lll.' in offered and 'Sec. ___.' in printed:
        comparison='pdf_placeholder_and_word_break_hold'
    else:
        raise ValueError('unrecognized text difference')
    return dict(field='floor_declaration',role_label='Massie of Kentucky',voice_prevailed=voice,
                postponed=True,redesignated=True,report_body_sha256=sha(printed),
                floor_body_sha256=sha(offered),text_check=comparison)


def observe(c, packet):
    p = {k:' '.join(v.split()) for k,v in packet.items()}
    result = (bill if c['kind']=='bill' else floor)(c,p)
    result['sources'] = {k:v for k,v in p.items() if k.endswith('_url')}
    result['span_sha256'] = {k:sha(v) for k,v in p.items() if not k.endswith('_url')}
    return result


def verify_sponsor(c, node):
    [person] = node.findall('sponsors/item')
    expected = ('M001184','Thomas','Massie','KY') if c['kind']=='floor' else ('F000477','Valerie','Foushee','NC')
    check(tuple(person.findtext(k) for k in ('bioguideId','firstName','lastName','state'))==expected,
          'formal ID or identity conflict')
    check(all(x.findtext('bioguideId')!=expected[0] for x in node.findall('cosponsors/item')),
          'sponsor also listed as cosponsor')
    return expected[0]


def formal(c, data, approved_sha):
    check(digest(data)==approved_sha and c.get('status_sha256',approved_sha)==approved_sha, 'status fingerprint')
    b = ET.fromstring(data).find('bill')
    check(code(b)==c['measure'], 'parent')
    if c['kind']=='bill':
        check(c['stage']=='IH' and b.findtext('introducedDate')==c['day'], 'introduction day')
        return verify_sponsor(c,b)
    [a] = [x for x in b.findall('amendments/amendment') if code(x)==c['stage']]
    check(code(a.find('amendedBill'))==c['measure'] and a.findtext('chamber')=='House of Representatives'
          and eastern(a.findtext('submittedDate',''))==c['day'], 'amendment parent or date')
    check(a.findtext('description','').startswith(
        'An amendment numbered {printed} printed in Part {part} of House Report {report} '.format(**c)), 'designation')
    tag = 'A'+COUNTS[c['roll']]
    acts = a.findall('actions/actions/item')
    offers = [x for x in acts if x.findtext('text','').startswith('Amendment ('+tag+') offered by ')]
    check(len(offers)==1 and offers[0].findtext('actionDate')==c['day'] and
          re.fullmatch(r'Amendment \('+tag+r'\) offered by Mr\. Massie\. \(consideration: CR [H0-9, -]+; text: CR '
                       +c['page']+r'\)',offers[0].findtext('text')), 'offer conflict')
    votes = [(x,v) for x in acts for v in x.findall('recordedVotes/recordedVote')]
    check(votes and any('On agreeing to the Massie amendment ('+tag+')' in x.findtext('text','')
                        for x,v in votes), 'action conflict')
    for x,v in votes:
        check(x.findtext('actionDate')==eastern(v.findtext('date',''))==c['day'] and
              v.findtext('congress')==c['measure'][:3] and v.findtext('chamber')=='House' and
              v.findtext('sessionNumber')==('1' if c['day'][:4]=='2023' else '2') and
              v.findtext('rollNumber')==c['roll'][4:] and
              v.findtext('url')=='https://clerk.house.gov/evs/'+c['day'][:4]+'/roll'+c['roll'][4:]+'.xml',
              'recorded question')
    return verify_sponsor(c,a)


def replay(packets=None, directory=None):
    observations = json.loads(inventory.pinned(HERE/'observations.json',PINS))
    scope = cases()
    check(len(scope)==6 and scope.keys()==observations.keys(), 'scope')
    if packets is not None:
        check(scope.keys()==packets.keys(), 'incomplete packet')
    queue = []
    for key,c in scope.items():
        o = observations[key]
        if packets is not None:
            check(observe(c,packets[key])==o,'source passage drift '+key)
        mid = c['measure']
        filename = 'BILLSTATUS-'+mid+'.xml'
        requirements = ['sponsor_id']
        if c['kind']=='floor':
            requirements.append('confirm_clerk_and_status_against_frozen_projection')
            if o['text_check']!='exact':
                requirements.append(o['text_check'])
        else:
            requirements.append('independently_pin_status_digest')
        row = dict(key=key,measure=mid,stage=c['stage'],day=c['day'],prior=digest(enc(c)),
                   locator={f:c[f] for f in ('report','part','printed','page','roll') if f in c},
                   source='https://www.govinfo.gov/bulkdata/BILLSTATUS/'+mid[:3]+'/hr/'+filename,
                   expected_sha256=c.get('status_sha256'),needs=requirements,reader='withhold',
                   identity='unresolved',observation=digest(enc(o)))
        if directory and (directory/filename).is_file():
            # Local authorized handoff only. A supplied digest never enables reader promotion.
            approved = row['expected_sha256']
            try:
                if not approved:
                    pin = directory/(filename+'.sha256')
                    check(pin.is_file(),'missing approved digest')
                    approved = pin.read_text().strip()
                candidate = formal(c,(directory/filename).read_bytes(),approved)
                row.update(identity='candidate_for_review',candidate=candidate,checked_sha256=approved)
            except (ValueError,ET.ParseError) as exc:
                row.update(identity='conflict',reason=str(exc))
        queue.append(row)
    return b''.join(map(enc,queue))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--spans',type=Path)
    parser.add_argument('--handoff',type=Path)
    args=parser.parse_args()
    packets=json.loads(args.spans.read_bytes()) if args.spans else None
    result=replay(packets,args.handoff)
    if not args.handoff:
        check(result==(HERE/'queue.ndjson').read_bytes(),'queue drift')
    sys.stdout.buffer.write(result)
