"""Private, offline. From checkpoints/area-audit, Python 3.11+:
python -B test_retained_decisions.py --inventory
python -B test_retained_decisions.py Evidence [ID ["exact listed control"]]
python -B test_retained_decisions.py --match SHA256 neutral.json
--match checks candidates only against the independently pinned stripped
projection or full ledger accepted by test_amendment_join. It changes nothing.
"""
from copy import deepcopy
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
import unittest

import test_amendment_receipt as base
from test_amendment_receipt import existing, join, check, AREA

ROOT=Path(__file__).resolve().parents[1]
PINS={
    'presentation/verify.py':'d2771b241c5063aaad925f9ab57587026b70ff5121d24b39ea5668c91863fdd3',
    'presentation/proof.json':'ccc0466bf0c4ade929bd0716c13cdb7fa2963cff18bcc3de0521aeaaa10bf760',
    'presentation/scope.ndjson':'1f18c80475c469ac056770843f271b6df64d511c7916384a5440673c9aa38026',
    'stage-verifier/accepted.ndjson':'c15b562a5a837d215c6a7ceec28d2fdd88cf7013a679ead6427a62c7e92ae886',
    'hr4665/accepted.ndjson':'97e43e98fc548a587b60e4399fdcc2bf049121c6e6c78809f79c28b0cb1ade06',
}
CASES={'202360','2023259','2023260'}
EVENTS='44a137dbeee3d4bbbf70563c2b93149af933a991de74d334f2a9c5a9f2baf47d'
ROUTES='41ca6e51c1680929724413175a97a0d3b54d62fdfb9208041cee11a030664826'


def read(name):
    raw=(ROOT/name).read_bytes()
    check(join.pin(raw)==PINS[name],'wrong evidence edition')
    return raw


def verifier():
    read('presentation/verify.py')
    spec=spec_from_file_location('_retained_presentation',ROOT/'presentation/verify.py')
    module=module_from_spec(spec)
    prior=sys.path[:]
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path[:]=prior
    return module


def packets():
    rows=[json.loads(s) for s in read('presentation/scope.ndjson').splitlines()]
    proof=json.loads(read('presentation/proof.json'))
    check(len(rows)==3 and {r['roll'] for r in rows}==CASES==proof.keys(),'wrong cohort')
    return rows,proof


def event(verify,r,p):
    v=verify(r,p)
    k=r['roll']
    n=r['printed']
    day=v['recorded']
    check(k in CASES and v['scope']=='individual-amendment' and
          v['question']==join.six.QUESTION and v['decision']['action']==v['action']==v['offer']['action']
          and p['printed']==p['offer'] and 'redesignated the amendment' in p['question'],
          'not a single resumed question')
    pre=k=='202360'
    version='Record preprint 53' if pre else '118-108 A'+n
    measure='H.R. '+v['parent'][5:]
    docs={}
    def add(stage,label,source,locator,body,record_day):
        name='Read locally · '+label
        check(name not in docs and body and locator and
              source.startswith('https://www.govinfo.gov/content/pkg/'),'wrong source')
        docs[name]=dict(document=label,stage=stage,original_link_only=source,
                        locator=locator,date=record_day,measure=measure,excerpt=body)
    add('print',version if pre else 'Committee print · '+version,p['printSource'],
        'H326 · No. 53' if pre else 'p. 8 · '+version,p['printed'],'2023-01-25' if pre else None)
    add('offer','Floor offer · '+version,p['offerSource'],r['page'],p['offer'],day)
    add('question','Resumed question · '+version,p['questionSource'],v['decision']['page'],
        p['question'],day)
    add('result','Recorded decision · Roll '+k[4:],p['resultSource'],v['decision']['page'],
        dict(aggregate_record=p['tally'],disposition=p['result']),day)
    docs['Read locally · Recorded decision · Roll '+k[4:]]['question_start_link_only']=p['questionSource']
    return dict(id=v['action'],measure=measure,parent=v['parent'],date=day,stage='House',
                question=v['question'],version=version,result=v['decision']['result'],
                kind='House Roll '+k[4:]+' · '+version,clerk_link_only=p['clerk'],
                limit='One recorded amendment decision. The earlier voice indication is preliminary. Bill passage and enactment are separate.',
                docs=docs)


def events():
    rows,proof=packets()
    verify=verifier().verify
    return [event(verify,r,proof[r['roll']]) for r in sorted(rows,key=lambda r:int(r['roll'][4:]))]


def screen(*path):
    check(join.pin(Path(base.__file__).read_bytes())==
          'c00de58b38f1ae1f65a704c8c4aafd1dd39c95618ea9532e3e838e9ad785bfd4','adapter edition')
    q=base.adapter()
    q.CASES={AREA:events}
    q.PINS={AREA:EVENTS}
    q.ROUTES={AREA:ROUTES}
    return q.screen(AREA,*path)


def inventory():
    excluded={join.key(r) for r in join.baseline()}
    found={}
    for e in events():
        found[join.key(e)]=dict(id=e['id'],measure=e['parent'],date=e['date'],
                                question=e['question'],result=e['result'],lane='local')
    # Secondary intake only. No claim of full spans in the accepted projections.
    for lane in ('stage-verifier','hr4665'):
        for line in read(lane+'/accepted.ndjson').splitlines():
            a=json.loads(line)
            c=a['clerk']
            k=a.get('roll') or a['frozen']['roll']
            q=a.get('recorded') or a['question']
            o=a.get('floor') or a['offer']
            t=a.get('printed') or a['printed_role']
            congress=c['measure'][:3]
            check(k not in found and k==c['day'][:4]+c['roll'] and
                  c['question']==join.six.QUESTION and
                  c['measure']==congress+'hr'+t['bill'] and
                  a['sources']['clerk_url']=='https://clerk.house.gov/Votes/'+k and
                  all(q[f]==c[f] for f in ('roll','totals','result')) and
                  o['text_sha256']==t['text_sha256'] and o['number']==t['number']==q['number']
                  and o['citation']==q['citation'] and o['presenter']==q['presenter']
                  and q['roll_page'] and q['result_page'],'unbound intake')
            found[k]=dict(id=f"house:{congress}:{c['session']}:{c['roll']}",measure=c['measure'],
                          date=c['day'],question=c['question'],result=c['result'],lane=lane)
    check(not excluded.intersection(found),'overlap with seven')
    return found


def reconcile(rows,candidates):
    index={r['id']:r for r in rows}
    check(len(index)==len(rows),'duplicate question')
    def state(e):
        r=index.get(e['id'])
        if not r:
            return 'outside_projection'
        if any(r[k]!=e[k] for k in ('measure','date','question')):
            return 'identity_hold'
        if r['outcome'] is None:
            return 'identity_only'
        if join.OUTCOMES.get(r['outcome'].strip().lower())!=e['result']:
            return 'outcome_hold'
        return 'corroborated'
    return {k:dict(lane=e['lane'],status=state(e)) for k,e in candidates.items()}


class Retained(unittest.TestCase):
    def test_archive_boundary(self):
        a=inventory()
        self.assertEqual({d:sum(v['lane']==d for v in a.values()) for d in
                          ('local','stage-verifier','hr4665')},
                         {'local':3,'stage-verifier':5,'hr4665':34})
        self.assertEqual(len(set(e['id'] for e in a.values())),42)
        self.assertFalse({'2026149','2023462','2023575'} & a.keys())

    def test_open_each(self):
        before=base.screen('Evidence')
        menu=screen('Evidence')
        self.assertEqual(len(menu['open']),3)
        for item in menu['open']:
            path=('Evidence',item['id'])
            detail=screen(*path)
            docs={}
            for name in detail['open'][:-1]:
                doc=screen(*path,name)
                self.assertEqual(doc['id'],item['id'])
                self.assertFalse(doc['live_opened'])
                docs[doc['stage']]=doc['excerpt']
            self.assertEqual(set(docs),{'print','offer','question','result'})
            self.assertEqual(docs['print'],docs['offer'])
            self.assertIn('[Roll No. '+item['id'].split(':')[-1]+']',docs['result']['aggregate_record'])
            self.assertIn('were postponed',docs['question'])
            self.assertEqual(docs['result']['disposition'],'So the amendment was rejected.')
            self.assertEqual(screen(*path,name,'Other records'),menu)
        self.assertEqual(before,base.screen('Evidence'))

    def test_adjacent(self):
        rows,proof=packets()
        verify=verifier().verify
        row=next(r for r in rows if r['roll']=='2023259')
        for field in ('question','tally','printed','offer'):
            p=deepcopy(proof['2023259'])
            p[field]=proof['2023260'][field]
            with self.assertRaises(ValueError):
                event(verify,row,p)
        with self.assertRaises(ValueError):
            screen('Evidence','house:118:1:259','Read locally · Committee print · 118-108 A11')
        with self.assertRaises(ValueError):
            screen('Evidence','house:118:1:60','Read locally · Record preprint 35')

    def test_match_boundary(self):
        a=inventory()
        row=dict(join.gate.metadata('2023259',277,'2023-06-14'),
                 question=join.six.QUESTION,outcome='Failed')
        for delta,status in [({},'corroborated'),({'outcome':None},'identity_only'),
                             ({'outcome':'Passed'},'outcome_hold'),
                             ({'question':'On Passage'},'identity_hold'),
                             ({'measure':'118hr21'},'identity_hold'),
                             ({'date':'2023-06-15'},'identity_hold')]:
            r=reconcile([dict(row,**delta)],a)
            self.assertEqual(r['2023259']['status'],status)
            self.assertEqual(r['2023260']['status'],'outside_projection')
        with self.assertRaises(ValueError):
            reconcile([row,row],a)


def run(args):
    if args==['--inventory']:
        return dict(ledger=None,candidates=inventory())
    if args[:1]==['--match']:
        check(len(args)==3,'expected SHA256 and stripped input')
        rows=join.external(Path(args[2]).read_bytes(),args[1])
        return dict(ledger=args[1],questions=len(rows),checks=reconcile(rows,inventory()))
    return screen(*args)


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1:]),sort_keys=True,ensure_ascii=False))
