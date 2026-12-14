"""Offline, mark-free admission overlay. Run from checkpoints/area-audit.
python -B test_amendment_join.py                 # seven real controls only
python -B test_amendment_join.py --routes        # archive stress test only
python -B test_amendment_join.py SHA256 neutral.json
Pin raw UTF-8 bytes independently. Supply the existing stripped 1949 array
or the externally frozen exact 634-row classifier projection (same fields:
id, measure, date, question, outcome; null for unknown except id/question).
Example: {"id":"house:118:1:341","measure":"118hr3935","date":"2023-07-19",
"question":"On Agreeing to the Amendment","outcome":"Agreed to"}.
For a subset the external custodian must attest membership, not just size.
No input text, names, marks, links or caller-supplied evidence overrides.
Index hints only route work. A matched print receipt may lack local text.
Do not reconstruct a print from an offer hash. Reopen only authorized separate
excerpts before upgrading a receipt to locally replayed text.
"""
import base64
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
import unittest
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PINS = {
    'test_six_offers.py':'71a33e3de99b7da9aabf2d5daf89fa602225fc35af6df0f9823619f2f7b65cc9',
    'test_question_admission.py':'3729fed9043f7c9289bc1368a34244bbca6ea4b41de1e7fee77c1ad7a8616173',
    'test_recommit_gate.py':'9760e3d375177fa1f91c7d8b3c8d951535c539863fb0c63cc4fe47031d0cac2b',
}

def pin(data):
    return sha256(data).hexdigest()

for filename, expected in PINS.items():
    if pin((HERE/filename).read_bytes()) != expected:
        raise ValueError('wrong control edition')
import test_six_offers as six
from test_question_admission import classify, gate, need

# Freeze six + independent FAA control. Print identity includes report, part,
# article number and parent, never floor order. Null hash = prior comparison
# attestation only, not a new comparison of independently retained print bytes.
PRINT = {
    '2023219':('118hr3091','118-59 B2','a87341ab2b35df914d7dcc0a6cb2a11d6e2c11c09d711d7c5a6e9bd24d264d9d'),
    '2023341':('118hr3935','118-147 A10','f690f6084db5a5a6c1bcbdb644b2e60f5edcc735d7186af95ab205b59469a240'),
    '202424':('118hr5585','118-362 A1',None),
    '2023688':('118hr5283','118-280 A2',None),
}
SECONDARY = {'2023688':'118-280 C12'}
OUTCOMES = {'agreed to':'agreed to','passed':'agreed to','agreed':'agreed to',
            'rejected':'rejected','failed':'rejected','not agreed to':'rejected'}

def archive():
    c, routes = six.sources()  # checks both archive digests
    cases = six.admit(c,routes)
    raw = base64.b64decode((HERE.parent/'bootstrap/amendment-index-public.zip.base64').read_bytes())
    need(pin(raw)=='cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e','index')
    with ZipFile(io.BytesIO(raw)) as z:
        index = defaultdict(list)
        for r in json.loads(z.read('official_routes.json')):
            index[r['roll']].append(r)
    raw = (HERE.parent/'printed/proof.json').read_bytes()
    need(pin(raw)=='88cd6a5dd854c6f87dc24b78d069d440284314cbbcfc244be612e294d5c72fc0','print')
    proofs = json.loads(raw)
    for k in ('2023219','2023341'):
        p = proofs[k]
        parent, label, fingerprint = PRINT[k]
        report, article = label.split()
        part, n = article[0], article[1:]
        phrase = f"printed in part {part} of House Report {report.replace('-', '–')}"
        need(p['part'].startswith(f'PART {part}—TEXT OF AMENDMENTS TO H.R. {parent[5:]} ')
             and p['heading'].startswith(n+'. ')
             and all(phrase in p[s] and f'AMENDMENT NO. {n} OFFERED' in p[s]
                     for s in ('designation','question'))
             and p['offer']==p['printed'] and pin(p['printed'].encode())==fingerprint
             and p['clerk']==c[k]['page'] and p['tally'].endswith(f'[Roll No. {k[4:]}]')
             and p['result']=='So the amendment was agreed to.', 'wrong print or question')
        if k=='2023341':
            need('ayes 243, noes 191,' in p['tally'] and 'were postponed' in p['question']
                 and c[k]['amendment_author'].endswith('Part A Amendment No. 10'),'FAA')
            day='2023-07-19'
            cases[k]=dict(parent=parent,designation=label,date=day,order=5,
                indexedAmendment='118hamdt264',printMatched=True,print=p['printSource'],
                offer=dict(date=day,page='H3814',source=p['offerSource'],spanSHA256=fingerprint),
                recorded=dict(source=p['resultSource'],page='H3841',roll=341,
                              result='agreed to',ayes=243,noes=191))
    return c,index,cases

def key(r):
    _,con,session,roll=r['id'].split(':')
    return str(2023+2*(int(con)-118)+int(session)-1)+roll

def external(blob,expected):
    need(pin(blob)==expected,'untrusted ledger')
    rows=json.loads(blob.decode(),object_pairs_hook=gate.no_repeats)
    need(type(rows) is list,'array required')
    if len(rows)==1949:
        gate.census(blob,expected)
        rows=[r for r in rows if classify(r)[0]=='amendment_ambiguous']
    need(len(rows)==634,'wrong projection')
    seen=set()
    for r in rows:
        need(type(r) is dict and set(r)=={'id','measure','question','date','outcome'}
             and all(v is None or type(v) is str for v in r.values())
             and re.fullmatch(r'house:11[89]:[12]:[1-9]\d{0,2}',r['id'] or '')
             and classify(r)[0]=='amendment_ambiguous','schema or class')
        k=key(r)
        need(k not in seen and int(k[4:])<=gate.WIDTH[int(k[:4])-2023],'identity')
        seen.add(k)
        if r['date'] is not None:
            need(date.fromisoformat(r['date']).isoformat()==r['date'] and r['date'][:4]==k[:4],'day')
        if r['measure'] is not None:
            need(re.fullmatch(r['id'].split(':')[1]+r'(?:hr|s|[hs](?:jres|conres|res))[1-9]\d*',r['measure']),'measure')
    return rows

def baseline():
    return [dict(gate.metadata(k,b,six.INDEX[k][-1] if k in six.INDEX else '2023-07-19'),
                 question=six.QUESTION,outcome=None)
            for k,b in {**six.CASES,'2023341':3935}.items()]

def designation(r):
    if not all(r.get(x) for x in ('report','part','printed')):
        return None
    return f"{r['report']} {r['part']}{r['printed']}"

def assess(r,c,idx,p):
    k=key(r)
    a=dict(id=r['id'],state='unknown',clerk=None,decision=None,offer=None,
           printReceipt=None,episode=None,flags=[],needs=[])
    flags=a['flags']
    needs=a['needs']
    if not c or len(idx)!=1:
        needs.append('resolve_multiple_routes' if len(idx)>1 else 'obtain_exact_header_and_route')
        return a
    x=idx[0]
    if (not r['measure'] or not r['date'] or r['measure']!=x['measure']
        or x['recorded']!=r['date'] or x['question']!=r['question']
        or c['official_question']!=r['question'] or c['xml_sha256']!=x['xml_sha']
        or c['page']!='https://clerk.house.gov/Votes/'+k
        or c['roll_key']!='-'.join(r['id'].split(':')[1:3])+':'+k[4:]
        or re.sub('[^a-z0-9]','',c['official_xml_measure'].lower())!=r['measure'][3:]):
        needs.append('verify_header_parent_day_and_edition')
        return a
    a['clerk']=c['page']
    # Discovery pointers cannot satisfy a decision or a print dependency.
    a['indexHint']=dict(parent=x['measure'],offerDay=x['offered'],recordDay=x['recorded'],
                        order=x['clerk_order'],printed=designation(x),offerPage=x.get('page'))
    label=designation(x)
    if x['offered']!=x['recorded']:
        flags.append('cross_day')
    effective=label or (p and p['designation'])
    if effective and str(x['clerk_order'])!=re.search(r'[0-9]+$',effective)[0]:
        flags.append('order_is_not_print_number')
    if not p:
        if x.get('flags'):
            needs.append('resolve_index_flags')
        if not label:
            needs.append('locate_report_part_article')
        needs.extend(['verify_floor_designation_and_dated_offer','compare_committed_print','verify_recorded_question_and_result'])
        return a
    if (p['parent']!=x['measure'] or p['date']!=x['recorded'] or p['indexedAmendment']!=x['amendment']
        or p['order']!=int(c['amendment_num_raw']) or p['order']!=int(x['clerk_order'])):
        needs.append('resolve_action_identity')
        return a
    d=p['recorded']
    if not d:
        needs.extend(['verify_floor_designation_and_dated_offer','verify_recorded_question_and_result','compare_committed_print'])
        return a
    if (d['roll']!=int(k[4:]) or p['date'] not in d['source'] or d['ayes']==d['noes']
        or ('agreed to' if d['ayes']>d['noes'] else 'rejected')!=d['result']
        or (r['outcome'] is not None and OUTCOMES.get(r['outcome'].strip().lower())!=d['result'])):
        needs.append('reconcile_recorded_outcome')
        return a
    a.update(state='decision_only',decision=d)
    if SECONDARY.get(k,p['designation'])!=p['designation']:
        flags.append('discard_digest_'+SECONDARY[k])
    if p.get('citationConflict'):
        flags.append(p['citationConflict'])
    o=p['offer']
    span=six.OFFERS.get(k,PRINT.get(k,(None,None,None))[2])
    if (not o or o['date']!=x['offered'] or o['date']>p['date'] or o['date'] not in o['source']
        or o['page']!=x['page'] or (label and label!=p['designation'])
        or not span or o['spanSHA256']!=span):
        needs.append('check_activated_version_and_redesignation')
        return a
    a.update(state='offer_and_decision',offer={f:o[f] for f in ('source','page','date','spanSHA256')})
    proof=PRINT.get(k)
    if (not proof or not p.get('print') or not p['printMatched']
        or ('CRPT-118hrpt'+proof[1].split()[0].split('-')[1]+'/') not in p['print'] or proof[:2]!=(p['parent'],p['designation'])
        or (proof[2] and proof[2]!=o['spanSHA256'])):
        needs.append('independent_print_and_offer_comparison')
        return a
    a.update(state='text_replayed' if proof[2] else 'prior_comparison',
             episode=[p['parent'],p['indexedAmendment'],o['date'],p['designation']],
             printReceipt=dict(source=p['print'],designation=p['designation'],spanSHA256=proof[2]))
    if not proof[2]:
        needs.append('retain_independent_print_and_offer_spans')
    return a

def report(rows,data):
    c,index,cases=data
    out={}
    groups=defaultdict(list)
    for r in sorted(rows,key=key):
        k=key(r)
        need(k not in out,'duplicate roll')
        idx=index.get(k,[])
        a=out[k]=assess(r,c.get(k),idx,cases.get(k))
        if a['clerk']:
            x=idx[0]
            groups['amendment',x['amendment']].append(k)
            label=designation(x) or cases.get(k,{}).get('designation')
            if label:
                groups['article',label].append(k)
    for (kind,_),keys in groups.items():
        if len(keys)<2:
            continue
        contexts={(index[k][0]['measure'],index[k][0]['offered'],index[k][0]['amendment'])
                  for k in keys}
        for k in keys:
            a=out[k]
            if len(contexts)>1:
                a['flags'].append(kind+'_key_reused_across_contexts')
                a['needs'].append('resolve_meeting_parent_and_designation')
                a.update(state='decision_only' if a['decision'] else 'unknown',
                         episode=None,printReceipt=None,offer=None)
            else:
                a['flags'].append(kind+'_same_episode_distinct_questions')
    return dict(scope=len(out),states=dict(Counter(v['state'] for v in out.values())),
                verifiedDecisions=sum(bool(v['decision']) for v in out.values()),
                matchedEpisodes=len({tuple(v['episode']) for v in out.values() if v['episode']}),
                review=[k for k,v in out.items() if v['needs']],rows=out)

def archived(data):
    # Derived from the index itself, no claim of independent census coverage.
    rows=[dict(gate.metadata(k,None,r['recorded']),measure=r['measure'],
               question=r['question'],outcome=None)
          for k,rs in data[1].items() for r in rs if r['question']==six.QUESTION]
    need(len(rows)==621,'wrong archive projection')
    return rows

class Join(unittest.TestCase):
    def test_index_stress(self):
        a=report(archived(self.data),self.data)
        self.assertEqual((a['scope'],a['states']['unknown'],a['verifiedDecisions']),(621,616,5))
        self.assertEqual(a['matchedEpisodes'],4)

    def setUp(self):
        self.data=archive()
        self.rows=baseline()

    def test_seven(self):
        a=report(self.rows,self.data)
        self.assertEqual(a,report(self.rows[::-1],self.data))
        self.assertEqual(a['states'],dict(unknown=2,text_replayed=2,prior_comparison=2,offer_and_decision=1))
        self.assertEqual((a['verifiedDecisions'],a['matchedEpisodes']),(5,4))
        b=a['rows']['2023688']
        self.assertIn('cross_day',b['flags'])
        self.assertIn('discard_digest_118-280 C12',b['flags'])
        self.assertEqual(b['printReceipt']['designation'],'118-280 A2')
        self.assertIn('order_is_not_print_number',a['rows']['2023341']['flags'])

    def test_collision(self):
        c,index,cases=self.data
        k='2023688'
        for change in (dict(part='C',printed='12'),dict(printed='3'),dict(offered='2023-11-30')):
            bad=dict(index,**{k:[dict(index[k][0],**change)]})
            row=report(self.rows,(c,bad,cases))['rows'][k]
            self.assertEqual(row['state'],'decision_only')
            self.assertEqual(row['decision']['result'],'rejected')
        for change in (dict(amendment=index[k][0]['amendment']),dict(report='118-280',part='A',printed='2')):
            bad=dict(index,**{'202424':[dict(index['202424'][0],**change)]})
            self.assertIsNone(report(self.rows,(c,bad,cases))['rows'][k]['episode'])
        with self.assertRaises(ValueError):
            report(self.rows+self.rows[:1],self.data)

    def test_independent_holds(self):
        r=next(x for x in self.rows if key(x)=='2023341')
        for change in (dict(outcome='Failed'),dict(date='2023-07-20'),dict(measure='119hr3935')):
            self.assertFalse(report([dict(r,**change)],self.data)['verifiedDecisions'])
        self.data[2]['2023341']['offer']['spanSHA256']='a'*64
        self.assertIsNone(report([r],self.data)['rows']['2023341']['printReceipt'])

    def test_reused_questions(self):
        c,index,_=self.data
        keys=['2023311','2023312']
        rows=[dict(gate.metadata(k,1,index[k][0]['recorded']),measure=index[k][0]['measure'],
                   question=index[k][0]['question'],outcome=None) for k in keys]
        a=report(rows,self.data)
        self.assertEqual((a['scope'],a['matchedEpisodes']),(2,0))
        for k in keys:
            self.assertIn('amendment_same_episode_distinct_questions',a['rows'][k]['flags'])

    def test_contract_synthetic_only(self):
        rows=[dict(gate.metadata('2023'+str(i),None,None),question=six.QUESTION,outcome=None)
              for i in range(1,635)]
        blob=json.dumps(rows).encode()
        self.assertEqual(report(external(blob,pin(blob)),self.data)['states'],{'unknown':634})
        with self.assertRaises(ValueError):
            external(blob,'0'*64)
        for bad in (rows[:-1],rows[:-1]+rows[:1],rows[:-1]+[dict(rows[-1],extra='x')]):
            blob=json.dumps(bad).encode()
            with self.assertRaises(ValueError):
                external(blob,pin(blob))

if __name__=='__main__':
    data=archive()
    if sys.argv[1:]==['--routes']:
        rows,source=archived(data),'indexed-routes-only'
    elif len(sys.argv)==1:
        rows,source=baseline(),'seven-controls-only'
    else:
        need(len(sys.argv)==3,'supply digest and stripped ledger together')
        rows,source=external(Path(sys.argv[2]).read_bytes(),sys.argv[1]),sys.argv[1]
    print(json.dumps(dict(inputPin=source,dependencies=PINS,**report(rows,data)),sort_keys=True))
