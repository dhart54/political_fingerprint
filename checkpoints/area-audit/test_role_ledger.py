"""Offline extension to test_role_draw.py in area-audit. Private output only.
python -B test_role_ledger.py plan pages.json
python -B test_role_ledger.py audit pages.json sample.json census.json extra.json EXTRA_SHA
python -B -m unittest test_role_ledger test_role_draw test_catalog_union test_introduction_union

Keep original ten-page manifest (status=[]), original draw status manifest
and neutral five-field census byte-for-byte. Plan lists unique required
GovInfo BILLSTATUS keys. extra.json is {"index_manifest":"<PAGES>",
"draw_sha256":"<DRAW>","status":[{"key":"119hr...","file":"path.xml",
"sha256":"..."}]}. Authenticate each source, package key and manifest SHA
from independent retained capture records. Relative paths under its own
manifest directory, plain XML only. Omit unavailable files, no live lookup.
No extra entry required for a locked source. One edition per key. A shared
document can support two events only by separately matching the two IDs.
The earlier sample output digest is provenance, not a new serialization pin.
"""
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
import unittest
from xml.etree import ElementTree as ET

import test_role_draw as draw
from test_catalog_union import F,M,S,C,END,need,replay

PAGES='e39a2e51885924b48d5dbeaeefc9090037e6df10a236ea3cc44cf545643f1208'
DRAW='50e985763559a9b92600acdf0895d7fb28a0d7e25436ab05bc0b226193ed2ac0'
SAMPLE='66443cdf9dcb5bfc516ccf694e79c0a1b0aad3eb71289cd313bbfb5cdef999e1'
PRIOR='8eead53a21e5732c8752ffa5fb4c99a27437b71bd4c88f24b0bb039974dc3f1c'
FIELDS=('owner','lane','key','index_date','page_sha','row')
FACT=('role','state','event','introduction','withdrawal','withdrawal_state','status_sha256')


def identity(r):
    return '|'.join(r[k] for k in FIELDS[:3])


def plan(path):
    frozen=draw.freeze(path,PAGES)
    need(frozen['draw_sha256']==DRAW,'sample changed')
    sample={identity(r):r for r in frozen['rows']}
    need(len(sample)==24,'sample size')
    rows=[]
    required=defaultdict(list)
    excluded={}
    for o,report in replay(path,PAGES).items():
        excluded[o]=report['excluded']
        for x in report['review']:
            if not x['index_rows']:continue
            (lane,d,h,i),=x['index_rows']
            k=x['measure']
            r=dict(owner=o,lane=lane,key=k,index_date=d,page_sha=h,row=i)
            uid=identity(r)
            if uid in sample:
                need(all(sample[uid][f]==r[f] for f in FIELDS),'sample locator')
            rows.append(dict(r,id=uid,sample=uid in sample))
            required[k].append(uid)
    rows.sort(key=lambda r:r['id'])
    need(len({r['id'] for r in rows})==len(rows)==1168 and
         sum(r['sample'] for r in rows)==24,'role denominator')
    return dict(index_manifest=PAGES,draw_sha256=DRAW,through=END,rows=rows,
                excluded_index_rows=excluded,distinct_measures=len(required),
                packages={'BILLSTATUS-'+k:v for k,v in sorted(required.items())})


def sources(sample,extra,pin,keys):
    first=draw.read(sample,SAMPLE)
    more=draw.read(extra,pin)
    need(set(first)=={'draw_sha256','status'} and first['draw_sha256']==DRAW
         and set(more)=={'index_manifest','draw_sha256','status'}
         and more['draw_sha256']==DRAW and more['index_manifest']==PAGES,'wrong frame')
    seen={}
    records={}
    for manifest,path in ((first,sample),(more,extra)):
        batch=set()
        for p in manifest['status']:
            k,h=p['key'],p['sha256']
            need(set(p)=={'file','key','sha256'} and k in keys and k not in batch
                 and re.fullmatch('[a-f0-9]{64}',h) and isinstance(p['file'],str)
                 and not Path(p['file']).is_absolute(),'source descriptor')
            need(seen.setdefault(h,k)==k,'one digest used for different measures')
            batch.add(k)
            if k in records:
                need(records[k][1]['sha256']==h,'attempted sample revision')
                continue
            records[k]=(path.parent,p)
    return records


def classify(r,source,questions):
    k=r['key']
    refs=questions.get(k,[])
    out=dict(r,direct_questions=refs,status_sha256=None,required='BILLSTATUS-'+k)
    if source is None:
        return dict(out,state='unknown',need='missing pinned BILLSTATUS')
    parent,p=source
    need(p['key']==k,'source key')
    out['status_sha256']=p['sha256']
    try:
        raw=draw.local(parent,p)
        detail=draw.event(r,raw)
    except FileNotFoundError:
        return dict(out,state='unknown',need='manifest file missing')
    except (ValueError,ET.ParseError,OSError,LookupError) as e:
        allowed={'digest','outside manifest','different measure','role conflict','unexplained index date',
                 'noncanonical ID','original flag','join before introduction','original date discrepancy',
                 'withdrawal predates join','competing withdrawal fields','ambiguous containers',
                 'missing or conflicting owner ID','introduction outside scope'}
        return dict(out,state='held',need=str(e) if str(e) in allowed else 'verify XML fields and dates')
    # Previously authenticated controls are checks only, never fallback data.
    old=draw.cat.KNOWN[r['owner']].get(k)
    if old and old!=(detail['role'],detail['event']):
        return dict(out,state='held',need='conflicts with introduced source')
    return dict(out,**detail,locator='bill/'+('sponsors' if r['lane']==S else 'cosponsors')+
                '/item[bioguideId="'+r['owner']+'"]')


def summarize(rows):
    valid=[r for r in rows if r['state']=='verified']
    return dict(indexed=len(rows),states=dict(Counter(r['state'] for r in rows)),
                verified_roles=dict(Counter(r['role'] for r in valid)),
                verified_no_direct_reference=sum(not r['direct_questions'] for r in valid),
                verified_with_direct_reference=sum(bool(r['direct_questions']) for r in valid),
                verified_beyond_sample=sum(not r['sample'] for r in valid),
                cosponsor_history=dict(Counter(r['withdrawal_state'] for r in valid if r['lane']==C)),
                blockers=dict(Counter(r['need'] for r in rows if 'need' in r)))


def validate_sample(prior):
    need(len(prior)==24 and all(r['state']=='verified' for r in prior.values())
         and Counter(r['role'] for r in prior.values())=={'primary':12,'original':7,'later':5}
         and {r['key'] for r in prior.values() if r['direct_question_matches']}=={'119hres1655','119hres719'}
         and all(r['withdrawal'] is None for r in prior.values()),'sample verification')


def audit(pages,sample,ledger,extra,pin):
    frame=plan(pages)
    original=draw.check(draw.freeze(pages,PAGES),DRAW,sample,SAMPLE,ledger)
    prior={identity(r):r for r in original['rows']}
    need(all(r["state"]=="verified" for r in prior.values()),"missing frozen receipt")
    validate_sample(prior)
    questions=defaultdict(list)
    for q in draw.read(ledger,draw.CENSUS):
        if q['measure']:questions[q['measure']].append(q['id'])
    docs=sources(sample,extra,pin,{r['key'] for r in frame['rows']})
    rows=[]
    for r in frame['rows']:
        row=classify(r,docs.get(r['key']),questions)
        if r['sample']:
            ref=prior[r['id']]
            need(all(row.get(k)==ref[k] for k in FACT+FIELDS) and
                 len(row['direct_questions'])==ref['direct_question_matches'],'sample conflict')
        rows.append(row)
    lanes=[]
    for owner in (F,M):
        for lane in (S,C):
            group=[r for r in rows if r['owner']==owner and r['lane']==lane]
            need(len(group)==draw.TOTAL[owner][lane],'lane drift')
            lanes.append(dict(owner=owner,lane=lane,**summarize(group),
                congress={c:summarize([r for r in group if r['key'].startswith(c)]) for c in ('118','119')}))
    return dict(index_manifest=PAGES,draw_sha256=DRAW,locked_manifest=SAMPLE,prior_output=PRIOR,
        extra_manifest=pin,census=draw.CENSUS,through=END,distinct_measures=frame['distinct_measures'],
        status_keys_supplied=len(docs),summary=summarize(rows),lanes=lanes,rows=rows,
        excluded_index_rows=frame['excluded_index_rows'],
        limits='Role events on an index-date screen. A direct question key supplies context only. '
               'Calendar, voice, amendment actions, individual votes, continuing status and enactment are outside this join.')


class Ledger(unittest.TestCase):
    def test_controls(self):
        self.assertEqual(len(draw.controls()['introduction_controls_only']),3)

    def test_full_synthetic(self):
        # No actual owner roster here. Use a deliberately tiny context stub.
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        with TemporaryDirectory() as directory:
            root=Path(directory)
            def save(name,obj):
                raw=obj if isinstance(obj,bytes) else json.dumps(obj).encode()
                file=root/name
                file.write_bytes(raw)
                return file,draw.sha(raw)
            desc=[]
            for j,(o,l) in enumerate(((F,S),(F,C),(M,S),(M,C))):
                # One key is shared across a primary and cosponsorship.
                items=[dict(congress=118+i%2,type='HR',number=90000+2000*j+i,
                        introducedDate='2025-02-01' if i%2 else '2023-02-01')
                       for i in range(draw.TOTAL[o][l])]
                if j==3:items[0]['number']=90000
                if j==2:
                    items.extend(dict(congress=119 if i<13 else 117,type=None,
                        submittedDate='2025-01-09',amendmentNumber=str(i+1),
                        url=f'https://api.congress.gov/v3/amendment/{119 if i<13 else 117}/hamdt/{i+1}')
                        for i in range(28))
                count=2 if j<2 else 3
                for i in range(count):
                    start=i*len(items)//count
                    batch=items[start:(i+1)*len(items)//count]
                    path,h=save(str(len(desc)),{l:batch,'pagination':dict(count=len(items)),
                        'request':dict(bioguideId=o.lower(),offset=start)})
                    desc.append(dict(owner=o,lane=l,offset=start,rows=len(batch),
                                     file=path.name,sha256=h))
            pages,pagepin=save('pages',dict(pages=desc,status=[]))
            frozen=draw.freeze(pages,pagepin)
            lock=frozen['draw_sha256']
            with patch.dict(globals(),PAGES=pagepin,DRAW=lock):
                frame=plan(pages)
                self.assertEqual(len(frame['rows']),1168)
                self.assertEqual(frame['distinct_measures'],1167)
                self.assertEqual(len(frame['excluded_index_rows'][M]),28)
                def make(k,ids):
                    year='2023' if k.startswith('118') else '2025'
                    d=year+'-02-01'
                    lead=F if F+'|'+S+'|'+k in ids or M+'|'+C+'|'+k in ids else M
                    co=M if lead==F else F
                    xml=f"""<billStatus><bill><congress>{k[:3]}</congress><type>HR</type>
                    <number>{k[5:]}</number><introducedDate>{d}</introducedDate>
                    <sponsors><item><bioguideId>{lead}</bioguideId></item></sponsors>
                    <cosponsors><item><bioguideId>{co}</bioguideId><sponsorshipDate>{d}</sponsorshipDate>
                    <isOriginalCosponsor>true</isOriginalCosponsor></item></cosponsors></bill></billStatus>"""
                    f,h=save(k+'.xml',xml.encode())
                    return dict(file=f.name,sha256=h,key=k)
                docs={k:make(k,ids) for package,ids in frame['packages'].items()
                      for k in [package.split('-')[1]]}
                samplekeys={r['key'] for r in frozen['rows']}
                sample,sp=save('sample',dict(draw_sha256=lock,status=[docs[k] for k in sorted(samplekeys)]))
                def extras(items):
                    return save('extra',dict(draw_sha256=lock,index_manifest=pagepin,status=items))
                with patch.dict(globals(),SAMPLE=sp):
                    records=sources(sample,*extras(list(docs.values())),set(docs))
                    refs={'118hr90000':['synthetic-question']}
                    classified=[classify(r,records[r['key']],refs) for r in frame['rows']]
                    self.assertEqual(summarize(classified)['states'],{'verified':1168})
                    self.assertEqual(summarize(classified)['verified_beyond_sample'],1144)
                    shared=[r for r in classified if r['key']=='118hr90000']
                    self.assertEqual({r['role'] for r in shared},{'primary','original'})
                    self.assertEqual(summarize(classified)['verified_with_direct_reference'],2)
                    self.assertEqual(summarize(classified)['cosponsor_history'],{'unknown':1062})
                    sample_only=sources(sample,*extras([]),set(docs))
                    self.assertEqual(set(sample_only),samplekeys)
                    x=docs[next(iter(sorted(samplekeys)))]
                    for invalid in ([dict(x,sha256='a'*64)],[x,x],[dict(x,key='118hr999999')]):
                        self.assertRaises(ValueError,sources,sample,*extras(invalid),set(docs))
                    v=shared[0]
                    self.assertEqual(classify(v,None,refs)['state'],'unknown')
                    self.assertEqual(classify(v,(root,dict(docs[v['key']],file='missing')),refs)['state'],'unknown')
                    self.assertEqual(classify(v,(root,dict(docs[v['key']],sha256='a'*64)),refs)['state'],'held')
                    self.assertEqual(classify(dict(v,lane=C),records[v['key']],refs)['state'],'held')
                    self.assertRaises(ValueError,plan,sample)
                    ledger,cp=save('stub',[dict(measure='118hr90000',id='synthetic-question')])
                    # Replace only production sample expectations and census validation.
                    # Both independent file hashes and the frozen draw still bind.
                    self.assertRaises(ValueError,validate_sample,{})
                    def synthetic_prior(prior):
                        self.assertEqual(len(prior),24)
                        self.assertEqual(Counter(r['role'] for r in prior.values()),
                                         {'primary':12,'original':12})
                    with patch.dict(globals(),validate_sample=synthetic_prior), \
                         patch.object(draw,'CENSUS',cp),patch.object(draw,'census',return_value={}):
                        result=audit(pages,sample,ledger,*extras(list(docs.values())))
                        self.assertEqual(result['summary'],summarize(classified))
                        self.assertEqual([l['indexed'] for l in result['lanes']],[49,882,57,180])
                        self.assertEqual(result,audit(pages,sample,ledger,*extras(list(docs.values()))))
                        pending=audit(pages,sample,ledger,*extras([]))
                        self.assertEqual(pending['summary']['states']['unknown'],
                             sum(r['key'] not in samplekeys for r in frame['rows']))
                        self.assertRaises(ValueError,audit,pages,sample,ledger,*extras([dict(x,sha256='b'*64)]))
                        (root/x['file']).write_bytes(b'changed')
                        self.assertRaises(ValueError,audit,pages,sample,ledger,*extras([]))


if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='plan' and len(args)==1:
        result=plan(Path(args[0]))
    elif cmd=='audit' and len(args)==5:
        result=audit(*(Path(a) for a in args[:4]),args[4])
    else:raise SystemExit(__doc__)
    print(json.dumps(result,sort_keys=True,indent=2))
