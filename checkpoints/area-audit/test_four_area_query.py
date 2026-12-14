"""Offline, Python 3.11+. From checkpoints/area-audit:
python -B test_four_area_query.py Education
Append each selected control as a quoted argument. Start over to switch areas.
Use --audit without controls only for operators. No network or owner data.
Replay: python -B test_four_area_query.py AREA [Evidence [ID ["exact control from detail"]]]
Continue with "Other records" to return to the list. Never substitute an unavailable
record. Test with python -B -m unittest test_four_area_query test_episode_query
test_renewal test_inspection test_suspension test_house_passage test_passage
(as one command). A missing stage withholds that bounded area. Other areas remain
independent. Pins cover events and document selections, not whole official documents.
"""
import argparse
from hashlib import sha256
import json
import unittest
from unittest.mock import patch
from area_audit import check
import house_passage as hp
import passage as immigration
import test_episode_query as prior


def education():
    p = hp.load()['83']
    hp.verify('83',p)
    a = p['rejected']
    return [
        dict(id='house:119:1:80', parent='119hr1048', stage='House', version='offered',
             date='2025-03-27', question=a['clerk']['header'][2], result='Failed',
             clerk=a['clerk']['url'], url=a['offer']['url'], offered='2025-03-25',
             section='Amendment 4, page 2 line 5', excerpt=a['offer']['text'].split('as follows: ')[1],
             disposition=a['result']),
        dict(id='house:119:1:83', parent='119hr1048', stage='House', version='EH',
             date='2025-03-27', question=p['clerk']['header'][2], result='Passed',
             clerk=p['clerk']['url'],url=p['eh']['url'],section='§2(a), proposed §117(a)(1)',
             rule=p['rule']['url'], substitute=p['substitute']['url'], excerpt=p['eh']['body'])]


def custody():
    b,p = immigration.load()
    immigration.passage(b,p)
    def clauses(doc):
        return dict(parent='119s5',url=doc['url'],section='§2, (1)(E) and (3)',
                    excerpts=[doc['trigger'],doc['detainer']])
    return [
        dict(id='house:119:1:23',stage='House',version='ES',date='2025-01-22',
             question=b['clerk']['header'][2],result='Passed',clerk=b['clerk']['url'],
             floor=b['floor']['url'],pages='2-3',passage_record=p['message'],**clauses(b['senate'])),
        dict(id='PL119-1',stage='enactment',version='Public Law 119-1',date='2025-01-29',
             **clauses(p['law']))]


CASES = dict(prior.CASES,Education=education,Immigration=custody)


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()


PINS = {'Health': '6d22c1293083d473d9753453f069a78cb1e77071829e3ec2505afc9337ac523f',
        'Justice': '774332b2cb8c4f75e64af4146c52ca3e8837779441954bcdcf16d14b8a8347e9',
        'Education': '917abb2c58e1d7451c721fae636c205437d4a256f860a256fd29636d30fbfdd3',
        'Immigration': 'd211f49deb0a6ee61a4b795f8d8838745ea769ea5d19a68f5dd963ad31141034'}


def packet(area,rows=None):
    exact=CASES[area]()
    check(digest(exact)==PINS[area], "source edition mismatch")
    by_id={r['id']:r for r in exact}
    check(len(by_id)==len(exact) and exact,'empty or ambiguous reference')
    found=set()
    for row in exact if rows is None else rows:
        check(isinstance(row,dict) and by_id.get(row.get('id'))==row,'unbound evidence')
        found.add(row['id'])
    check(found==by_id.keys(),'incomplete stage chain')
    return exact


def audit(area,rows=None):
    events=packet(area,rows)
    if area in prior.CASES:
        result=prior.query(area,events)
    else:
        result=dict(events=events,house_questions=sum(e['stage']=='House' for e in events),
                    house_measures=1,personal_recorded_interactions=None,formal_initiatives=None)
        if area=='Education':
            result.update(distinction='The $1 edit failed. The House text aggregates by source and calendar year at $50,000. Indeterminate value also qualifies. Concern-source gifts and waiver-based contracts use no value threshold.',
                          partial=['No proof here of enactment or compliance.'])
        else:
            result.update(distinction='Both inadmissibility and an enumerated offense condition apply. The custody instruction depends on existing detention.',
                          repeated='Only the two selected passages were matched through enactment.',
                          partial=['No evidence here of an individual detention or removal.'])
    return dict(result,area=area,packet_sha256=digest(events),
                implementation_evidence='Canaan visit and release only' if area=='Justice' else 'unverified')


MEASURES={'119hr1048':'H.R. 1048','119s5':'S. 5','118hr4531':'H.R. 4531',
          '119hr2483':'H.R. 2483','118hr3019':'H.R. 3019'}
HEADERS={
    'house:119:1:80':lambda:hp.load()['83']['rejected']['clerk'],
    'house:119:1:83':lambda:hp.load()['83']['clerk'],
    'house:119:1:23':lambda:immigration.load()[0]['clerk'],
    'house:118:1:715':lambda:prior.r.packet()['clerk'],
    'house:119:1:151':lambda:prior.r.s.health.packet()['clerk'],
    'house:118:2:220':lambda:prior.o.packet()['clerk'],
}


def choice(e):
    if e['stage']=='House':
        kind='House roll '+e['id'].split(':')[-1]+' · '+e['question'].removeprefix('Vote Question: ')
        if 'offered' in e:
            kind+=' · Amendment 4'
    else:
        kind={'enactment':'Enacted public law','site_visit':'DOJ OIG site visit began',
              'release':'DOJ OIG release notice'}[e['stage']]
    return dict(id=e['id'],measure=MEASURES[e['parent']],date=e['date'],kind=kind)


def passage151(e, source):
    # The archived Clerk header stops at the question. Only the dated floor
    # summary supplies the result. Neither the EH print nor the law can do so.
    verified=prior.r.s.health.compare(source)
    floor=source['floor']
    check(digest(floor)=='a921523079a084b50d5d4f5df618a11988aff39b573221bf08f4e2c064aecd52'
          and floor['url']=='https://repcloakroom.house.gov/floor/wednesday-june-4th-2025/'
          and e['id']=='house:119:1:151' and verified['roll']=='2025151'
          and e['stage']=='House' and e['date']=='2025-06-04'
          and e['parent']==verified['measure'] and e['clerk']==source['clerk']['url']
          and e['question']=='Vote Question: '+verified['question']
          and e['result']==verified['outcome'], 'unbound House passage')
    return floor


def documents(e):
    docs={}
    key=e['id']

    def add(label,url,locator,body):
        control='Read offline excerpt · '+label
        check(label.strip() and body and locator and url.startswith('https://')
              and control not in docs,'missing or ambiguous document')
        docs[control]=dict(document=label,original_link_only=url,locator=locator,excerpt=body)

    if e['stage']=='House':
        c=HEADERS[key]()
        number=key.split(':')[-1]
        check(c['url']==e['clerk'] and len(c['header'])>=3
              and c['header'][2].removeprefix('Vote Question: ')==e['question'].removeprefix('Vote Question: ')
              and 'Roll Call '+number+' |' in c['header'][0],'wrong Clerk reference')
        add('House Clerk roll '+number+' · header metadata only',c['url'],'Roll '+number,c['header'])
        title={'ES':'Senate-engrossed text (ES) before the House',
               'EH':'House-engrossed text (EH) after passage',
               'offered':'House Record · amendment offered '+e.get('offered','')}[e['version']]
    elif e['stage']=='enactment':
        title='Enacted law · Public Law '+key[2:]
    elif e['stage']=='site_visit':
        title='DOJ OIG inspection report 26-055 · May 2026'
    else:
        title='DOJ OIG release notice · title and date only'
    add(title,e['url'],' · '.join(str(e[k]) for k in ('section','page','locator','stamp') if k in e),
        e.get('excerpt',e.get('excerpts')))
    if key=='house:119:1:151':
        floor=passage151(e,prior.r.s.health.packet())
        add('House Republican Cloakroom · floor result 2025-06-04',floor['url'],
            'H R 2483 · On passage · Roll no. 151',floor['passage'])
    if 'floor' in e:
        if key=='house:119:1:23':
            f=immigration.load()[0]['floor']
            label='House floor copy · Senate-engrossed S. 5 (ES)'
            body={k:f[k] for k in ('page2','page3')}
        elif key=='house:118:1:715':
            f=prior.r.s.read('suspension.json',prior.r.s.PACKET)['print']
            label='House suspension print · amendment in the nature of a substitute'
            body=f['page4'][17:23]
        else:
            check(key=='house:119:1:151','unbound print')
            f=prior.r.packet()['print']
            label='House floor text · Rules Committee Print 119-4'
            body=f['page5']
        check(e['floor']==f['url'],'wrong floor copy')
        add(label,f['url'],e.get('lines','pp. 2–3'),body)
    for field,label in [('disposition','House Record · disposition 2025-03-27'),
                        ('passage_record','Senate Record · House message 2025-01-23'),
                        ('rule','House rule · H.Res. 242 (EH)'),
                        ('substitute','House Record · substitute 2025-03-25')]:
        if field in e:
            d=e[field]
            if isinstance(d,str):
                d=hp.load()['83'][field]
                check(d['url']==e[field],'wrong supporting text')
            add(label,d['url'],d['url'].split('/')[-1],d['text'])
    return docs


# Separate pins for reader labels, exact extracts and their original URLs.
ROUTES={'Health':'b3c52863b4790f4b210f7cec075101e0a46a3255e77333112d1f0df4b93b0314',
        'Justice':'b247b65f52b88086800f61ac7aedcf35cd9fcf74e6c66850ed46f75cab5c5186',
        'Education':'2047e14243e910e95209a55ce65e26cf6817bff953fa2357b4606ea04eaca18e',
        'Immigration':'59ec8eb3cd867886c44edc51b779680fcdbbc9b100116fd0d768be09c012c564'}


def routes(area,events):
    items=[(choice(e),documents(e)) for e in events]
    check(digest(items)==ROUTES[area],'unverified labels or archive')
    return items


def screen(area,*path,rows=None):
    events=packet(area,rows)
    items=routes(area,events)
    menu={item['id']:(item,docs) for item,docs in items}
    if not path:
        return dict(area=area,open=['Evidence'])
    check(path[0]=='Evidence','unknown control')
    if len(path)==1:
        return dict(area=area,open=[item for item,_ in items])
    check(path[1] in menu,'wrong area')
    item,docs=menu[path[1]]
    e=next(r for r in events if r['id']==path[1])
    if len(path)==2:
        return dict(item,**{k:e[k] for k in ('parent','stage','question','result','version') if k in e},
                    open=[*docs,'Other records'])
    if path[2]=='Other records':
        return screen(area,'Evidence',*path[3:],rows=events)
    check(path[2] in docs,'wrong source control')
    if len(path)>3:
        check(path[3]=='Other records','unknown control')
        return screen(area,'Evidence',*path[4:],rows=events)
    doc=docs[path[2]]
    return dict(id=e['id'],**doc,live_opened=False,excerpt_sha256=digest(doc['excerpt']),
                packet_sha256=digest(events),open=['Other records'])


class Transfer(unittest.TestCase):
    def test_routes(self):
        for area,count in [('Education',2),('Immigration',1),('Health',2),('Justice',1)]:
            rows=packet(area)
            result=audit(area,rows[::-1]+rows)
            self.assertEqual(result['house_questions'],count)
            self.assertIsNone(result['personal_recorded_interactions'])
            self.assertIsNone(result['formal_initiatives'])
            self.assertEqual(screen(area)['open'],['Evidence'])
            self.assertEqual(result,audit(area))
            listing=screen(area,'Evidence')
            self.assertEqual(listing,screen(area,'Evidence',rows=rows+rows))
            self.assertEqual(listing['open'],[choice(r) for r in rows])
            for row in rows:
                path=('Evidence',row['id'])
                detail=screen(area,*path)
                docs=documents(row)
                self.assertEqual(detail['open'],[*docs,'Other records'])
                for control,doc in docs.items():
                    got=screen(area,*path,control)
                    self.assertEqual(got['excerpt'],doc['excerpt'])
                    self.assertEqual(got['original_link_only'],doc['original_link_only'])
                    self.assertFalse(got['live_opened'])
                    self.assertEqual(screen(area,*path,control,'Other records'),listing)
                    self.assertNotIn('distinction',got)
                with self.assertRaises(ValueError):
                    screen(area,*path,'Read archived source')
            for altered in [rows[:-1], [dict(rows[0],version='ENR')]+rows[1:],
                            [dict(rows[0],url=rows[-1]['url'])]+rows[1:],
                            [dict(rows[0],actor='unverified')]+rows[1:]]:
                with self.assertRaises(ValueError):
                    screen(area,*path,rows=altered)

    def test_exact_navigation(self):
        def read(area,key,control):
            return screen(area,'Evidence',key,'Read offline excerpt · '+control)
        a='house:119:1:80'
        x='house:119:1:23'
        offer=read('Education',a,'House Record · amendment offered 2025-03-25')
        self.assertEqual(offer['excerpt'],education()[0]['excerpt'])
        outcome=read('Education',a,'House Record · disposition 2025-03-27')
        self.assertEqual(outcome['excerpt'],hp.load()['83']['rejected']['result']['text'])
        for area,key in [('Education',a),('Immigration',x)]:
            hdr=read(area,key,'House Clerk roll '+key.split(':')[-1]+' · header metadata only')
            self.assertEqual(hdr['excerpt'],HEADERS[key]()['header'])
            self.assertEqual(hdr['original_link_only'],HEADERS[key]()['url'])
        es='Senate-engrossed text (ES) before the House'
        law='Enacted law · Public Law 119-1'
        voted=read('Immigration',x,es)
        enacted=read('Immigration','PL119-1',law)
        self.assertEqual(voted['excerpt'],enacted['excerpt'])
        self.assertIn('BILLS-119s5es',voted['original_link_only'])
        self.assertIn('PLAW-119publ1',enacted['original_link_only'])
        for key,label in [(x,law),('PL119-1',es),(x,'House Clerk roll 80 · header metadata only')]:
            with self.assertRaises(ValueError):
                read('Immigration',key,label)

    def test_health_disposition(self):
        rows=packet('Health')
        early,late,law=rows
        source=prior.r.s.health.packet()
        control='Read offline excerpt · House Republican Cloakroom · floor result 2025-06-04'
        path=('Evidence',late['id'])
        repeated=rows+[late]
        self.assertEqual(screen('Health',*path,rows=repeated)['open'].count(control),1)
        self.assertEqual(audit('Health',repeated),audit('Health',rows))
        result=screen('Health',*path,control)
        self.assertEqual(result['excerpt'],source['floor']['passage'])
        self.assertEqual(result['original_link_only'],source['floor']['url'])
        self.assertFalse(result['live_opened'])
        header=screen('Health',*path,'Read offline excerpt · House Clerk roll 151 · header metadata only')
        self.assertEqual(header['excerpt'],source['clerk']['header'])
        self.assertFalse(any('Passed' in line for line in header['excerpt']))
        for other in (early,law):
            with self.assertRaises(ValueError):
                screen('Health','Evidence',other['id'],control)
        for change in [dict(date=law['date']),dict(stage='enactment'),dict(result='Failed'),
                       dict(parent=early['parent']),dict(question=early['question'])]:
            with self.assertRaises(ValueError):
                passage151(dict(late,**change),source)
        floor=source['floor']
        for bad in [dict(floor,url=law['url']),dict(floor,passage=[]),
                    dict(floor,passage=floor['passage']*2),
                    dict(floor,passage=[line.replace('151','152') for line in floor['passage']])]:
            with self.assertRaises(ValueError):
                passage151(late,dict(source,floor=bad))
        with patch.object(prior.r.s.health,'packet',return_value=dict(source,floor=dict(floor,passage=[]))):
            with self.assertRaises(ValueError):
                screen('Health',*path,control)

    def test_archive_integrity(self):
        key='house:119:1:23'
        good=HEADERS[key]()
        for bad in [dict(good,header=[]),HEADERS['house:119:1:80']()]:
            with patch.dict(HEADERS,{key:lambda:bad}),self.assertRaises(ValueError):
                screen('Immigration','Evidence',key)
        with patch(__name__+'.choice',return_value={'id':key}),self.assertRaises(ValueError):
            screen('Immigration','Evidence')
        original=documents(custody()[0])
        for broken in [{}, {'':next(iter(original.values()))},documents(custody()[1])]:
            with patch(__name__+'.documents',return_value=broken),self.assertRaises(ValueError):
                screen('Immigration','Evidence',key)

    def test_substitution(self):
        a,b=education()
        x,y=custody()
        for area,rows in [('Education',[a,dict(b,excerpt=a['excerpt'])]),
                          ('Education',[dict(a,result='Passed'),b]),
                          ('Immigration',[dict(x,excerpts=x['excerpts'][:1]),y]),
                          ('Immigration',[dict(x,url=y['url']),y]),
                          ('Immigration',[dict(x,url=x['url'].replace('119s5es','119s5enr')),y])]:
            with self.assertRaises(ValueError):
                audit(area,rows)
        self.assertEqual(x['excerpts'],y['excerpts'])
        self.assertNotEqual(x['url'],y['url'])
        with self.assertRaises(ValueError):
            screen('Health','Evidence',x['id'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('area',choices=CASES)
    parser.add_argument('controls',nargs='*')
    parser.add_argument('--audit',action='store_true')
    args=parser.parse_args()
    check(not args.audit or not args.controls,'choose one mode')
    try:
        output=audit(args.area) if args.audit else screen(args.area,*args.controls)
    except (OSError,ValueError,KeyError,IndexError,TypeError):
        output=dict(area=args.area,status='withheld',open=[])
    print(json.dumps(output,indent=2,ensure_ascii=False))
