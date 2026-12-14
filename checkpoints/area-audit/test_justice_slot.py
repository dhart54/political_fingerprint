"""Offline source bundle only. From checkpoints/area-audit:
python -B test_justice_slot.py house:119:1:32 [header|print|offer|resume|decision|base]
python -B test_justice_slot.py house:119:1:32 bundle
No viewer input. For a private candidate call bind with the independently
trusted slot (identity() plus edition, owner, route, ref), its
canonical digest, current route tuple and the observed mark-free records
for this ref OR Clerk URL OR question key. Reject multiple matches. Root
must verify edition bytes, unique DOM anchors and route extraction separately.
No match leaves the original external links alone. Never render one owner's
result in another route. No inference about a member or a later law.
"""
from copy import deepcopy
from hashlib import sha256
import json
import re
import sys
import unittest
from area_audit import check, read
import house_passage as hp

CERT='252c0b41b2e5faccbd7bf957a8cff584d3fc05c9c71dde1c79ac7e08b6f488b9'
HOUSE='3c4fc4435e5d258760394d23e95e73046b7969d69b68124d43257a14c98d81c8'
UID='house:119:1:32'
DATE='2025-02-06'
ORIGINAL='https://www.govinfo.gov/content/pkg/CREC-2025-02-06/html/CREC-2025-02-06-pt1-PgH520-3.htm'
REPORT='https://www.govinfo.gov/content/pkg/CRPT-119hrpt2/html/CRPT-119hrpt2.htm'
CLERK='https://clerk.house.gov/Votes/202532'


def digest(obj):
    return sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()


def identity():
    return dict(id=UID,measure='119hr27',date=DATE,question='On Agreeing to the Amendment',
                clerk=CLERK,proposal=ORIGINAL,proposalLabel='Read proposal text')


def sources():
    return read('certification.json',CERT)['late'],read('house-passage.json',HOUSE)['33']


def documents(x,p):
    check((x,p)==sources(),'retained source drift')
    h=x['header']
    check(h['url']==CLERK and h['header']==[
        '# Roll Call 32 | Bill Number: H. R. 27',
        'Feb 06, 2025, 04:33 PM | 119th Congress, 1st Session',
        'Vote Question: '+identity()['question'],
        'Amendment Author: Trahan of Massachusetts Part B Amendment No. 2',
        'Status: Failed'],'Clerk identity')
    check(p['rule']['url'].endswith('/BILLS-119hres93eh.htm') and
          'further amendment printed in part B' in p['rule']['text'] and
          'part A of House Report 119–2 shall be considered as adopted' in hp.record(p['deemed'],'02-06',12),
          'deemed vs offered')
    offer=x['offer']['text']
    wording=offer.split('The text of the amendment is as follows: ')
    check(x['print']['url']==REPORT and x['start']['url']==x['offer']['url']==ORIGINAL and
          x['print']['text'].startswith('PART B--TEXT OF AMENDMENT TO H.R. 27 MADE IN ORDER 2. ') and
          'as the designee of Congresswoman Pettersen' in offer and
          'amendment No. 2 printed in part B of House Report 119-2' in offer and
          len(wording)==2 and wording[1].startswith('Page 23, strike lines 13 through 16') and
          x['print']['text'].endswith(wording[1]) and 'certify jointly in the Federal Register' in wording[1]
          and 'beginning as of the enactment' in x['start']['text'],'different instructions')
    resumed=hp.record(x['resume'],'02-06',25)+' '+hp.record(x['question'],'02-06',25)
    check(resumed.startswith(hp.record(p['adjacent'],'02-06',25)) and
          'amendment No. 2 to the bill, H.R. 27' in resumed and
          'printed in part B of House Report 119–2' in resumed and
          'further proceedings were postponed' in resumed and
          'The Clerk redesignated the amendment.' in resumed and
          'question is on the amendment offered by the gentlewoman from Massachusetts (Mrs. TRAHAN)' in resumed and
          resumed.endswith('yeas 182, nays 226, not voting 24, as follows: '+hp.record(p['roll'],'02-06',26)) and
          p['roll']['text']=='[Roll No. 32]' and
          hp.record(x['result'],'02-06',26)=='So the amendment was rejected.' and
          hp.record(p['returnToHouse'],'02-06',26).startswith(x['result']['text']+' '),'decision chain')
    docs={}
    def add(stage,label,source,body):
        docs[stage]=dict(id=UID,stage=stage,label=label,original_link_only=source['url'],
            excerpt=body,utf8_sha256=sha256(body.encode()).hexdigest(),archive_sha256=CERT,live_opened=False)
    add('header','Clerk header · Roll 32',h,'\n'.join(h['header']))
    add('print','House Report 119-2 · Part B No. 2',x['print'],x['print']['text'])
    add('offer','Floor offer · H520-3 · Amendment No. 2',x['offer'],offer)
    add('resume','Resumed question and tally · House PDF pp. 25–26',x['resume'],resumed)
    add('decision','Recorded disposition · House PDF p. 26',x['result'],x['result']['text'])
    add('base','Starting provision · H520-3 · §7(a)',x['start'],x['start']['text'])
    return docs


def lookup(uid,stage=None):
    check(uid==UID,'outside scope')
    docs=documents(*sources())
    if stage=='bundle':
        return dict(summary=lookup(uid),documents=docs)
    if stage is not None:
        check(stage in docs,'unsupported dependency')
        return docs[stage]
    return dict(**identity(),designation='119-2 B2',result='rejected',record_pin=HOUSE,
        source_pin=CERT,personal_vote=None,implementation=None,original_anchor_verified=None,
        open={k:v['label'] for k,v in docs.items()})


def bind(trusted,pin,active,observed):
    if type(trusted)!=dict or digest(trusted)!=pin or type(observed)!=list or observed!=[trusted]:
        return None
    if set(trusted)!=set(identity())|{'edition','owner','route','ref'} or any(
            trusted[k]!=v for k,v in identity().items()):
        return None
    if not all(type(trusted[k])==str and trusted[k].strip() for k in ('edition','owner','route','ref')):
        return None
    if not re.fullmatch('[a-f0-9]{64}',trusted['edition']) or trusted['owner'] not in ('F000477','M001184'):
        return None
    if active!=(trusted['edition'],trusted['owner'],trusted['route'],'Justice/Public Safety'):
        return None
    try:
        return lookup(UID,'bundle')
    except (ValueError,KeyError,OSError,TypeError):
        return None


class Justice(unittest.TestCase):
    def test_scope(self):
        d=lookup(UID,'bundle')['documents']
        self.assertEqual(d['base']['original_link_only'],d['offer']['original_link_only'])
        self.assertNotEqual(d['base']['utf8_sha256'],d['offer']['utf8_sha256'])
        self.assertTrue(d['print']['excerpt'].endswith(d['offer']['excerpt'].split('as follows: ')[1]))
        self.assertIn('[Roll No. 32]',d['resume']['excerpt'])
        self.assertEqual(d['decision']['excerpt'],'So the amendment was rejected.')
        for key,stage in [('house:119:1:33','decision'),('house:118:1:236','offer'),(UID,'voice')]:
            with self.assertRaises(ValueError):
                lookup(key,stage)

    def test_stage(self):
        x,p=sources()
        for target,bad in [('print',x['correction']),('offer',x['start']),('result',p['outcome']),
                           ('question',p['question']),('resume',None),('header',p['clerk'])]:
            with self.assertRaises(ValueError):
                documents({**x,target:bad},p)
        q=deepcopy(p)
        q['roll']['text']='[Roll No. 33]'
        with self.assertRaises(ValueError):
            documents(x,q)

    def test_isolation(self):
        for owner,peer in [('F000477','M001184'),('M001184','F000477')]:
            t=dict(identity(),edition=digest('fixture'),owner=owner,route='test-'+owner,ref='slot-'+owner)
            active=(t['edition'],owner,t['route'],'Justice/Public Safety')
            def run(rows,ctx=active):
                return bind(t,digest(t),ctx,rows)
            self.assertEqual(run([t]),lookup(UID,'bundle'))
            self.assertIsNone(run([t],(active[0],peer,*active[2:])))
            self.assertIsNone(run([t],(active[0],owner,'other',active[3])))
            for rows in ([],[t,t],[dict(t,owner=peer)],[dict(t,ref='other')],[dict(t,edition=digest('other'))]):
                self.assertIsNone(run(rows))
            for field,value in [('id','house:119:1:33'),('proposal',REPORT),('clerk',CLERK[:-1]+'3'),
                                ('measure','118hr467'),('date','2025-02-07'),('question','On Passage')]:
                wrong={**t,field:value}
                self.assertIsNone(bind(wrong,digest(wrong),active,[wrong]))


if __name__=='__main__':
    print(json.dumps(lookup(*sys.argv[1:]),ensure_ascii=False,sort_keys=True))
