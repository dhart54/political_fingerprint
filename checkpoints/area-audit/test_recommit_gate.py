"""Private, local, read-only. Python 3.11+, alongside the three files in PINS.
python -B test_recommit_gate.py TRUSTED_LEDGER_SHA256 stripped.json
python -B -m unittest test_recommit_gate
Use the independently archived digest, never a digest minted by the observer.
UTF-8 array of 1,949 exact test_procedure_gap.ledger rows. Null means unavailable.
Output is a keyed overlay for the 144 motions only. Keep all original rows.
No outcome here authorizes an underlying policy, implementation or owner claim.
"""
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

HERE=Path(__file__).resolve().parent
PINS={
    # Roll 348, the sole recommittal among the eleven procedure-gap controls.
    'hr6703.json':'75ce5b7da599fba947abdd5c2612eed7cc570fbc4f593aea4ed57490fccbd8e3',
    'test_four_motions.py':'98f7038b0e61e1a7d167cbf0ad33dfcf12269972f69e576a4ea5208233febb14',
    'test_prospective.py':'e06fe62efae71594dad0b06123313c3e214cf39344e37f15b2310419bdbb860a'}
QUESTION='On Motion to Recommit'
WIDTH=(724,517,362,346)
YEARLY=(30,48,29,37)


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return sha256(data).hexdigest()


def checked(name):
    data=(HERE/name).read_bytes()
    need(sha(data)==PINS[name],'fixture version conflict')
    return data


def metadata(k,bill,day):
    year=int(k[:4])
    congress=118+(year-2023)//2
    return dict(id=f'house:{congress}:{1+(year-2023)%2}:{k[4:]}',
                measure=f'{congress}hr{bill}' if bill else None,date=day,question=QUESTION)


def controls():
    for name in PINS:
        checked(name)
    import test_four_motions as four
    import test_prospective as sample
    for m in (four,sample):
        need(Path(m.__file__).resolve().parent==HERE,'foreign module')
    p=json.loads(checked('hr6703.json'))
    a=p['recommit']
    text=p['ordered']['text'].split('The Clerk read as follows: ')[1]
    need(a['clerk']['url'].endswith('/2025348') and a['question']['text'].endswith('[Roll No. 348]')
         and a['result']['text']=='So the motion to recommit was rejected.'
         and 'with instructions' not in text and 'with instructions' in p['material']['text'],'348')
    def span(x):
        return (x['url'],sha(x['text'].encode()))
    proofs={'2025348':dict(meta=metadata('2025348',6703,'2025-12-17'),
             read=(p['ordered']['url'],text),outside=span(p['material']),
             decision=span(a['result']))}
    for n,(_,day,bill,roll) in enumerate(four.FROZEN):
        r=four.row(n)
        four.admission(r)
        k=day[:4]+str(roll)
        def pair(field,value):
            return r[field]['url'],r[field][value]
        proofs[k]=dict(meta=metadata(k,bill,day),read=pair('as_read','text'),
                       outside=pair('outside','sha256'),
                       decision=pair('decision','sha256') if r['decision']['explicit'] else None)
    for row in sample.audit(sample.EVIDENCE)['queue']:
        k=row['key']
        e=row['evidence']
        # Only the disposition issue independently dates the recorded question.
        # Never substitute a reading date or infer roll date from the bill.
        day=e['outcome'][0].split('CREC-')[1][:10] if 'outcome' in e else None
        outside=e.get('other')
        if 'adjacent' in e:
            outside=(e['read'][0],e['adjacent'])
        proofs[k]=dict(meta=metadata(k,dict(sample.SAMPLE)[k],day),
                       read=e.get('read'),outside=outside,decision=e.get('outcome'),
                       superseded=e.get('superseded'),interval=e.get('boundary'),
                       conflict=k=='2026270')
    need(len(proofs)==17,'control collision')
    return proofs


def no_repeats(items):
    out={}
    for k,v in items:
        need(k not in out,'duplicate field')
        out[k]=v
    return out


def census(blob,pin):
    need(sha(blob)==pin,'wrong ledger edition')
    rows=json.loads(blob.decode('utf8'),object_pairs_hook=no_repeats)
    need(type(rows) is list and len(rows)==sum(WIDTH),'wrong denominator')
    keys={metadata(str(y)+str(i),None,None)['id']:str(y)+str(i)
          for y,w in enumerate(WIDTH,2023) for i in range(1,w+1)}
    motions={}
    for r in rows:
        need(type(r) is dict and set(r)=={'id','measure','date','question','outcome'}
             and all(v is None or type(v) is str and v.strip() for v in r.values()),'schema')
        key=keys.pop(r['id'],None)
        need(key is not None,'duplicate or invalid identity')
        if r['date']:
            d=date.fromisoformat(r['date'])
            need(str(d.year)==key[:4] and d.isoformat()==r['date'],'date')
        if r['measure']:
            need(re.fullmatch(r['id'].split(':')[1]+r'(?:hr|s|[hs](?:jres|conres|res))[1-9][0-9]*',
                              r['measure']),'measure')
        if r['question']==QUESTION:
            motions[key]=r
    need(not keys and tuple(sum(k.startswith(str(y)) for k in motions)
                            for y in range(2023,2027))==YEARLY,'motion denominator')
    return motions


def project(k,r,p):
    issues=[]
    out=dict(chamber=r,reference_key=k if p else None,clerk='https://clerk.house.gov/Votes/'+k,
             record_outcome=None,wording='unknown',correction=None,
             separate='unknown',interval='unknown',substantive_eligible=False,
             copy=dict(procedure=None,result=None,context=None),review=issues)
    copy=out['copy']
    if not p:
        issues.append('no_control')
    if not r['date'] or not r['measure']:
        issues.append('missing_identity')
    if p:
        if any(v and r[f]!=v for f,v in p['meta'].items()):
            issues.append('identity_conflict')
        if p.get('superseded'):
            out['correction']=dict(status='official_correction_reference_only',
                locator='H94 column 2, correction note',url=p['read'][0],
                prior_sha256=p['superseded'])
        if p.get('conflict'):
            issues.append('committee_conflict')
    if any(x!='no_control' for x in issues):
        return out
    if p and p['decision']:
        out['record_outcome']=dict(status='rejected',receipt=p['decision'])
        if r['outcome'] not in (None,'Failed','Rejected'):
            issues.append('disposition_conflict')
            return out
        copy['result']='The House rejected the motion to recommit.'
    elif r['outcome'] in ('Failed','Rejected'):
        copy['result']='The Clerk records the motion to recommit as failed.'
    elif r['outcome'] in ('Passed','Agreed to'):
        copy['result']='The Clerk records the motion to recommit as agreed to.'
    else:
        issues.append('check_outcome')
    if not p:
        return out
    if not p['meta']['date']:
        # Available spans stay in the independent reference register.
        if not p['read']:
            issues.append('obtain_reading')
        issues.append('confirm_record_date_and_roll')
        return out
    if not p['read']:
        issues.append('obtain_reading')
        return out
    src,text=p['read']
    need('moves to recommit the bill H.R. '+r['measure'].split('hr')[1]+' to the Committee on ' in text
         and 'with instructions' not in text,'nonoperative text')
    out['wording']='as_read'
    out['reading']=dict(url=src,text=text,sha256=sha(text.encode()))
    if p.get('superseded'):
        out['wording']='corrected_reading'
        out['correction']['status']='official_correction_bound'
    committee=text.split(' to the Committee on ')[1]
    copy['procedure']='The motion proposed sending the bill back to the Committee on '+committee
    if p.get('interval'):
        out['interval']='no_intervening_text_before_previous_question'
    if p['outside']:
        out['separate']='confirmed_outside'
        copy['context']='A proposal was supplied separately from the motion as read.'
    else:
        issues.append('check_other_printed_material')
    if not p['decision']:
        issues.append('check_record_disposition')
    return out


REGISTRY='9e6209994ae5dd70cbc569be3e46a79e7ee4f2c024892b39b6ce5501b899c989'


def validate_registry(registry):
    need(sha(json.dumps(registry,sort_keys=True).encode())==REGISTRY,'altered evidence')


def report(blob,pin):
    motions=census(blob,pin)
    registry=controls()
    validate_registry(registry)
    import test_prospective as sample
    # Verify selection against keys independently of measure disagreements.
    chosen=sorted(set(motions)-sample.EXCLUDED,key=sample.order)
    need(all(k in motions for k in registry) and
         [k for y in range(2023,2027) for k in [x for x in chosen if x.startswith(str(y))][:3]]
         ==[k for k,_ in sample.SAMPLE],'different discovery roster')
    rows={}
    queue=defaultdict(list)
    for key,r in sorted(motions.items()):
        row=project(key,r,registry.get(key))
        rows[r['id']]=row
        for issue in row['review']:
            queue[issue].append(r['id'])
    return dict(ledger_sha256=pin,fixtures=PINS,scope=len(rows),
                statuses=dict(Counter(r['wording'] for r in rows.values())),
                queue=queue,overlay=rows,reference_only=registry)


class Gate(unittest.TestCase):
    @staticmethod
    def synthetic():
        """Shape and order stress test only. No input or totals for real owners."""
        import test_prospective as sample
        known=controls()
        keys=set(known)
        rows={}
        for y,w,count in zip(range(2023,2027),WIDTH,YEARLY):
            year=[str(y)+str(i) for i in range(1,w+1)]
            remaining=count-len(keys.intersection(year))
            # Synthetic fillers must leave the frozen 12 selected.
            keys.update(sorted(set(year)-keys,key=sample.order,reverse=True)[:remaining])
            for k in year:
                r=metadata(k,99999,str(y)+'-01-01')
                if k in known:
                    r.update(known[k]['meta'])
                    r['date']=r['date'] or str(y)+'-01-01'
                r['outcome']=None
                if k not in keys:
                    r['question']='On Passage'
                rows[k]=r
        return rows

    def run_rows(self,rows):
        blob=json.dumps(list(rows.values())).encode()
        return report(blob,sha(blob))

    def test_overlay(self):
        rows=self.synthetic()
        known=set(controls())
        unmatched=[k for k,r in rows.items() if k not in known and r['question']==QUESTION][:2]
        for k in unmatched:
            rows[k]['outcome']='Passed'
        rows['2025349'].update(measure='119hr6703',date='2025-12-17',outcome='Passed')
        a=self.run_rows(rows)
        self.assertEqual(a['scope'],144)
        self.assertEqual(len(a['queue']['no_control']),127)
        self.assertEqual(a['statuses'],{'as_read':11,'unknown':133})
        self.assertNotIn(rows['2025349']['id'],a['overlay'])
        self.assertFalse(any(x['substantive_eligible'] for x in a['overlay'].values()))
        def get(k):
            return a['overlay'][rows[k]['id']]
        for k in unmatched:
            self.assertIsNone(get(k)['copy']['procedure'])
            self.assertIsNone(get(k)['copy']['context'])
            self.assertIn('Clerk',get(k)['copy']['result'])
            self.assertEqual(get(k)['separate'],'unknown')
        self.assertEqual(get('202324')['correction']['status'],'official_correction_reference_only')
        self.assertIsNone(get('202324')['copy']['procedure'])
        self.assertIn('committee_conflict',get('2026270')['review'])
        self.assertEqual(get('2023499')['separate'],'confirmed_outside')
        self.assertEqual(get('2024216')['separate'],'unknown')
        self.assertEqual(get('2025152')['record_outcome']['status'],'rejected')
        self.assertIsNone(get('2025152')['copy']['procedure'])
        self.assertIsNone(get('202397')['copy']['result'])
        self.assertIn('separately',get('2025348')['copy']['context'])
        self.assertNotIn('sent back',get('2025348')['copy']['procedure'])
        reverse=self.run_rows(dict(reversed(list(rows.items()))))
        self.assertNotEqual(a.pop('ledger_sha256'),reverse.pop('ledger_sha256'))
        self.assertEqual(a,reverse)

    def test_missing_conflict_and_duplicate(self):
        rows=self.synthetic()
        rows['2025170']['date']='2025-06-11'
        rows['202439']['outcome']='Passed'
        rows['2025348']['measure']='119hr1834'
        rows['202397']['outcome']='Failed'
        a=self.run_rows(rows)
        for k in ('2025170','202439','2025348'):
            x=a['overlay'][rows[k]['id']]
            self.assertEqual(x['wording'],'unknown')
            self.assertTrue(all(v is None for v in x['copy'].values()))
        self.assertIn('Clerk',a['overlay'][rows['202397']['id']]['copy']['result'])
        rows['2025349']=rows['2025348']
        with self.assertRaises(ValueError):
            self.run_rows(rows)

    def test_provenance(self):
        for field,value in [('read',controls()['202439']['read']),
                            ('outside',None),('interval','absence'),('decision',None),
                            ('read',('later','Committee on the Judiciary.'))]:
            c=controls()
            c['2025348'][field]=value
            with self.assertRaises(ValueError):
                validate_registry(c)
        with self.assertRaises(ValueError):
            census(b'[]','0'*64)
        with self.assertRaises(ValueError):
            census(b'[]',sha(b'[]'))


if __name__=='__main__':
    need(len(sys.argv)==3,'expected independent ledger digest and path')
    print(json.dumps(report(Path(sys.argv[2]).read_bytes(),sys.argv[1]),sort_keys=True,indent=2))
