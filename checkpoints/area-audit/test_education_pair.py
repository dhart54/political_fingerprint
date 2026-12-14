"""Private, offline source overlay. From checkpoints/area-audit:
python -B test_education_pair.py house:119:1:80 [offer|voice|question|decision|print|rule|base|context|clerk]
python -B test_education_pair.py house:119:1:79
Neither key attests a profile or an occurrence. The common H1241 reference
is a discovery hint from the custodian. No anchor or source bytes assumed.
"""
from copy import deepcopy
import json
import sys
import unittest

import test_four_area_query as q
from area_audit import check

A='house:119:1:79'
B='house:119:1:80'
PAIR=(A,B)
PIN='3c4fc4435e5d258760394d23e95e73046b7969d69b68124d43257a14c98d81c8'
FIELDS=('clerk','rule','base','context','print','offer','voice','question','decision')
REASONS={
    'print':'Separate amendment print from House Report 119-38 unavailable.',
    'unbound':'Need exact Clerk header, floor designation and matching numbered decision.',
}


def verify(p):
    check(q.hp.DIGEST==PIN,'source edition')
    q.hp.verify('83',p)
    a=p['rejected']
    c=a['clerk']
    check(c['header'][:2]==['# Roll Call 80 | Bill Number: H. R. 1048',
          'Mar 27, 2025, 10:34 AM | 119th Congress, 1st Session'],'session')
    check('amendment No. 4 printed in House Report 119–38' in a['offer']['text']
          and 'MR. SELF' in a['offer']['text'] and 'Mr. SELF' in a['delay']['text']
          and 'demand a recorded vote' in a['delay']['text']
          and 'MR. SELF' in a['question']['text'] and 'were postponed' in a['question']['text']
          and 'The Clerk redesignated the amendment.' in a['question']['text']
          and 'ayes 92, noes 321, not voting 23, as follows: [Roll No. 80]' in a['question']['text'],
          'redesignation')
    detail=q.screen('Education','Evidence',B)
    check(detail['parent']=='119hr1048' and detail['date']=='2025-03-27'
          and detail['result']=='Failed' and detail['version']=='offered','wrong native route')
    expected={c['url']:c['header'],a['offer']['url']:a['offer']['text'].split('as follows: ')[1],
              a['result']['url']:a['result']['text']}
    for control in detail['open'][:-1]:
        doc=q.screen('Education','Evidence',B,control)
        check(doc['id']==B and doc['live_opened'] is False and
              expected.pop(doc['original_link_only'],None)==doc['excerpt'],'source drift')
    check(not expected,'missing native dependencies')


def documents():
    p=q.hp.load()['83']
    verify(p)
    a=p['rejected']
    out={}
    def add(stage,src,locator,day):
        body=src.get('header') or src['text']
        out[stage]=dict(id=B,stage=stage,edition_sha256=PIN,source_link_only=src['url'],
                        locator=locator,date=day,excerpt=body,excerpt_sha256=q.digest(body),
                        live_opened=False)
    add('clerk',a['clerk'],'House Roll 80 · header only','2025-03-27')
    add('rule',p['rule'],'H.Res. 242 · H.R. 1048 order of consideration',None)
    add('base',p['substitute'],'House Record PDF p. 25 · deemed substitute 119-1','2025-03-25')
    add('context',p['start'][1],'House Record PDF p. 26 · proposed §117(a)(1) · partial','2025-03-25')
    for stage,field,page,day in [('offer','offer',35,'25'),('voice','delay',36,'25'),
                                 ('question','question',9,'27'),('decision','result',10,'27')]:
        add(stage,a[field],f'House Record PDF p. {page} · amendment 4 · {stage}','2025-03-'+day)
    return out


def lookup(uid,stage=None):
    check(uid in PAIR and (stage is None or stage in FIELDS),'outside pair')
    docs=documents() if uid==B else {}
    if stage:
        return docs.get(stage,dict(id=uid,stage=stage,state='held',
                        reason=REASONS['print' if uid==B else 'unbound']))
    return dict(id=uid,archive_identity='verified' if docs else 'held',
        shared_file_hint='H1241',observed_anchor_verified=None,personal_vote=None,
        action=dict(measure='119hr1048',question='On Agreeing to the Amendment',
            designation='House Report 119-38 No. 4',offered='2025-03-25',recorded='2025-03-27',
            result='rejected',ayes=92,noes=321,not_voting=23) if docs else None,
        open=list(docs),held={f:REASONS['print' if docs else 'unbound'] for f in FIELDS if f not in docs},
        limits='Neither the line mapping in the numbered print nor a complete operative bill is established.'
               if docs else 'No transfer from another question in the same document.')


def check_span(uid,stage,opened):
    """Compare a supplied mark-free observation. A shared file is never itself a mismatch."""
    expected=lookup(uid,stage)
    if opened is None:
        return 'unobserved'
    if opened.get('id')!=uid or opened.get('stage')!=stage:
        return 'identity_conflict'
    if not opened.get('excerpt'):
        return 'link_only' if opened.get('source_link_only') or opened.get('file') else 'unobserved'
    if expected.get('state')=='held':
        return 'unverified'
    if opened.get('source_link_only')!=expected['source_link_only']:
        return 'different_edition_needs_review'
    if opened.get('locator')!=expected['locator'] or q.digest(opened['excerpt'])!=expected['excerpt_sha256']:
        return 'span_conflict'
    return 'exact_archived_span'


class Pair(unittest.TestCase):
    def test_exact(self):
        self.assertEqual(lookup(B)['action']['result'],'rejected')
        self.assertEqual(set(lookup(B)['held']),{'print'})
        for stage in lookup(B)['open']:
            self.assertEqual(check_span(B,stage,lookup(B,stage)),'exact_archived_span')
        self.assertIn('ayes appeared',lookup(B,'voice')['excerpt'])
        self.assertIn('insert ‘‘$1’’',lookup(B,'offer')['excerpt'])
        self.assertIn('$50,000 or more',lookup(B,'context')['excerpt'])

    def test_shared_file(self):
        for uid in PAIR:
            self.assertEqual(check_span(uid,'offer',dict(id=uid,stage='offer',file='H1241')),'link_only')
        self.assertIsNone(lookup(A)['action'])
        self.assertEqual(lookup(A)['open'],[])
        d=lookup(B,'offer')
        self.assertEqual(check_span(A,'offer',d),'identity_conflict')
        self.assertEqual(check_span(A,'offer',dict(d,id=A)),'unverified')
        self.assertEqual(check_span(B,'offer',dict(d,locator='H1241')),'span_conflict')
        self.assertEqual(check_span(B,'offer',dict(d,excerpt='adjacent proposal')),'span_conflict')
        self.assertEqual(check_span(B,'print',d),'identity_conflict')
        self.assertEqual(check_span(B,'offer',dict(d,source_link_only=q.hp.load()['83']['eh']['url'])),
                         'different_edition_needs_review')
        with self.assertRaises(ValueError):
            lookup('house:119:1:83')

    def test_substitution(self):
        for field,old,new in [('question','Roll No. 80','Roll No. 79'),
                              ('offer','No. 4','No. 3'),('result','rejected','agreed to')]:
            p=deepcopy(q.hp.load()['83'])
            s=p['rejected'][field]
            s['text']=s['text'].replace(old,new)
            with self.assertRaises(ValueError):
                verify(p)


if __name__=='__main__':
    print(json.dumps(lookup(*sys.argv[1:]),ensure_ascii=False,sort_keys=True))
