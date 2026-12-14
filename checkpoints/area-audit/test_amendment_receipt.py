"""Private read-only extension of the existing Evidence screen. Python 3.11+.
python -B test_amendment_receipt.py Evidence
Append the exact reference, then a listed local control. Other records returns
to the list. No roll pages opened. Original links are citations only.
"""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

import test_amendment_join as join
import test_four_area_query as existing
from area_audit import check

AREA = 'House amendments'
JOIN = '5cbae128b09ea719cc53b99034a963228e77fbe709a44dcbabb55cd6e04f4d7b'
ADAPTER = 'c249c5fa47522e19f73a8f1860b42c744822e26ed81e379a780c5271c377ac1e'
PROOF = '88cd6a5dd854c6f87dc24b78d069d440284314cbbcfc244be612e294d5c72fc0'
EVENT_PIN = 'fb79fc75519c55b97486587e1a15b261eb4025d922d41374ab77f842b7e0d58a'
ROUTE_PIN = '790f137770b8c1ed2008a31c046b8e5158263cc49a6517ca71d3b47fde777985'

# Retained offer spans only, matched to the earlier OFFER hashes. Never used
# as committee print text or a transcript of the recorded decision.
SPANS = {
    '202424': "Page 2, line 2, strike ‘‘actively assisting, or’’.",
    '2023688': "At the end of the bill, add the following: (d) APPLICABILITY.—The prohibition in subsection (a) does not apply to housing that the Secretary of the Interior certifies meets the following criteria: (1) The proposed housing is for specified aliens who were transported to the State of the proposed housing (the ‘‘Destination State’’) from another State (the ‘‘Originating State’’). (2) Such transport was funded, arranged, or otherwise assisted by the Originating State. (3) The Originating State— (A) failed to provide more than 48 hours of notice to the Governor of the Destination State of such transport; (B) failed to provide the specified aliens being transported with full and truthful information regarding their destination and regarding the Destination State’s assessment of the likely conditions for the specified aliens at their destination; (C) willfully, knowingly, or recklessly misrepresented, including through omission, to the transported specified aliens their destination, their right to refuse the transport, and the expected conditions for them at their destination; or (D) otherwise inveigled the specified aliens into such transport.",
    '2024214': "Page 2, strike line 17 and all that follows through line 19, and redesignate succeeding provisions accordingly. Strike the term ‘‘Biden’’ each place such term appears.",
}


def receipt(k, row, a, designation, evidence, span):
    """Projection of joined evidence. No caller-provided URLs in the screen."""
    d, o, p = a['decision'], a['offer'], a['printReceipt']
    check(row['id']==a['id'] and join.key(row)==k and row['question']==join.six.QUESTION,
          'wrong action')
    hint = a['indexHint']
    check(row['measure']==hint['parent'] and row['date']==hint['recordDay'],'wrong route')
    roll = k[4:]
    measure = 'H.R. '+row['measure'][5:]
    label = f"{measure} · House Roll {roll} · amendment decision"
    event = dict(id=a['id'], parent=row['measure'], date=row['date'], measure=measure,
                 stage='House', question=row['question'], kind=label,
                 result=None, version=designation if o else None, clerk_link_only=a['clerk'],
                 limit='This question concerns an amendment. Bill passage and subsequent law are separate actions.',
                 sources={}, docs={})
    states, docs = event['sources'], event['docs']

    def add(key, title, url, locator, body, mode):
        control = 'Read locally · '+title
        check(body and locator and url.startswith('https://www.govinfo.gov/content/pkg/')
              and control not in docs,'missing source')
        states[key]=dict(state='available',kind=mode,control=control)
        docs[control]=dict(document=title,original_link_only=url,locator=locator,
                           excerpt=body,kind=mode,stage=key,measure=measure,
                           decision_date=row['date'],date=row['date'] if key=='decision' else None)

    def hold(key, reason):
        states[key]=dict(state='held',reason=reason)

    if d:
        check(str(d['roll'])==roll and row['date'] in d['source'],'wrong question date')
        event['result']=d['result']
        tally={field:d[field] for field in ('ayes','noes','present') if d.get(field) is not None}
        body=dict(roll=d['roll'],question=row['question'],result=d['result'],aggregate=tally)
        if evidence:
            body['record_result_excerpt']=evidence['result']
        add('decision',f"Recorded outcome metadata · Roll {roll} · "+row['date'],d['source'],d['page'],
            body,'verified aggregate metadata'+(' and result excerpt' if evidence else ' only'))
    else:
        hold('decision','Recorded outcome unavailable')
    if o:
        event['offer_date']=o['date']
        if k=='2023688':
            event['designation_note']='The floor designation and report agree on A2. The conflicting Digest reference is excluded.'
        if span and join.pin(span.encode())==o['spanSHA256']:
            add('offer',f"Floor offer · {designation} · "+o['date'],o['source'],o['page'],
                span,'exact offered excerpt')
            docs[states['offer']['control']]['date']=o['date']
        else:
            hold('offer','Exact local offer absent or unverified')
    else:
        hold('offer','Offer identity or dated wording unavailable')
    if p and p['spanSHA256'] and evidence and p['designation']==designation and (
            evidence['printSource']==p['source'] and
            join.pin(evidence['printed'].encode())==p['spanSHA256']):
        add('print','Committee print · '+designation,p['source'],designation,
            evidence['printed'],'independent printed excerpt')
    elif p and not p['spanSHA256']:
        hold('print','Prior comparison only. Independent printed excerpt unavailable here.')
    else:
        hold('print','Independent printed wording unverified')
    return event


def build():
    check(join.pin(Path(join.__file__).read_bytes())==JOIN,'gate edition')
    data=join.archive()
    rows=join.baseline()
    joined=join.report(rows,data)['rows']
    raw=(join.HERE.parent/'printed/proof.json').read_bytes()
    check(join.pin(raw)==PROOF,'wrong archived print')
    proof=json.loads(raw)
    events=[]
    for row in sorted(rows,key=join.key):
        k=join.key(row)
        e=proof[k] if k in ('2023219','2023341') else None
        span=e['offer'] if e else SPANS.get(k)
        events.append(receipt(k,row,joined[k],data[2][k]['designation'],e,span))
    return events


def choice(event):
    return {k:v for k,v in event.items() if k not in ('parent','stage','question','result','version','docs')}


def adapter():
    # Isolated module instance. Existing screen, packet, routes, source
    # navigation and digest checks execute unchanged. No global patching.
    path=Path(existing.__file__)
    check(join.pin(path.read_bytes())==ADAPTER,'screen edition')
    spec=importlib.util.spec_from_file_location('_private_amendment_screen',path)
    q=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)
    q.CASES={AREA:build}
    q.PINS={AREA:EVENT_PIN}
    q.ROUTES={AREA:ROUTE_PIN}
    q.choice=choice
    q.documents=lambda event:event['docs']
    return q


def screen(*path):
    view=adapter().screen(AREA,*path)
    if path and path[-1] in ('Evidence','Other records'):
        view['open']=[{k:e[k] for k in ('id','measure','date','kind')} for e in view['open']]
    return view


class Receipt(unittest.TestCase):
    def test_real_navigation(self):
        self.assertEqual(screen()['open'],['Evidence'])
        listing=screen('Evidence')
        self.assertEqual(len(listing['open']),7)
        counts={'decision':0,'offer':0,'print':0}
        for item in listing['open']:
            path=('Evidence',item['id'])
            detail=screen(*path)
            self.assertEqual(detail['question'],join.six.QUESTION)
            for name,src in detail['sources'].items():
                if src['state']=='held':
                    self.assertNotIn('control',src)
                    continue
                counts[name]+=1
                selection=(*path,src['control'])
                opened=screen(*selection)
                self.assertFalse(opened['live_opened'])
                self.assertEqual(opened['id'],item['id'])
                self.assertEqual(opened['packet_sha256'],EVENT_PIN)
                self.assertEqual(screen(*selection,'Other records'),listing)
                if name=='offer':
                    key=join.key(item)
                    self.assertEqual(join.pin(opened['excerpt'].encode()),
                                     join.report(join.baseline(),join.archive())['rows'][key]['offer']['spanSHA256'])
        self.assertEqual(counts,dict(decision=5,offer=5,print=2))

    def test_cross_day_and_holds(self):
        path=('Evidence','house:118:1:688')
        v=screen(*path)
        self.assertEqual((v['version'],v['offer_date'],v['date']),('118-280 A2','2023-11-29','2023-11-30'))
        self.assertNotIn('C12',json.dumps(v))
        decision=screen(*path,v['sources']['decision']['control'])
        self.assertEqual(decision['excerpt']['aggregate'],dict(ayes=206,noes=223,present=1))
        self.assertEqual(decision['locator'],'H6027–28')
        self.assertEqual(v['sources']['print']['state'],'held')
        a=screen('Evidence','house:118:2:214')
        self.assertEqual((a['version'],a['result']),('118-511 B6','rejected'))
        self.assertEqual(a['sources']['print']['state'],'held')
        self.assertEqual(screen('Evidence','house:118:1:410')['open'],['Other records'])
        with self.assertRaises(ValueError):
            screen(*path,a['sources']['offer']['control'])
        with self.assertRaises(ValueError):
            screen(*path,v['sources']['offer']['control'].replace('A2','C12'))

    def test_reject_replacement(self):
        q=adapter()
        rows=build()
        for field,value in [('date','2023-07-20'),('question','On Passage'),
                            ('version','118-147 A5'),('id','house:118:1:342')]:
            altered=deepcopy(rows)
            altered[1][field]=value
            with self.assertRaises(ValueError):
                q.screen(AREA,'Evidence',rows=altered)
        altered=deepcopy(rows)
        for doc in altered[1]['docs'].values():
            doc['original_link_only']='https://www.govinfo.gov/content/pkg/BILLS-118hr3935enr/html/BILLS-118hr3935enr.htm'
        with self.assertRaises(ValueError):
            q.screen(AREA,'Evidence',rows=altered)
        data=join.archive()
        row=next(r for r in join.baseline() if join.key(r)=='2024214')
        a=join.report([row],data)['rows']['2024214']
        for span in (None, SPANS['202424']):
            v=receipt('2024214',row,a,'118-511 B6',None,span)
            self.assertEqual(v['sources']['offer']['state'],'held')
            self.assertEqual(v['sources']['decision']['state'],'available')

    def test_isolation(self):
        before={area:existing.screen(area,'Evidence') for area in existing.CASES}
        screen('Evidence','house:118:1:341')
        self.assertNotIn(AREA,existing.CASES)
        self.assertEqual(before,{area:existing.screen(area,'Evidence') for area in existing.CASES})
        with self.assertRaises(ValueError):
            screen('Evidence','house:119:1:23')


if __name__=='__main__':
    print(json.dumps(screen(*sys.argv[1:]),ensure_ascii=False,sort_keys=True))
