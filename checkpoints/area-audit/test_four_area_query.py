"""Offline, Python 3.11+. From checkpoints/area-audit:
python -B test_four_area_query.py Education
Append each selected control as a quoted argument. Start over to switch areas.
Use --audit without controls only for operators. No network or owner data.
Replay: python -B test_four_area_query.py AREA [Evidence [ID ["Read archived source"]]]
Continue with "Other records" to return to the list. Never substitute an unavailable
record. Test with python -B -m unittest test_four_area_query test_episode_query
test_renewal test_inspection test_suspension test_house_passage test_passage
(as one command). A missing stage withholds that bounded area. Other areas remain
independent. Pins cover canonical event JSON, not whole official documents.
"""
import argparse
from hashlib import sha256
import json
import unittest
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


def screen(area,*path,rows=None):
    events=packet(area,rows)
    menu={e['id']:e for e in events}
    if not path:
        return dict(area=area,open=['Evidence'])
    check(path[0]=='Evidence','unknown control')
    if len(path)==1:
        return dict(area=area,open=list(menu))
    check(path[1] in menu,'wrong area')
    e=menu[path[1]]
    if len(path)==2:
        return dict({k:e[k] for k in ('parent','stage','date','question','result','version') if k in e},
                    open=['Read archived source','Other records'])
    if path[2]=='Other records':
        return screen(area,'Evidence',*path[3:],rows=events)
    check(path[2]=='Read archived source','wrong source control')
    if len(path)>3:
        check(path[3]=='Other records','unknown control')
        return screen(area,'Evidence',*path[4:],rows=events)
    return dict(record=e,live_opened=False,packet_sha256=digest(events),open=['Other records'])


class Transfer(unittest.TestCase):
    def test_routes(self):
        for area,count in [('Education',2),('Immigration',1),('Health',2),('Justice',1)]:
            rows=packet(area)
            result=audit(area,rows[::-1]+rows)
            self.assertEqual(result['house_questions'],count)
            self.assertIsNone(result['personal_recorded_interactions'])
            self.assertIsNone(result['formal_initiatives'])
            self.assertEqual(screen(area)['open'],['Evidence'])
            for row in rows:
                path=('Evidence',row['id'],'Read archived source')
                self.assertEqual(screen(area,*path)['record'],row)
                self.assertEqual(screen(area,*path,'Other records'),screen(area,'Evidence'))
                self.assertNotIn('distinction',screen(area,*path))
            for altered in [rows[:-1], [dict(rows[0],version='ENR')]+rows[1:],
                            [dict(rows[0],url=rows[-1]['url'])]+rows[1:],
                            [dict(rows[0],actor='unverified')]+rows[1:]]:
                with self.assertRaises(ValueError):
                    screen(area,*path,rows=altered)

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
