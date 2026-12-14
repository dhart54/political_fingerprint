"""Freeze before review: H.R.8663 as adverse concurrence/substitute identity
control, H.Res.566 / H.R.1 and H.Res.1014 / H.R.7147 as independent controls.
Only the related rule, rule amendment, exact underlying decision. No transfer
across stages. Missing whole instruments remain unknown.
"""

from copy import deepcopy
from datetime import datetime
from hashlib import sha256
from pathlib import Path
import json
import sys
import unittest
from area_audit import HERE, check
sys.path.insert(0,str(HERE.parent/'rule-questions'))
import four

DESIGN='f55d45f211701afaa9e55a6edaf6818e3f152fcb63954e9820ad1f362bc9e025'
BASE='https://www.govinfo.gov/content/pkg/'
EAS=BASE+'BILLS-118hr8663eas/html/BILLS-118hr8663eas.htm'
# Indexed text spans, not document hashes. Normalize whitespace, remove U+0002.
# Senate dateline through Attest: Secretary. Then Daily Digest from H.R. 8663
# through Pages H5064–65, through the title amendment Page S7041, and from
# Concurred in the Senate amendments through Pages H7340–41 respectively.
PINS=["59f4bb2ae7ecbb652a74c7f37e430f907e65562d46d3e22183931b627b92a5d4","7b3226f62c3524a0df508b2d6b941ca27f3c27a4455d536c3d34b93e9554af52","a36919cf14b72b1d68492914d532945f36ed34aefcdf47a5fcc0e2e0b549aeb0","b8513b4505ca9fc025be53a04bd13110f31caa3a2be59306be7d259c42719541"]


def digest(s):
    return sha256(' '.join(s.replace(chr(2),'').split()).encode()).hexdigest()


def confirm_spans(spans):
    check([digest(s) for s in spans]==PINS,'indexed edition conflict')
    text,early,senate,late=spans
    check('Strike all after the enacting clause' in text and
          'Amend the title so as to read' in text and
          'SEC. 4. RULE OF CONSTRUCTION.' in text and
          'in coordination with the Drug Enforcement Administration' in text and
          'H.R. 8663' in early and 'Amendment No. 3329' in senate and
          'Amendment No. 3330' in senate and 'Roll No. 514' in late,'sequence')


def event(key,parent,date,kind,version,result,scope,source,**details):
    return dict(id=key,measure=parent,date=date,kind=kind,version=version,
                result=result,scope=scope,source=source,personal_role=None,**details)


def roll(key,parent,c,kind,version,scope,**details):
    h=c['header']
    day=datetime.strptime(h[1][:12],'%b %d, %Y').date().isoformat()
    check(c['url']=='https://clerk.house.gov/Votes/'+key and day[:4]==key[:4],'roll')
    uid=f"house:{parent[:3]}:{1+(int(day[:4])-2023)%2}:{key[4:]}"
    return event(uid,parent,day,kind,version,h[-1][8:],scope,c['url'],
                 question=h[2].removeprefix('Vote Question: '),**details)


def archive():
    check(sha256(Path(__file__).read_bytes().split(b'\nfrom copy import',1)[0]).hexdigest()
          ==DESIGN,'changed design')
    docket={r['roll']:r for r in map(json.loads,four.pinned(
            four.HERE/'four.ndjson',four.SCOPE).splitlines())}
    packets=json.loads(four.pinned(four.HERE/'four.json',four.PROOF))
    events=[]
    for k,bill,last,page in [('2025188','119hr1','2025190',18),
                             ('202640','119hr7147','202642',9)]:
        r,p=docket[k],packets[k]
        companion,passed=four.identity(r,p)
        effect=four.scope(r,p)
        check(passed,'changed disposition')
        rec=p['record']
        amendment=roll(k,r['measure'],p['clerk'],'rule_amendment','offered',
            'offer_only',effect=effect,floor=rec['url']+'#page='+str(page),
            text_sha256=digest(rec['offer']),record_issue=r['day_issue'])
        body=p['adopted']
        rule=roll(companion,r['measure'],p['resolution'],'rule_adoption','EH',
            'reconstructed_rule' if k=='2025188' else 'partial_rule',
            amendment=amendment['id'],bridge=p['digest']['url'],text=body['url'],
            text_sha256=digest(body['body']+body.get('end','')),
            reported=p['reported']['url'],effect=effect)
        link=p['related']
        if k=='2025188':
            decision=roll(last,bill,link,'concurrence',None,'missing_senate_text',
                          rule=rule['id'])
        else:
            decision=roll(last,bill,link['clerk'],'passage','EH','resulting_section_only',
                          rule=rule['id'],text=link['url'],locator='§554',
                          text_sha256=digest(link['body']),correction=link['correction'])
        events.extend([amendment,rule,decision])
    def daily(day):
        return BASE+f'CREC-{day}/pdf/CREC-{day}-dailydigest.pdf'
    bill='118hr8663'
    events.extend([
        event('house:118:voice:8663',bill,'2024-09-09','passage',None,'Passed',
              'missing_house_print',daily('2024-09-09'),locator='H5064–65',
              record=BASE+'CREC-2024-09-09/html/CREC-2024-09-09-pt1-PgH5064.htm',
              span=PINS[1],recorded_roll=None),
        event('senate:118:8663:3329-3330',bill,'2024-12-12','senate_amended_passage',
              'EAS','Passed','substitute_and_title',daily('2024-12-12'),locator='S7041',
              span=PINS[2],text=EAS,text_sha256=PINS[0],substitute=3329,title=3330),
        event('house:118:2:514',bill,'2024-12-18','suspension_concurrence',
              'EAS','Agreed','substitute_and_title',daily('2024-12-18'),
              locator='H7340–41, Roll 514',span=PINS[3],text=EAS,text_sha256=PINS[0],
              senate='senate:118:8663:3329-3330',
              boundary='Replacement after the enacting clause and a title amendment. '
                       'Section 4 preserves specified existing authority. No enactment inferred.')])
    return {e['id']:e for e in events}


def overlay(rows):
    """Return independently supported records only. No borrowed dependency."""
    known=archive()
    unique={}
    for x in rows:
        key=x['id']
        check(key not in unique or unique[key]==x,'conflicting duplicate')
        unique[key]=x
    out={}
    for k,x in sorted(unique.items()):
        if k not in known or x!=known[k]:
            out[k]=dict(state='held_conflict' if k in known else 'unknown_action')
            continue
        refs=[x[t] for t in ('rule','amendment','senate') if t in x]
        missing=[i for i in refs if unique.get(i)!=known[i]]
        stage=x['scope']
        if missing:
            stage='missing_bridge'
        elif 'rule' in x:
            parent=known[x['rule']]['amendment']
            if unique.get(parent)!=known[parent]:
                missing.append(parent)
                stage='missing_bridge'
        out[k]=dict(state=stage,missing=missing,chamber_fact=(x['kind'],x['result']),
                    passage=x['kind']=='passage',whole_substitute=stage=='substitute_and_title',
                    whole_rule=stage=='reconstructed_rule',member_inference=False)
    return out


def evidence_check(key,control):
    """Read-only check on existing Evidence adapter, outside the frozen count.
    Require a roll-specific Clerk question, never a supporting rule/substitute."""
    import test_four_area_query as q
    detail=q.screen('Education','Evidence',key)
    source=q.screen('Education','Evidence',key,control)
    check(key=='house:119:1:83' and detail['question']=='Vote Question: On Passage'
          and detail['date']=='2025-03-27' and detail['parent']=='119hr1048'
          and source['original_link_only']=='https://clerk.house.gov/Votes/202583'
          and detail['question'] in source['excerpt']
          and 'Status: Passed' in source['excerpt'],'not a passage record')
    return source['excerpt_sha256']


class Guard(unittest.TestCase):
    def test_roles(self):
        rows=list(archive().values())
        a=overlay(rows)
        self.assertEqual(len(a),9)
        self.assertEqual(a,overlay(list(reversed(rows))*2))
        self.assertEqual(sum(v['whole_rule'] for v in a.values()),1)
        self.assertEqual(sum(v['passage'] for v in a.values()),2)
        self.assertFalse(a['house:118:2:514']['passage'])
        self.assertEqual(a['house:119:1:190']['state'],'missing_senate_text')
        self.assertEqual(a['house:119:2:41']['state'],'partial_rule')
        self.assertEqual(a['house:119:2:42']['state'],'resulting_section_only')
        self.assertTrue(a['house:118:2:514']['whole_substitute'])
        self.assertEqual(overlay(rows[:-2]+rows[-1:])[rows[-1]['id']]['state'],'missing_bridge')

    def test_refuse(self):
        rows=list(archive().values())
        for k,v in [('date','2024-09-09'),('version','EH'),('version','ENR'),
                    ('text',rows[1]['text']),('kind','passage'),('personal_role','sponsor')]:
            bad={**rows[-1],k:v}
            self.assertEqual(overlay(rows[:-1]+[bad])[bad['id']]['state'],'held_conflict')
            with self.assertRaises(ValueError):
                overlay(rows+[bad])
        self.assertEqual(overlay([dict(id='missing')])['missing']['state'],'unknown_action')
        with self.assertRaises(ValueError):
            confirm_spans(['wrong']*4)

    def test_rule_does_not_supply_passage(self):
        rows=list(archive().values())
        without=overlay(rows[:2]+rows[3:5])
        self.assertFalse(any(v['passage'] for v in without.values()))
        self.assertNotIn('house:119:1:190',without)
        self.assertNotIn('house:119:2:42',without)
        bad=deepcopy(rows)
        bad[4]['version']='RH'
        result=overlay(bad)
        self.assertEqual(result[rows[4]['id']]['state'],'held_conflict')
        downstream=result[rows[5]['id']]
        self.assertEqual(downstream['state'],'missing_bridge')
        self.assertEqual(downstream['chamber_fact'],('passage','Passed'))
        self.assertFalse(downstream['whole_rule'])

    def test_native(self):
        import test_four_area_query as q
        k='house:119:1:83'
        menu=q.screen('Education','Evidence',k)['open']
        self.assertTrue(evidence_check(k,menu[0]))
        for choice in menu[1:4]:
            with self.assertRaises(ValueError):
                evidence_check(k,choice)


if __name__=='__main__':
    records=archive()
    print(json.dumps(dict(records=records,overlay=overlay(records.values())),sort_keys=True,indent=2))
