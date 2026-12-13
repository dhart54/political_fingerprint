"""Question-level triage only. No assumption that code, order and printed number coincide."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
QUEUE = '0421ed1dd84b43a0f7e4899072d896074ca2e78c8159c5e7f92fac1091890a81'
CLERK = 'd45908f0bd93782e736cbd082ccb95958815d8cf39d8e533c88a580f526e3829'
SCOPE = '9262bfcb052bf1f86bd3e077b5a71415bb2a6a24d0f38b6f1c68d7c43f2c351f'
PINS = '518a83ade4b226c0a8e5b4f07d6a5fdb1cc7655ce1637f1fb011e4be5bcc5283'
PKG = 'https://www.govinfo.gov/content/pkg/'
REPORT = PKG+'CRPT-118hrpt30/html/CRPT-118hrpt30.htm'
DAY1 = PKG+'CREC-2023-03-29/html/CREC-2023-03-29-pt1-PgH1542.htm'
DAY2 = PKG+'CREC-2023-03-30/html/CREC-2023-03-30-pt1-PgH1668.htm'
PDF = PKG+'CREC-2023-03-30/pdf/CREC-2023-03-30.pdf'
ROLL_PAGES = '1597 1598 1598 1599 1600 1600 1601 1672 1673 1674 1674 1675 1676 1676'.split()


def check(test, reason):
    if not test:
        raise ValueError(reason)


def fingerprint(s):
    return sha256(s.encode() if isinstance(s,str) else s).hexdigest()


def enc(data):
    return (json.dumps(data,sort_keys=True,separators=(',',':'))+'\n').encode()


def scope(directory):
    raw=(directory/'out/next.ndjson').read_bytes()
    clerk=(directory/'clerk.json').read_bytes()
    check(fingerprint(raw)==QUEUE and fingerprint(clerk)==CLERK,'bootstrap drift')
    flagged=[s for s in raw.splitlines(True) if json.loads(s)['route']=='reconcile']
    selected=b''.join(s for s in flagged if json.loads(s)['measure']=='118hr1')
    check(len(flagged)==55 and fingerprint(selected)==SCOPE and
          selected==(ROOT/'scope.ndjson').read_bytes(),'scope drift')
    rows={x['roll']:x for x in map(json.loads,selected.splitlines())}
    check(set(rows)=={str(i) for i in range(2023167,2023181)},'roll set')
    source=json.loads(clerk)
    return rows,{k:source[k] for k in rows}


def bind(r,c):
    key=r['roll']
    check(r['question']==c['official_question']=='On Agreeing to the Amendment'
          and c['official_xml_measure']=='H R 1' and c['roll_key']=='118-1:'+key[4:]
          and r['measure']=='118hr1' and r['part']=='B' and r['report']=='118-30','wrong action')
    check(c['url']==r['xml'] and c['xml_sha256']==r['xml_sha']
          and c['page']=='https://clerk.house.gov/Votes/'+key,'wrong Clerk source')
    check(c['amendment_author']==r['descriptor'] and c['amendment_num_raw']==r['clerk_order'],
          'Clerk mismatch')
    person,part=r['descriptor'].split(' Part B Amendment No. ')
    check(part==r['printed'] and person.split(' of ')[0]==r['speaker'],'designation conflict')
    return person


def observe(r,c,p):
    who=bind(r,c)
    name,state=who.split(' of ')
    num=r['printed']
    pdf=num in {'31','34'}
    check(p['report_url']==REPORT and p['offer_url']==(
          PDF if pdf else DAY1 if r['offered']=='2023-03-29' else DAY2)
          and p['question_url']==(DAY1 if r['recorded']=='2023-03-29' else DAY2),'wrong issue')
    report,offer,question=(' '.join(p[k].split()) for k in ('report','offer','question'))
    header,printed=report.split(' Designee, Debatable for 10 Minutes ')
    m=re.fullmatch(num+r'\. An Amendment To Be Offered by Representative (.+) or (His|Her)',header)
    check(m,'report number')
    named=m[1]
    title=r'(?:Mrs|Ms|Mr)\.'
    actor=title+' '+re.escape(name)
    heading='Amendment No. '+num+' Offered by '+actor+'(?: of '+state+')?'
    chair=r' The Acting CHAIR(?: \(Mr\. \w+\))?\. '
    chair_id=r'the gentle(?:woman|man) from '+state+r' \('+actor+r'\)'
    opening,rest=offer.split(' The Acting CHAIR. The Clerk will designate the amendment. ')
    declaration=re.fullmatch(heading+chair+'It is now in order to consider amendment No. '+num+
        r' printed in part B of House Report 118'+('–' if pdf else '-')+
        r'30\. '+actor+'(?: of '+state+r')?\. (?:Mr\.|Madam) Chair(?:man)?, (.+)',opening,re.I)
    check(declaration,'offer heading')
    words=declaration[1]
    if named!=who:
        check(named=='Feenstra of Iowa' and who=='Westerman of Arkansas' and words==
              'I rise as the designee of the gentleman from Iowa (Mr. Feenstra), and I have an amendment at the desk.',
              'unproved delegation')
        presentation='explicit_designee'
    else:
        check(words in {'I have an amendment at the desk.',
              'I have an amendment at the desk that has been approved by the Rules Committee.',
              'I have an amendment at the desk as approved by the House Rules Committee.',
              'I rise to speak on my amendment.',
              'I rise in support of the amendment and ask for its immediate consideration.'},'speaker conflict')
        presentation='report_named_presenter'
    intro='The text of the amendment is as '+('fol\x02lows: ' if pdf else 'follows: ')
    body,control=rest.split(' The Acting CHAIR. Pursuant to House Resolution 260, ')
    check(body.startswith(intro) and re.fullmatch(chair_id+
          r' and a Member opposed each will control 5 minutes\.',control,re.I),'chair conflict')
    offered=body[len(intro):]
    q=re.sub(r' \[\[Page H\d+\]\] ',' ',question).replace('118- 30','118-30')
    event=re.fullmatch(heading+chair+'The unfinished business is the demand for a recorded vote on amendment No. '+
        num+r',? printed in part B of House Report 118-30 offered by '+chair_id+
        r',? on which further proceedings were postponed and on which the (ayes|noes) prevailed by voice vote\. '
        r'The Clerk will redesignate the amendment\. The Clerk redesignated the amendment\. Recorded Vote '
        r'The Acting CHAIR\. A recorded vote has been demanded\. A recorded vote was ordered\. '
        r'(?:The Acting CHAIR\. This (?:will be|is) a 2-minute vote\. )?The vote was taken by electronic device, '
        r'and there were--ayes \d+, noes \d+, not voting \d+, as follows: \[Roll No\. '+r['roll'][4:]+r'\]',q)
    check(event,'recorded question mismatch')
    if printed==offered:
        text='exact'
    elif pdf:
        text='pdf_layout_hold'
    elif num=='7' and printed.replace('15-year','15- year')==offered:
        text='15-year_spacing_hold'
    elif num=='11' and printed.replace('110- 114)','110-114)')==offered:
        text='110-114_spacing_hold'
    else:
        raise ValueError('text conflict')
    return dict(report_named=named,presenter=who,presentation=presentation,voice=event[1],
                postponed=True,redesignated=True,text=text,report_body=fingerprint(printed),
                offered_body=fingerprint(offered),report_url=REPORT,offer_url=p['offer_url'],
                question_url=p['question_url'],roll_page='H'+ROLL_PAGES[int(r['roll'][4:])-167],
                spans=list(map(fingerprint,[report,offer,question])))


def run(directory, packets=None):
    rows,clerk=scope(directory)
    data=(ROOT/'proof.json').read_bytes()
    check(fingerprint(data)==PINS,'changed observations')
    previous=json.loads(data)
    check(previous.keys()==rows.keys(),'proof scope')
    if packets is not None:
        check(packets.keys()==rows.keys(),'missing or foreign packet')
    tasks={}
    result=[]
    for key,r in rows.items():
        c=clerk[key]
        p=previous[key]
        if packets is not None:
            check(observe(r,c,packets[key])==p,'changed evidence '+key)
        check(bind(r,c)==p['presenter'],'presenter conflict')
        check((p['offered_body']==p['report_body'])==(p['text']=='exact'),'text status')
        check(r['flags']==['sequence-conflict','offer-sequence-conflict'],'flag drift')
        task=tasks.setdefault('status',dict(source=r['status'],sha256=r['status_sha'],
            purpose='compare separate offer and disposition codes, parent, printed designation, recorded roll and sponsor ID',
            rolls=[]))
        check(task['sha256']==r['status_sha'] and task['source']==r['status'],'different snapshot')
        task['rolls'].append(key)
        if p['text']!='exact':
            group='pdf' if p['text']=='pdf_layout_hold' else 'spacing'
            tasks.setdefault(group,dict(source=p['offer_url'],report=REPORT,
                 purpose='independent review of original typography',rolls=[]))['rolls'].append(key)
        result.append(dict(roll=key,clerk=c['page'],clerk_order=r['clerk_order'],printed=r['printed'],
            question=r['question'],stage='Committee of the Whole amendment disposition',
            action='recorded question matched',offer_day=r['offered'],recorded_day=r['recorded'],
            offer_locator=r['page'],roll_page=p['roll_page'],report_named=p['report_named'],
            presenter=p['presenter'],presentation=p['presentation'],voice=p['voice'],
            text=p['text'],amendment_inherited=r['amendment'],holds=r['flags'],
            formal_role='unverified',proof_sha256=fingerprint(enc(p)),reader='withhold',review_credit=0))
    return {'questions.ndjson':b''.join(map(enc,result)), 'tasks.json':enc(tasks)}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('bootstrap',type=Path)
    parser.add_argument('--packets',type=Path)
    args=parser.parse_args()
    for name,body in run(args.bootstrap,json.loads(args.packets.read_bytes()) if args.packets else None).items():
        check(body==(ROOT/name).read_bytes(),name+' drift')
    print('14 recorded questions, 10 matching bodies, 4 text holds, 14 status holds, 0 promotions')
