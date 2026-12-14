"""Private Python 3.11+ audit. Run beside test_recommit_gate.py. No reader HTML.
python -B test_question_admission.py LEDGER_SHA ledger.json
python -B test_question_admission.py LEDGER_SHA ledger.json READER_SHA OBS_SHA obs.json REVIEW_SHA review.json
All pins are independent SHA256 of raw bytes. Verify reader locally before capture.
Ledger is the existing 1949-row stripped schema. Both optional files have exactly
{"edition":READER_SHA,"ledger":LEDGER_SHA,"rows":[...]}. No marks or free text.
One observation per source slot: route, ref (opaque stable slot unique on route),
visible (SHA256 of visible claim UTF8), id (House key), url (https or null),
excerpt (opened local excerpt SHA256 or null for link only).
Review rows repeat route/ref/visible/id and add use, kind, measure, receipt.
Only supply a review after separately attesting this exact slot's reliance and
pinning that decision in receipt (SHA256). Omit unreviewed rows. use is
context, decision (question identity), passed (successful House bill passage),
operative (voted instrument), or result_print (resulting House print).
kind is the independently documented intended action class, measure its target.
Different source slots for one statement get separate refs. No owner transfer.
No automatic legal, policy, personal, publication or comprehension conclusion.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest

GATE='9760e3d375177fa1f91c7d8b3c8d951535c539863fb0c63cc4fe47031d0cac2b'
if sha256(Path(__file__).with_name('test_recommit_gate.py').read_bytes()).hexdigest()!=GATE:
    raise ValueError('wrong parser edition')
import test_recommit_gate as gate
from test_recommit_gate import need, sha, no_repeats

# Projections from pinned rule overlay and reader adapter. Passage is a question
# family even when the bill failed. EH is resulting text, never proof by itself
# of the exact floor instrument. A material excerpt does not seal a whole bill.
CONTROL={
    'house:119:1:188': ('119hres566', '2025-07-02', 'On Agreeing to the Amendment', 'rule_amendment', 'offer_only', 'operative', 'https://www.govinfo.gov/content/pkg/CREC-2025-07-02/pdf/CREC-2025-07-02-house.pdf#page=18', 'b2934d19961738656daf2badf1a7ed482a264ca5e62a5656184063cda0269d67'),
    'house:119:1:189': ('119hres566', '2025-07-03', 'On Agreeing to the Resolution, as Amended', 'rule', 'reconstructed_rule', None, 'https://www.govinfo.gov/content/pkg/BILLS-119hres566eh/html/BILLS-119hres566eh.htm', '3cceaa95a24cd17528ee1513c3632f15fa733a23702ae95a47948fa12fdb6bbc'),
    'house:119:1:190': ('119hr1', '2025-07-03', 'On Motion to Concur in the Senate Amendment', 'concurrence', 'missing_senate_text', None, None, None),
    'house:119:2:40': ('119hres1014', '2026-01-22', 'On Agreeing to the Amendment', 'rule_amendment', 'offer_only', 'operative', 'https://www.govinfo.gov/content/pkg/CREC-2026-01-22/pdf/CREC-2026-01-22-house.pdf#page=9', 'b82d16007f1c7cf36cd6520b0e79854e7560116b487a54b369db130a88274534'),
    'house:119:2:41': ('119hres1014', '2026-01-22', 'On Agreeing to the Resolution, as Amended', 'rule', 'partial_rule', None, 'https://www.govinfo.gov/content/pkg/BILLS-119hres1014eh/html/BILLS-119hres1014eh.htm', '2db862cbcd210d8cb4ec8bc016e608b28907dfa0fb0f0ec016c4edf712437e8e'),
    'house:119:2:42': ('119hr7147', '2026-01-22', 'On Passage', 'passage', 'resulting_section_only', None, 'https://www.govinfo.gov/content/pkg/BILLS-119hr7147eh/html/BILLS-119hr7147eh.htm', '280ab3b9440cb746fe2cd41ad965a2299b4cd81fb9f6eff428d37756e8bfcfaa'),
    'house:118:2:514': ('118hr8663', '2024-12-18', 'On Motion to Suspend the Rules and Concur in the Senate Amendments', 'concurrence', 'substitute_and_title', 'operative', 'https://www.govinfo.gov/content/pkg/BILLS-118hr8663eas/html/BILLS-118hr8663eas.htm', '59f4bb2ae7ecbb652a74c7f37e430f907e65562d46d3e22183931b627b92a5d4'),
    'house:119:1:83': ('119hr1048', '2025-03-27', 'On Passage', 'passage', 'result_excerpt', 'result_print', 'https://www.govinfo.gov/content/pkg/BILLS-119hr1048eh/html/BILLS-119hr1048eh.htm', '485c3063a686b177a8b4ab10e011bf7a9200c6324672239502e0ed028c3620aa'),
    'house:119:1:151': ('119hr2483', '2025-06-04', 'On Passage', 'passage', 'result_excerpt', 'result_print', 'https://www.govinfo.gov/content/pkg/BILLS-119hr2483eh/html/BILLS-119hr2483eh.htm', '524e4c6d38f65053bde23e54cca21338e0f5991afcf05d18ebbfd5a2a2a29d1b'),
    'house:119:1:151#floor': ('119hr2483', '2025-06-04', 'On Passage', 'passage', 'floor_excerpt', 'operative', 'https://docs.house.gov/billsthisweek/20250602/RCP_H2483_xml%20(002).pdf', '94a5c5fa0ee551d1039f795b06463d6d9278a05aa66566d0f37d4905a73ed466'),
    'house:119:1:23': ('119s5', '2025-01-22', 'On Passage', 'passage', 'floor_excerpt', 'operative', 'https://www.govinfo.gov/content/pkg/BILLS-119s5es/html/BILLS-119s5es.htm', '8a2e8e8221fcdb493fad38545583f0166b3f68f6254b0c150dd463949de168d8'),
    'house:119:1:23#floor': ('119s5', '2025-01-22', 'On Passage', 'passage', 'floor_excerpt', 'operative', 'https://docs.house.gov/billsthisweek/20250120/s5_es.pdf', '4262dcb68bf2970821f40418344415e168e012b0efb7bcf7341aa744b92c92b5'),
    'house:118:2:220': ('118hr3019', '2024-05-21', 'On Motion to Suspend the Rules and Pass, as Amended', 'passage', 'result_excerpt', 'result_print', 'https://www.govinfo.gov/content/pkg/BILLS-118hr3019eh/html/BILLS-118hr3019eh.htm', '4e4ffa26bb055cf6189bf8e75d8321f6592002224540148fb51ab2c9bbb8c50d'),
}
TYPES={'rule','rule_amendment','recommit','concurrence','passage','amendment_ambiguous',
       'resolution_unverified','other','unknown'}
CONCUR={'On Motion to '+prefix+'Concur in '+ending for prefix in
        ('','Suspend the Rules and ') for ending in
        ('the Senate Amendment','the Senate Amendments','the Senate Amendment with an Amendment',
         'the Senate Amendments with Amendments','Senate Adt to House Adt to Senate Adt')}
PASS={'On Passage','On Passage, as Amended','On Motion to Suspend the Rules and Pass',
      'On Motion to Suspend the Rules and Pass, as Amended'}
COMMON={'route','ref','visible','id'}
AMBIG={'other','unknown','resolution_unverified','amendment_ambiguous'}


def classify(r):
    q=r['question']
    c=CONTROL.get(r['id'])
    bound=c and c[:3]==(r['measure'],r['date'],q)
    if bound:
        return c[3],c[4]
    state='identity_conflict' if c else 'unreviewed'
    if q==gate.QUESTION:
        return 'recommit',state
    if q in PASS and re.fullmatch(r'\d{3}(?:hr|s)\d+',r['measure'] or ''):
        return 'passage',state
    if q in CONCUR:
        return 'concurrence',state
    if q in ('On Agreeing to the Amendment','On Agreeing to the Amendment, as Amended'):
        return 'amendment_ambiguous',state
    if q in ('On Agreeing to the Resolution','On Agreeing to the Resolution, as Amended'):
        return 'resolution_unverified',state
    return ('other' if q else 'unknown'),state


def valid(x):
    return type(x) is str and x!='0'*64 and re.fullmatch('[0-9a-f]{64}',x)


def manifest(blob,pin,reader,ledger,review=False):
    need(valid(reader) and valid(ledger) and sha(blob)==pin,'wrong input pin')
    data=json.loads(blob,object_pairs_hook=no_repeats)
    need(type(data) is dict and set(data)=={'edition','ledger','rows'} and
         data['edition']==reader and data['ledger']==ledger and type(data['rows']) is list,'edition')
    rows={}
    for x in data['rows']:
        fields={'use','kind','measure','receipt'} if review else {'url','excerpt'}
        need(type(x) is dict and set(x)==COMMON|fields and valid(x['visible']) and
             all(type(x[k]) is str and re.fullmatch('[A-Za-z0-9.:_/-]{1,160}',x[k])
                 for k in ('route','ref','id')),'row schema')
        slot=x['route'],x['ref']
        need(slot not in rows,'duplicate slot')
        if review:
            need(valid(x['receipt']) and x['kind'] in TYPES-AMBIG and
                 x['use'] in ('context','decision','passed','operative','result_print') and
                 re.fullmatch(r'\d{3}(?:hr|s|[hs](?:jres|conres|res))\d+',x['measure']),'review')
        else:
            need((x['url'] is None and x['excerpt'] is None) or
                 (type(x['url']) is str and x['url'].startswith('https://') and
                  (x['excerpt'] is None or valid(x['excerpt']))),'access')
        rows[slot]=x
    if review:
        need(len({x['receipt'] for x in rows.values()})==len(rows),'reused decision receipt')
    return rows


def check_reference(r,x,review):
    kind,scope=classify(r)
    url=x['url']
    clerk='https://clerk.house.gov/Votes/'+str(2023+2*(int(r['id'][6:9])-118)
             +int(r['id'].split(':')[2])-1)+r['id'].split(':')[3]
    docs=[CONTROL[key] for key in (r['id'],r['id']+'#floor') if key in CONTROL]
    doc=next((d for d in docs if d[6] and d[6]==url),None)
    risk=kind in ('rule','rule_amendment','recommit','concurrence') or (
        url and url!=clerk and (not doc or doc[5]!='operative'))
    if not review:
        return 'risk_candidate' if url and risk else 'unreviewed'
    if review['use']=='context':
        return 'context_only'
    if scope=='identity_conflict' or not r['date'] or not r['measure']:
        return 'held_identity'
    if kind in AMBIG:
        return 'held_question'
    use=review['use']
    if kind!=review['kind'] or r['measure']!=review['measure']:
        return 'mismatch_action'
    if use=='passed':
        if kind!='passage' or r['outcome'] in ('Failed','Rejected'):
            return 'mismatch_action'
        if r['outcome']!='Passed':
            return 'held_result'
    if not url:
        return 'missing_source'
    if use in ('passed','decision'):
        if url==clerk:
            return 'action_target_only'
        if doc or re.fullmatch(r'https://clerk.house.gov/Votes/\d+',url) or bill_print(url):
            return 'mismatch_action_source'
        return 'held_source'
    if url==clerk:
        return 'mismatch_text_source'
    if doc and doc[5]:
        if use!=doc[5]:
            return 'mismatch_stage'
        if not x['excerpt']:
            return 'target_only'
        return 'excerpt_match' if doc[7]==x['excerpt'] else 'held_excerpt'
    printed=bill_print(url)
    if printed and (printed[0]!=r['measure'] or
                    (use=='operative' and (printed[1]=='enr' or
                     (kind=='passage' and printed[1]=='eh')))):
        return 'mismatch_stage'
    return 'held_instrument'


def bill_print(url):
    m=re.fullmatch(r'https://www.govinfo.gov/content/pkg/BILLS-((\d{3}[a-z]+\d+)([a-z]+))/html/BILLS-\1\.htm(?:#.*)?',url)
    return m.groups()[1:] if m else None


def audit(blob,pin,reader=None,observed=None,op=None,reviewed=None,rp=None):
    gate.census(blob,pin)
    rows={r['id']:r for r in json.loads(blob,object_pairs_hook=no_repeats)}
    classes={k:classify(r) for k,r in sorted(rows.items())}
    out=dict(ledger=pin,types=dict(Counter(x[0] for x in classes.values())),
             actions={k:dict(**rows[k],kind=v[0],scope=v[1]) for k,v in classes.items()},
             observed=None)
    if reader is None:
        need(all(v is None for v in (observed,op,reviewed,rp)),'unbound inputs')
        return out
    obs=manifest(observed,op,reader,pin)
    reviews=manifest(reviewed,rp,reader,pin,True)
    need(reviews.keys()<=obs.keys(),'orphan review')
    results=[]
    for slot,x in sorted(obs.items()):
        v=reviews.get(slot)
        need(v is None or all(v[k]==x[k] for k in COMMON),'unbound review')
        r=rows.get(x['id'])
        state=check_reference(r,x,v) if r else 'held_identity'
        results.append(dict(route=slot[0],ref=slot[1],id=x['id'],state=state))
    out.update(reader=reader,observed=op,reviewed=rp,references=results,
               counts=dict(Counter(a['state'] for a in results)))
    return out


def encoded(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()


class Check(unittest.TestCase):
    def setUp(self):
        # Entire census below is synthetic, with bounded public question controls.
        rows={}
        for y,w,n in zip(range(2023,2027),gate.WIDTH,gate.YEARLY):
            left=n
            for j in range(1,w+1):
                r=gate.metadata(str(y)+str(j),9999,str(y)+'-01-01')
                r['outcome']=None
                c=CONTROL.get(r['id'])
                if c:
                    r.update(measure=c[0],date=c[1],question=c[2],outcome='Passed')
                elif left:
                    left-=1
                else:
                    r['question']=None
                rows[r['id']]=r
        self.rows=rows
        self.blob=encoded(list(rows.values()))
        self.reader=sha(b'synthetic reader')
        self.base=dict(edition=self.reader,ledger=sha(self.blob))
        self.slot=dict(route='fixture/a',ref='source1',visible=sha(b'sample'),id='house:119:1:83')

    def replay(self,obs,reviews):
        a,b=[encoded(dict(self.base,rows=items)) for items in (obs,reviews)]
        return audit(self.blob,sha(self.blob),self.reader,a,sha(a),b,sha(b))

    def test_reader(self):
        obs=dict(self.slot,url='https://www.govinfo.gov/content/pkg/BILLS-119hres242eh/html/BILLS-119hres242eh.htm',excerpt=None)
        v=dict(self.slot,use='passed',kind='passage',measure='119hr1048',receipt=sha(b'synthetic'))
        self.assertEqual(self.replay([obs],[])['counts'],{'risk_candidate':1})
        self.assertEqual(self.replay([obs],[dict(v,use='context')])['counts'],{'context_only':1})
        self.assertEqual(self.replay([obs],[v])['counts'],{'mismatch_action_source':1})
        clerk=dict(obs,url='https://clerk.house.gov/Votes/202583')
        self.assertEqual(self.replay([clerk],[])['counts'],{'unreviewed':1})
        self.assertEqual(self.replay([clerk],[v])['counts'],{'action_target_only':1})
        for bad in [dict(v,visible=sha(b'other')),dict(v,route='peer'),dict(v,id='house:119:1:23')]:
            with self.assertRaises(ValueError):
                self.replay([obs],[bad])
        with self.assertRaises(ValueError):
            self.replay([obs,obs],[])
        with self.assertRaises(ValueError):
            self.replay([dict(obs,owner='x')],[])
        self.base['edition']=sha(b'wrong')
        with self.assertRaises(ValueError):
            self.replay([obs],[v])

    def test_conservatism(self):
        report=audit(self.blob,sha(self.blob))
        self.assertIsNone(report['observed'])
        self.assertEqual(sum(report['types'].values()),1949)
        self.assertEqual(report['types']['recommit'],144)
        self.assertEqual(report['types']['rule_amendment'],2)
        r=self.rows['house:119:1:188']
        self.assertEqual(classify(dict(r,date='2025-07-03')),('amendment_ambiguous','identity_conflict'))
        self.assertEqual(classify(dict(r,id='house:119:1:333'))[0],'amendment_ambiguous')
        self.assertEqual(classify(dict(r,id='house:119:1:333',question='On Agreeing to the Resolution'))[0],
                         'resolution_unverified')
        for k in ('house:119:1:189','house:119:1:190','house:118:2:514'):
            r=self.rows[k]
            self.assertEqual(check_reference(r,dict(url=None),dict(kind='passage',measure=r['measure'],
                             use='passed')),'mismatch_action')
            self.assertEqual(report['actions'][k]['outcome'],r['outcome'])
        with self.assertRaises(ValueError):
            audit(self.blob,sha(b'wrong'))

    def test_instruments(self):
        for k in ['house:119:1:23','house:118:2:514','house:119:1:151#floor']:
            c=CONTROL[k]
            r=self.rows[k.split('#')[0]]
            review=dict(kind=c[3],measure=c[0],use='operative')
            obs=dict(url=c[6],excerpt=c[7])
            self.assertEqual(check_reference(r,obs,review),'excerpt_match')
            self.assertEqual(check_reference(r,dict(obs,excerpt=None),review),'target_only')
            self.assertEqual(check_reference(r,dict(obs,excerpt=sha(b'wrong')),review),'held_excerpt')
        c=CONTROL['house:119:1:23']
        self.assertEqual(check_reference(self.rows['house:119:1:23'],
            dict(url=c[6].replace('s5es','s5enr'),excerpt=None),
            dict(kind='passage',measure='119s5',use='operative')),'mismatch_stage')

    def test_archived_controls(self):
        # Checkout-only verification. CLI requires no reader or imported archive.
        import test_rule_overlay as rules
        import test_four_area_query as q
        for k,e in rules.archive().items():
            if k in CONTROL:
                c=CONTROL[k]
                self.assertEqual((e['measure'],e['date'],e['scope'],e.get('floor',e.get('text')),
                                  e.get('text_sha256')),(c[0],c[1],c[4],c[6],c[7]))
        for area,k in [('Health','house:119:1:151'),('Education','house:119:1:83'),
                       ('Immigration','house:119:1:23'),('Justice','house:118:2:220')]:
            event=q.screen(area,'Evidence',k)
            docs=[q.screen(area,'Evidence',k,s) for s in event['open'][:-1]]
            for slot in (k,k+'#floor'):
                if slot in CONTROL:
                    c=CONTROL[slot]
                    self.assertEqual(c[:3],(event['parent'],event['date'],
                                     event['question'].removeprefix('Vote Question: ')))
                    self.assertIn(c[6:],[(d['original_link_only'],d['excerpt_sha256']) for d in docs])


if __name__=='__main__':
    args=sys.argv[1:]
    need(len(args) in (2,7),'expected ledger pin/path and optional reader pin plus two pin/path pairs')
    extras=[]
    if len(args)==7:
        extras=[args[2],Path(args[4]).read_bytes(),args[3],Path(args[6]).read_bytes(),args[5]]
    print(json.dumps(audit(Path(args[1]).read_bytes(),args[0],*extras),sort_keys=True))
