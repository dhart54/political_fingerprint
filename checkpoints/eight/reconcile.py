"""Reconcile distinct printed, offered, recorded and House-engrossed stages offline."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hr1'))
from energy import check, enc, fingerprint, QUEUE, CLERK, PKG

SCOPE='b427c7f8741f28aaea7f24f672780b0dca6f11e387c4a3bcbbbdd327e07c0c8b'
PRIOR='cbddd19d2d701d474074077bea92552a4581c1f92b431434498287e9478764d6'
ENERGY='f0368b6e2a6b96aa4ce93d136bbcd21a6d267cfb42bf90e32b72325bd7e95ca5'
PINS='b0ba7a35fe4709be3642d546d5481165eb79a475517b7b01c34fda4225711235'
# Report item, offer heading, roll marker, disposition, House-engrossed section.
PAGES={
    '2025231':('27','3815','3823','3824',None),
    '2025232':('28','3816','3824','3825',None),
    '2025233':('29','3817','3825','3825',None),
    '2025234':('30','3818','3825','3826',None),
    '2025247':('15','4180','4217','4217','549K'),
    '2025250':('7','4120','4219','4219',None),
    '2025251':('9','4122','4219','4220','324'),
    '2025252':('11','4125','4220','4221','1733G'),
}


def pinned(path,sha):
    data=path.read_bytes()
    check(fingerprint(data)==sha,'changed '+path.name)
    return data


def freeze(directory):
    raw=pinned(directory/'out/next.ndjson',QUEUE)
    flags=[s for s in raw.splitlines(True) if json.loads(s)['route']=='reconcile']
    selected=b''.join(s for s in flags if json.loads(s)['measure'] in ('119hr4553','119hr3838'))
    check(len(flags)==55 and selected==pinned(HERE/'scope.ndjson',SCOPE),'selection')
    rows={r['roll']:r for r in map(json.loads,selected.splitlines())}
    check(rows.keys()==PAGES.keys(),'batch drift')
    prior=pinned(HERE.parent/'record-questions/questions.ndjson',PRIOR)
    [mace]=[x for x in map(json.loads,prior.splitlines()) if x['frozen']['roll']=='2025247']
    check(rows['2025247']==mace['frozen'],'previous recovery drift')
    pinned(HERE.parent/'hr1/questions.ndjson',ENERGY)
    clerk=json.loads(pinned(directory/'clerk.json',CLERK))
    return rows,{k:clerk[k] for k in rows},mace


def clerk_join(r,c):
    key=r['roll']
    number=PAGES[key][0]
    energy=r['measure']=='119hr4553'
    check(c['official_xml_measure']=='H R '+r['measure'][5:] and
          r['question']==c['official_question']=='On Agreeing to the Amendment'
          and c['roll_key']=='119-1:'+key[4:] and r['session']=='1','question')
    check(c['page']=='https://clerk.house.gov/Votes/'+key and c['url']==r['xml']
          and c['xml_sha256']==r['xml_sha'] and c['amendment_num_raw']==r['clerk_order'],'Clerk identity')
    check(c['amendment_author']==r['descriptor'],'author label')
    suffix=('' if energy else ' Part A')+' Amendment No. '+number
    check(r['descriptor'].endswith(suffix),'printed item')
    name,state=r['descriptor'].removesuffix(suffix).split(' of ')
    check(r['speaker']==name and r.get('printed',number)==number,'name or number')
    return name,state


def crec(day,start):
    pkg='CREC-'+day
    return PKG+pkg+'/html/'+pkg+'-pt1-PgH'+start+'.htm'


def compare(printed,offered):
    if printed==offered:
        return 'exact'
    # Diagnostic only. No normalization of an acceptance hash.
    if printed.replace('Mid- Atlantic','Mid-Atlantic').replace('low- level','low-level')==offered.replace('Mid- Atlantic','Mid-Atlantic').replace('low- level','low-level'):
        return 'hyphen_spacing_hold'
    if printed.replace('property.-- The','property.--The')==offered:
        return 'property_spacing_hold'
    return 'different_text_hold'


def observe(r,c,packet):
    key=r['roll']
    num,page,rollpage,endpage,section=PAGES[key]
    name,state=clerk_join(r,c)
    energy=r['measure']=='119hr4553'
    report='119-232' if energy else '119-255'
    rule='672' if energy else '682'
    part='' if energy else 'part A of '
    package='CRPT-'+report.replace('-','hrpt')
    urls=dict(report_url=PKG+package+'/html/'+package+'.htm',
              offer_url=crec(r['offered'],'3796' if energy else '4176-6' if key=='2025247' else '3915'),
              question_url=crec(r['recorded'],'3821' if energy else '4215-3'))
    if section:
        urls['eh_url']=PKG+'BILLS-119hr3838eh/html/BILLS-119hr3838eh.htm'
    check(all(packet.get(k)==v for k,v in urls.items()),'document mismatch')
    fields={'report','offer','question','end'} | ({'engrossed'} if section else set())
    check(set(packet)==fields.union(urls),'packet shape')
    p={k:' '.join(packet[k].split()) for k in fields}
    head,printed=p['report'].split(' Designee, Debatable for 10 Minutes ')
    check(head==f'{num}. An Amendment To Be Offered by Representative {name} of {state} or '+
          ('Her' if name=='Mace' else 'His'),'report designation')
    title='Ms.' if name=='Mace' else 'Mr.'
    extra=' of '+state if name in ('Smith','Wilson') else ''
    heading=f'Amendment No. {num} Offered by {title} {name}{extra} The Acting CHAIR. '
    label=('gentlewoman' if name=='Mace' else 'gentleman')+f' from {state} ({title} {name})'
    reference=f'printed in {part}House Report {report}'
    offer,control=p['offer'].split(' The Acting CHAIR. Pursuant to House Resolution ')
    check(control==rule+', the '+label+' and a Member opposed each will control 5 minutes.','chair')
    opening,offered=offer.split(' The Acting CHAIR. The Clerk will designate the amendment. The text of the amendment is as follows: ')
    intro=heading+f'It is now in order to consider amendment No. {num} {reference}. {title} {name.upper()}{extra}. '
    check(opening in [intro+salutation+' Chair, I have an amendment at the desk.'
                      for salutation in ('Mr.','Madam')], 'wrong stage, presenter or delegation')
    first=heading+'The unfinished business is the demand for a recorded vote on '+f'amendment No. {num}, {reference}, offered by the '+label
    check(p['question'].startswith(first),'wrong resumption')
    match=re.fullmatch(r', on which further proceedings were postponed and on which the (ayes|noes) prevailed by voice vote\. '
          r'The Clerk will redesignate the amendment\. The Clerk redesignated the amendment\. Recorded Vote '
          r'The Acting CHAIR\. A recorded vote has been demanded\. A recorded vote was ordered\. '
          r'(?:The Acting CHAIR\. This (?:is|will be) a 2-minute vote\. )?The vote was taken by electronic device, '
          r"and there were--ayes (\d+), noes (\d+), (?:answered ``present'' (\d+), )?not voting (\d+), as follows: "
          r'\[Roll No\. '+key[4:]+r'\]',p['question'][len(first):])
    check(match,'recorded question or roll')
    result='agreed to' if section else 'rejected'
    check(p['end']==f'So the amendment was {result}. The result of the vote was announced as above recorded.'
          and (int(match[2])>int(match[3]))==bool(section),'disposition conflict')
    item=dict(roll=key,report=report,part=None if energy else 'A',printed=num,
              presenter=name+' of '+state,offer_page='H'+page,roll_page='H'+rollpage,
              disposition_page='H'+endpage,voice=match[1],redesignated=True,result=result,
              report_to_offer=compare(printed,offered),printed_sha256=fingerprint(printed),
              offered_sha256=fingerprint(offered),offer_passage=fingerprint(offer),
              urls=urls,span_hashes={k:fingerprint(v) for k,v in p.items()})
    if energy:
        amount=re.fullmatch(r"Page (\d+), line (\d+), after the dollar amount, insert ``\(reduced by \$([\d,]+)\)''\. "
                           r"Page 74, line 5, after the dollar amount, insert ``\(increased by \$\3\)''\.",offered)
        check(amount,'paired instructions')
        item.update(reduce_at=[int(amount[1]),int(amount[2])],increase_at=[74,5],dollars=int(amount[3].replace(',','')))
    if section:
        body=re.fullmatch(r'At the end of subtitle [BE] of title (?:III|V|XVII), (?:insert the following new section|add the following): SEC\. \d+__\. (.+)',offered)
        check(body and p['engrossed']=='SEC. '+section+'. '+body[1],'engrossed text mismatch')
        item.update(engrossed_section=section,section_body_sha256=fingerprint(body[1]))
    return item


def replay(directory,packets=None):
    rows,clerk,prior=freeze(directory)
    proofs=json.loads(pinned(HERE/'proof.json',PINS))
    check(rows.keys()==proofs.keys() and (packets is None or packets.keys()==rows.keys()),'coverage drift')
    results=[]
    for key,r in rows.items():
        c=clerk[key]
        name,state=clerk_join(r,c)
        p=proofs[key]
        if packets is not None:
            check(observe(r,c,packets[key])==p,'source drift '+key)
        check(p['roll']==key and p['presenter']==name+' of '+state,'wrong presenter')
        check((p['report_to_offer']=='exact')==(p['printed_sha256']==p['offered_sha256']),'body drift')
        previous=key=='2025247'
        if previous:
            check(prior['operative_sha256']==p['offer_passage'] and prior['result']==p['result']
                  and prior['offer_page']==p['offer_page'] and prior['recorded_pages']==p['roll_page']
                  and prior['house_engrossed_section']==p['engrossed_section'],'prior recovery conflict')
        results.append(dict(roll=key,measure=r['measure'],question=r['question'],clerk=c['page'],
            clerk_order=r['clerk_order'],report=p['report'],part=p['part'],printed=p['printed'],
            offer_date=r['offered'],offer_page=p['offer_page'],previous_page_lead=r.get('page'),
            presenter=p['presenter'],voice=p['voice'],recorded_date=r['recorded'],roll_page=p['roll_page'],
            recorded_result=p['result'],prior_question_rechecked=previous,
            amendment_id_inherited=r['amendment'],status_flags_inherited=r['flags'],
            question_match='Clerk and Record',report_to_offer=p['report_to_offer'],
            offer_to_house_print='section_body_exact' if 'engrossed_section' in p else 'not_applicable_rejected',
            section=p.get('engrossed_section'),source_proof=fingerprint(enc(p)),
            sponsor_id=None,formal_role='unverified',reader='withhold',action_credit=0))
    check(len({p['offered_sha256'] for p in proofs.values()})==8,'reused amendment text')
    summary=dict(frozen=8,previously_matched=sum(x['prior_question_rechecked'] for x in results),
                 newly_matched=sum(not x['prior_question_rechecked'] for x in results),
                 report_to_offer=Counter(x['report_to_offer'] for x in results),
                 recorded_results=Counter(x['recorded_result'] for x in results),
                 house_print_bodies=sum(bool(x['section']) for x in results),
                 formal_id_verified=sum(bool(x['sponsor_id']) for x in results),
                 fully_resolved=sum(x['reader']!='withhold' for x in results),
                 source_held=sum(x['reader']=='withhold' for x in results))
    return {'actions.ndjson':b''.join(map(enc,results)), 'summary.json':enc(summary)}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('index',type=Path)
    parser.add_argument('--packets',type=Path)
    args=parser.parse_args()
    outputs=replay(args.index,json.loads(args.packets.read_bytes()) if args.packets else None)
    for filename,content in outputs.items():
        check((HERE/filename).read_bytes()==content,'output drift '+filename)
    print(outputs['summary.json'].decode(),end='')
