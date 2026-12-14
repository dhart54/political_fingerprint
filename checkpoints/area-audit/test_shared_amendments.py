"""Private offline question route. From checkpoints/area-audit, Python 3.11+:
python -B test_shared_amendments.py [Evidence [ID ["exact listed control"]]]
Append "Other records" after a source to return to the list. --local is
operator-only. No census, owner evidence, access to live sources or HTML.
"""
import json
from pathlib import Path
import re
import sys
import unittest

import test_amendment_coverage as original
import test_retained_decisions as retained
from test_amendment_receipt import join
from test_amendment_receipt import check, existing, AREA

base=original.base
PACKET='7cec3a35b519d025f52d9f4a44ae8d6f7b71bc63af0193e96be32fd370c1f37d'
ROUTES='619f25ebbf21046968f38022089c9ac3ea343c9fd5d21ef5c8b820b994325e20'
ORDER=('print','offer','voice','question','decision')
LABELS=dict(print='Printed proposal',offer='Floor offer',voice='Preliminary voice indication',
            question='Resumed question',decision='Recorded disposition')


def project(e,p):
    k=join.key(e)
    roll=k[4:]
    day=e['date']
    sources={}
    refs={}
    for doc in e['docs'].values():
        stage=doc['stage']
        stage='decision' if stage=='result' else stage
        check(stage in ORDER and stage not in refs,'duplicate stage')
        refs[stage]=dict(doc,stage=stage)
    if p is not None:
        n=re.search(r'(\d+)$',e['version'])[1]
        voice=re.search(r'(ayes|noes) appeared to have it',p['delay'])
        check(p['clerk']==e['clerk_link_only'] and p['clerk'].endswith('/'+k)
              and p['offer']==refs['offer']['excerpt']==p['printed']==refs['print']['excerpt']
              and p['question'].startswith('AMENDMENT NO. '+n+' OFFERED ')
              and voice and voice[1]+' prevailed by voice vote' in p['question']
              and 'will be postponed' in p['delay'] and 'were postponed' in p['question']
              and p['question'].endswith('A recorded vote was ordered.')
              and p['tally'].endswith('[Roll No. '+roll+']')
              and p['result']=='So the amendment was '+e['result']+'.','different proceedings')
        for stage,field in [('voice','delay'),('question','question')]:
            url=p[field+'Source']
            check('/CREC-'+day+'/' in url,'wrong Record day')
            locator=(refs['decision']['locator'] if stage=='question' else
                     e['version']+' · postponement after floor offer · '+refs['offer']['locator'])
            refs[stage]=dict(excerpt=p[field],original_link_only=url,locator=locator,
                             stage=stage,date=day,document=LABELS[stage])
        refs['decision']=dict(stage='decision',date=day,document=LABELS['decision'],
            original_link_only=p['resultSource'],question_start_link_only=p['questionSource'],
            locator=refs['decision']['locator'],excerpt=dict(aggregate=p['tally'],result=p['result']))
    docs={}
    tag=e['id']
    for stage in ORDER:
        if stage not in refs:
            reason=e.get('sources',{}).get(stage,{}).get('reason','No verified local excerpt for this stage.')
            sources[stage]=dict(state='held',reason=reason)
            continue
        doc=refs[stage]
        title=LABELS[stage]
        if stage=='print':
            title='Record preprint' if k=='202360' else 'Committee print'
        if stage=='decision' and p is None:
            title+=' · aggregate metadata only'
        control=title+' · '+tag
        check(doc['excerpt'] and doc['original_link_only'].startswith('https://www.govinfo.gov/content/pkg/'),
              'incomplete local source')
        docs[control]=dict(doc,decision_date=day,measure=e['measure'],designation=e['version'])
        sources[stage]=dict(state='local',control=control)
    return dict(id=tag,parent=e['parent'],measure=e['measure'],date=day,question=e['question'],
                stage='House',version=e['version'],kind='House Roll '+roll+' · '+(e['version'] or 'designation unverified'),
                clerk_link_only=e['clerk_link_only'],sources=sources,docs=docs,
                scope='Amendment question only. Original links are citations. Individual votes are outside this view.',
                **({'designation_note':e['designation_note']} if 'designation_note' in e else {}))


def events():
    check(join.pin(Path(original.__file__).read_bytes())=='43926d38a156ec5237318c278ecb5c933ea01662c1ba4d62081b3b84a209439b'
          and join.pin(Path(retained.__file__).read_bytes())=='b0c6cfe4cb09b356dfdac3620199d584da0df8965c1fe2f4435009f4e13a0f71',
          'wrong producer')
    _,_,first=original.catalog(join.archive())
    second=retained.events()
    check(existing.digest(first)==original.PACKET and existing.digest(second)==retained.EVENTS,'wrong input packet')
    raw=(join.HERE.parent/'printed/proof.json').read_bytes()
    check(join.pin(raw)==base.PROOF,'wrong printed evidence')
    prior=json.loads(raw)
    proof={k:prior[k] for k in ('2023219','2023341')}
    proof.update(retained.packets()[1])
    rows=sorted(first+second,key=lambda e:(e['date'],int(e['id'].split(':')[-1])))
    check(len({e['id'] for e in rows})==len(rows),'reused action')
    return [project(e,proof.get(join.key(e))) for e in rows]


def route():
    q=base.adapter()
    rows=events()
    q.CASES={AREA:lambda:rows}
    q.PINS={AREA:PACKET}
    q.ROUTES={AREA:ROUTES}
    def screen(*path):
        view=q.screen(AREA,*path)
        if path and path[-1] in ('Evidence','Other records'):
            view['open']=[{k:e[k] for k in ('id','date','measure','kind')} for e in view['open']]
        return view
    return screen


def local(screen):
    counts={stage:0 for stage in ORDER}
    full=0
    items=screen('Evidence')['open']
    for row in items:
        path=('Evidence',row['id'])
        detail=screen(*path)
        stages=[]
        for control in detail['open'][:-1]:
            doc=screen(*path,control)
            check(doc['id']==row['id'] and doc['live_opened'] is False and
                  detail['sources'][doc['stage']]['control']==control,'cross-route source')
            stages.append(doc['stage'])
            counts[doc['stage']]+=1
        full+=tuple(stages)==ORDER
    return dict(local_questions=len(items),local_sources=counts,all_five_stages=full,
                census_membership=None,personal_coverage=None,packet=PACKET)


class Shared(unittest.TestCase):
    def setUp(self):
        self.screen=route()

    def test_local(self):
        a=local(self.screen)
        self.assertEqual(a['local_questions'],10)
        self.assertEqual(a['local_sources'],dict(print=7,offer=8,voice=5,question=5,decision=8))
        self.assertEqual(a['all_five_stages'],5)
        self.assertIsNone(a['census_membership'])
        self.assertIsNone(a['personal_coverage'])

    def test_from_same_question(self):
        s=self.screen
        path=('Evidence','house:118:1:259')
        docs=[s(*path,c) for c in s(*path)['open'][:-1]]
        self.assertEqual(tuple(d['stage'] for d in docs),ORDER)
        self.assertEqual(docs[0]['excerpt'],docs[1]['excerpt'])
        self.assertIn('ayes appeared to have it',docs[2]['excerpt'])
        self.assertIn('amendment No. 10, printed in part A',docs[3]['excerpt'])
        self.assertIn('ayes 207, noes 225',docs[4]['excerpt']['aggregate'])
        self.assertEqual(docs[4]['excerpt']['result'],'So the amendment was rejected.')
        self.assertEqual(s(*path,s(*path)['open'][0],'Other records'),s('Evidence'))
        neighbor='house:118:1:260'
        for name in s(*path)['open'][:-1]:
            with self.assertRaises(ValueError):
                s('Evidence',neighbor,name)
        other=s(*path,s(*path)['open'][2],'Other records',neighbor)
        self.assertEqual(other['version'],'118-108 A11')
        self.assertIn('noes appeared',s('Evidence',neighbor,other['open'][2])['excerpt'])
        with self.assertRaises(ValueError):
            project(next(e for e in retained.events() if e['id']==neighbor),retained.packets()[1]['2023259'])

    def test_partial(self):
        s=self.screen
        self.assertEqual(s('Evidence','house:118:1:410')['open'],['Other records'])
        partial=s('Evidence','house:118:2:214')
        self.assertEqual(partial['sources']['print']['state'],'held')
        self.assertIn('metadata only',partial['sources']['decision']['control'])
        with self.assertRaises(ValueError):
            s('Evidence',partial['id'],'Committee print · '+partial['id'])
        self.assertNotIn('C12',json.dumps(s('Evidence','house:118:1:688')))
        self.assertEqual(s('Evidence','house:118:1:60')['version'],'Record preprint 53')
        self.assertEqual(s('Evidence','house:118:1:341')['version'],'118-147 A10')


if __name__=='__main__':
    screen=route()
    print(json.dumps(local(screen) if sys.argv[1:]==['--local'] else screen(*sys.argv[1:]),
                     ensure_ascii=False,sort_keys=True))
