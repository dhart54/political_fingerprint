"""Offline Evidence coverage. Python 3.11+, checkpoints/area-audit.
python -B test_amendment_coverage.py --controls
python -B test_amendment_coverage.py SHA256 neutral.json
Append Evidence [house:118:1:688 ["exact listed control"]] to either.
Use the independent raw-byte pin and stripped inputs from test_amendment_join.
No default corpus or inferred ownership. Only joined rows with authenticated
outcomes are navigable. Report counts are per question, never per component.
"""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

import test_amendment_receipt as base
from test_amendment_receipt import join, existing, check, AREA

BASE='c00de58b38f1ae1f65a704c8c4aafd1dd39c95618ea9532e3e838e9ad785bfd4'
PACKET='b6daa5bd3d48dc1e85b82332d52ec939758c3b207609efa078d8156179f9c54b'
ROUTES='38c84fbeaf5fa19c29408bfac4bb0ca1ee0bc0301da0ec2342d034eb4d733e69'

# Already retained GovInfo HTML. Separate part heading, numbered heading
# and full amendment body after "10 Minutes" up to the next divider or
# Part B. Whitespace collapsed. Hashes cover UTF-8 bodies and, separately,
# canonical tuples of URL, part heading, numbered heading and body.
PRINTS={
    '202424':[
        "https://www.govinfo.gov/content/pkg/CRPT-118hrpt362/html/CRPT-118hrpt362.htm",
        "PART A--TEXT OF AMENDMENTS TO H.R. 5585 MADE IN ORDER",
        "1. An Amendment To Be Offered by Representative Crockett of Texas or Her Designee, Debatable for 10 Minutes",
        "Page 2, line 2, strike ``actively assisting, or''."],
    '2023688':[
        "https://www.govinfo.gov/content/pkg/CRPT-118hrpt280/html/CRPT-118hrpt280.htm",
        "PART A--TEXT OF AMENDMENTS TO H.R. 5283 MADE IN ORDER",
        "2. An Amendment To Be Offered by Representative Velazquez of New York or Her Designee, Debatable for 10 Minutes",
        "At the end of the bill, add the following: (d) Applicability.--The prohibition in subsection (a) does not apply to housing that the Secretary of the Interior certifies meets the following criteria: (1) The proposed housing is for specified aliens who were transported to the State of the proposed housing (the ``Destination State'') from another State (the ``Originating State''). (2) Such transport was funded, arranged, or otherwise assisted by the Originating State. (3) The Originating State-- (A) failed to provide more than 48 hours of notice to the Governor of the Destination State of such transport; (B) failed to provide the specified aliens being transported with full and truthful information regarding their destination and regarding the Destination State's assessment of the likely conditions for the specified aliens at their destination; (C) willfully, knowingly, or recklessly misrepresented, including through omission, to the transported specified aliens their destination, their right to refuse the transport, and the expected conditions for them at their destination; or (D) otherwise inveigled the specified aliens into such transport."],
}
PINS={
    '202424':('17c64d685516d8561c552c347651ca7a2a547d541c8256ba7e1aecd646c37bc5',
              'd413acb9b18c4a26abc9dee63caaa7a0627b944ef5c2a3ec0006049240a760a1'),
    '2023688':('94d7ecbb8e652ac67eec911ed9b3cfee4d31a3d1b4250a4d2c06a070e0eb7306',
               '46d7fd885eab422984b0d47cfdef43130198d0ab89bb9344b8688cad6822947f'),
}


def compare(s):
    # Comparison only after separate byte checks. Do not rewrite the excerpts.
    return (s.replace(chr(96)*2,'"').replace("''",'"').replace('‘‘','"')
            .replace('’’','"').replace('--','—').replace('’',"'").lower())


def extend(e,a,record):
    k=join.key(e)
    if k not in PINS or not record:
        return e
    check(existing.digest(record)==PINS[k][1],'wrong print source or designation')
    url,part,heading,text=record
    check(a['state']=='prior_comparison' and a['id']==e['id'] and
          a['printReceipt']['source']==url and a['printReceipt']['designation']==e['version']
          and a['episode'][0]==e['parent'] and e['sources']['print']['state']=='held'
          and part.startswith('PART A--TEXT OF AMENDMENTS TO '+e['measure']+' ')
          and e['version'].endswith(' A'+heading.split('.')[0]),'wrong article')
    offer=e['docs'][e['sources']['offer']['control']]['excerpt']
    check(join.pin(text.encode())==PINS[k][0] and
          join.pin(offer.encode())==a['offer']['spanSHA256'] and
          compare(text)==compare(offer),'wrong amendment wording')
    v=deepcopy(e)
    title='Committee print · '+e['version']
    name='Read locally · '+title
    kind='independent printed excerpt'
    v['sources']['print']=dict(state='available',kind=kind,control=name)
    v['docs'][name]=dict(document=title,original_link_only=url,locator=e['version'],
        excerpt=text,kind=kind,stage='print',measure=e['measure'],decision_date=e['date'],
        date=None,part_heading=part,article_heading=heading,span_sha256=PINS[k][0])
    return v


def catalog(data):
    check(join.pin(Path(base.__file__).read_bytes())==BASE,'wrong adapter')
    q=base.adapter()
    events=q.packet(AREA)
    q.routes(AREA,events)
    controls=join.report(join.baseline(),data)['rows']
    enriched=[extend(e,controls[join.key(e)],PRINTS.get(join.key(e))) for e in events]
    return q,controls,enriched


def bind(rows):
    data=join.archive()
    audit=join.report(rows,data)
    q,controls,events=catalog(data)
    # Pin full allowlist before restricting navigation to this input.
    check(existing.digest(events)==PACKET and
          existing.digest([(base.choice(e),e['docs']) for e in events])==ROUTES,'catalog drift')
    selected=[]
    deferred={}
    for k,a in audit['rows'].items():
        if not a['decision']:
            deferred[a['id']]=a['needs']
        elif k not in controls or a!=controls[k]:
            # A newly joined decision or corpus collision cannot silently
            # inherit a stronger standalone receipt.
            deferred[a['id']]=['review_changed_or_missing_receipt']
        else:
            selected.append(next(e for e in events if e['id']==a['id']))
    # The native packet validator requires a complete set. Run it on
    # the pinned set, filter the menu before any navigation, including back.
    original=q.routes
    q.CASES={AREA:lambda:events}
    q.PINS={AREA:PACKET}
    q.ROUTES={AREA:ROUTES}
    ids={e['id'] for e in selected}
    def routes(area,packet):
        return [pair for pair in original(area,packet) if pair[0]['id'] in ids]
    q.routes=routes

    def screen(*path):
        view=q.screen(AREA,*path)
        if path and path[-1] in ('Evidence','Other records'):
            view['open']=[{k:e[k] for k in ('id','measure','date','kind')} for e in view['open']]
        return view

    # Count only local documents opened via actual adapter controls.
    opened={}
    for item in screen('Evidence')['open']:
        uid=item['id']
        detail=screen('Evidence',uid)
        available=[]
        for stage,s in detail['sources'].items():
            if s['state']=='held':
                check('control' not in s,'held control')
                continue
            doc=screen('Evidence',uid,s['control'])
            check(doc['id']==uid and doc['stage']==stage and doc['excerpt']
                  and doc['decision_date']==detail['date'] and doc['live_opened'] is False,
                  'unbound local control')
            available.append(stage)
        opened[uid]=available
    counts={k:sum(k in v for v in opened.values()) for k in ('decision','offer','print')}
    check(len(opened)+len(deferred)==audit['scope'],'lost question')
    return dict(questions=audit['scope'],verified_outcomes=audit['verifiedDecisions'],
                unknown_outcomes=audit['scope']-audit['verifiedDecisions'],
                join_states=audit['states'],local=counts,inspectable=opened,
                deferred=deferred,personal_coverage=None,packet=PACKET),screen


def run(args):
    if args[:1]==['--controls']:
        rows,tag,path=join.baseline(),'seven-controls-only',args[1:]
    else:
        check(len(args)>=2,'provide external SHA256 and stripped file, or --controls')
        tag,file,*path=args
        rows=join.external(Path(file).read_bytes(),tag)
    report,screen=bind(rows)
    return dict(input_pin=tag,output=screen(*path) if path else report)



class Coverage(unittest.TestCase):
    def test_real_control_parity(self):
        rows=join.baseline()
        old=join.report(rows,join.archive())
        r,screen=bind(rows)
        self.assertEqual(r['join_states'],old['states'])
        self.assertEqual(r['verified_outcomes'],old['verifiedDecisions'])
        self.assertEqual((r['questions'],r['unknown_outcomes']),(7,2))
        self.assertEqual(r['local'],dict(decision=5,offer=5,print=4))
        self.assertEqual(r,bind(rows[::-1])[0])
        self.assertIsNone(r['personal_coverage'])
        for k in PINS:
            uid=next(x['id'] for x in rows if join.key(x)==k)
            path=('Evidence',uid)
            detail=screen(*path)
            self.assertEqual(base.screen(*path)['sources']['print']['state'],'held')
            doc=screen(*path,detail['sources']['print']['control'])
            self.assertEqual(doc['span_sha256'],PINS[k][0])
            self.assertEqual(doc['original_link_only'],PRINTS[k][0])
            self.assertFalse(doc['live_opened'])
            for stage in ('offer','decision'):
                name=detail['sources'][stage]['control']
                self.assertEqual(screen(*path,name)['excerpt'],base.screen(*path,name)['excerpt'])
        self.assertEqual(screen('Evidence','house:118:2:214')['sources']['print']['state'],'held')

    def test_no_transferred_proof(self):
        _,controls,events=catalog(join.archive())
        e=next(v for v in base.build() if join.key(v)=='2023688')
        a=controls['2023688']
        self.assertEqual(extend(e,a,None),e)
        for replacement in (PRINTS['202424'],PRINTS['2023688'][:3]+[base.SPANS['2023688']],
                            ['https://www.govinfo.gov/content/pkg/BILLS-118hr5283enr']+PRINTS['2023688'][1:]):
            with self.assertRaises(ValueError):
                extend(e,a,replacement)
        with self.assertRaises(ValueError):
            extend(dict(e,version='118-280 C12'),a,PRINTS['2023688'])
        original=deepcopy(events)
        _,screen=bind(join.baseline())
        with self.assertRaises(ValueError):
            screen('Evidence',e['id'],'Read locally · Committee print · 118-280 C12')
        self.assertEqual(events,original)

    def test_nested_scope(self):
        rows=[r for r in join.baseline() if join.key(r) in ('2023688','2023410')]
        r,screen=bind(rows)
        self.assertEqual(r['unknown_outcomes'],1)
        self.assertEqual(r['local'],dict(decision=1,offer=1,print=1))
        path=('Evidence','house:118:1:688','Read locally · Committee print · 118-280 A2')
        self.assertEqual(screen(*path,'Other records'),screen('Evidence'))
        self.assertEqual(len(screen('Evidence')['open']),1)
        for uid in ('house:118:1:410','house:118:2:24'):
            with self.assertRaises(ValueError):
                screen(*path,'Other records',uid)
        for change in (dict(outcome='Passed'),dict(date='2023-11-29'),dict(measure='118hr5585')):
            result,view=bind([dict(next(r for r in rows if join.key(r)=='2023688'),**change)])
            self.assertEqual(result['unknown_outcomes'],1)
            self.assertFalse(view('Evidence')['open'])

    def test_no_partial_file_as_corpus(self):
        blob=json.dumps(join.baseline()).encode()
        for digest in (join.pin(blob),'0'*64):
            with self.assertRaises(ValueError):
                join.external(blob,digest)
        with self.assertRaises(ValueError):
            bind(join.baseline()*2)


if __name__=='__main__':
    print(json.dumps(run(sys.argv[1:]),ensure_ascii=False,sort_keys=True))
