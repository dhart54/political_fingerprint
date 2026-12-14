"""Private replay in area-audit. No network, roster or generated claims shipped.
python -B test_role_draw.py controls
python -B test_role_draw.py freeze pages.json PAGE_SHA
python -B test_role_draw.py check pages.json PAGE_SHA DRAW_SHA status.json STATUS_SHA [census.json]
python -B -m unittest test_role_draw test_catalog_union test_introduction_union

Use the exact ten page descriptors from test_catalog_union, status=[].
Seal returned draw_sha256 externally BEFORE selecting status files. Second
manifest: {"draw_sha256":"...", "status":[{"key":"119hr...", "sha256":"...",
"file":"...xml"}, ...]} relative to its own directory. Omit unavailable files.
Authenticate page provenance and official GovInfo BILLSTATUS package/edition
and hashes independently. A digest alone does not establish authenticity.
The optional census is the retained five-field 1949-question neutral projection.
Only direct measure keys are tested. No title, parent or personal-roll joins.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest
import xml.etree.ElementTree as ET

import test_catalog_union as cat
from test_catalog_union import F,M,S,C,END,need
from test_recommit_gate import no_repeats,census

CENSUS='d13e811c14c76c8091b3d9a2d87c2cb05910f541b4a44739a17c66b2d62a5ea7'
SEED='role-index-v1-20261209'
CONTROLS={'119hr7733','119hconres38','119hconres68'}
TOTAL={F:{S:49,C:882},M:{S:57,C:180}}


def sha(raw):
    return sha256(raw).hexdigest()


def read(path,pin):
    return json.loads(cat.load(path,pin),object_pairs_hook=no_repeats)


def local(parent,p):
    path=(parent/p['file']).resolve()
    need(path.is_relative_to(parent.resolve()),'outside manifest')
    return cat.load(path,p['sha256'])


def controls():
    import test_introduction_union as old
    rows=[(o,r['key'],r['state'],r['day'],r['pin']) for o in (F,M)
          for r in old.sources(o) if r['state'] in ('primary','original_cosponsor')]
    need({(o,k,r,d) for o,k,r,d,_ in rows}==
         {(F,'119hr7733','primary','2026-02-26'),(M,'119hconres38','primary','2025-06-17'),
          (M,'119hconres68','original_cosponsor','2026-01-07')} and len(rows)==3,'controls')
    return dict(introduction_controls_only=rows,drawn=None,withdrawal_history=None)


def freeze(path,pin):
    spec=read(path,pin)
    need(spec['status']==[],'freeze before status')
    for p in spec['pages']:
        json.loads(local(path.parent,p),object_pairs_hook=no_repeats)
    reports=cat.replay(path,pin)
    rows=[]
    strata=[]
    excluded={}
    for owner,r in reports.items():
        need(r['reference_counts_match'] and not r['intersection'] and not r['within_lane_extra_rows']
             and (owner!=M or r['amendment_reference_match']),'index drift or collision')
        excluded[owner]=dict(Counter(x[3] for x in r['excluded']))
        for lane,n in TOTAL[owner].items():
            candidates={x['measure']:x['index_rows'][0] for x in r['review']
                        if x['index_rows'] and x['index_rows'][0][0]==lane}
            need(len(candidates)==n,'lane')
            for congress in ('118','119'):
                group={k for k in candidates if k.startswith(congress)}
                eligible=group-CONTROLS
                def token(k):
                    return sha('|'.join((SEED,owner,lane,k)).encode())
                chosen=sorted(eligible,key=lambda k:(token(k),k))[:3]
                strata.append(dict(owner=owner,lane=lane,congress=congress,indexed=len(group),
                    controls=sorted(group&CONTROLS),eligible=len(eligible),selected=len(chosen),
                    unsampled=len(eligible)-len(chosen),shortfall=3-len(chosen)))
                for k in chosen:
                    _,d,h,i=candidates[k]
                    rows.append(dict(owner=owner,lane=lane,key=k,index_date=d,page_sha=h,
                                     row=i,token=token(k),required='BILLSTATUS-'+k))
    data=dict(seed=SEED,index_manifest=pin,through=END,excluded=excluded,strata=strata,rows=rows)
    return dict(data,draw_sha256=sha(json.dumps(data,sort_keys=True,separators=(',',':')).encode()))


def one(node,tag,optional=False):
    els=node.findall(tag)
    if not els and optional:return None
    need(len(els)==1 and not len(els[0]) and els[0].text,'missing or ambiguous '+tag)
    return els[0].text


def event(r,raw):
    # Project only role fields. Preserve an authenticated dated join when
    # the original flag is absent, but do not decide originality from date.
    need(b'<!DOCTYPE' not in raw and b'\x00' not in raw,'XML encoding')
    xml=ET.fromstring(raw)
    for n in xml.iter():n.tag=n.tag.split('}')[-1]
    need(xml.tag=='billStatus' and len(xml.findall('bill'))==1,'BILLSTATUS edition')
    b=xml.find('bill')
    key=cat.ident(*(one(b,t) for t in ('congress','type','number')))
    need(key==r['key'] and 'amdt' not in key,'different measure')
    intro=cat.day(one(b,'introducedDate'))
    need(cat.window(key,intro),'introduction outside scope')
    need(len(b.findall('sponsors'))==1 and len(b.findall('sponsors/item'))==1
         and len(b.findall('cosponsors'))<=1,'ambiguous containers')
    owner=r['owner']
    need(owner in (F,M) and r['lane'] in (S,C),'scope')
    def actor(n):
        who=one(n,'bioguideId')
        need(re.fullmatch('[A-Z][0-9]{6}',who),'noncanonical ID')
        return who
    sponsor=actor(b.find('sponsors/item'))
    matches=[n for n in b.findall('cosponsors/item') if actor(n)==owner]
    need(len(matches)+int(sponsor==owner)==1,'missing or conflicting owner ID')
    need((sponsor==owner)==(r['lane']==S),'role conflict')
    date=intro
    kind='primary'
    stop=None
    if matches:
        n=matches[0]
        date=cat.day(one(n,'sponsorshipDate'))
        need(date>=intro,'join before introduction')
        flag=one(n,'isOriginalCosponsor',True)
        need(flag in (None,'True','False','true','false'),'original flag')
        kind={None:'cosponsor-originality-unknown','true':'original','false':'later'}[
            flag.lower() if flag else None]
        need(kind!='original' or date==intro,'original date discrepancy')
        changes=[one(n,t) for t in ('sponsorshipWithdrawnDate','withdrawalDate') if n.find(t) is not None]
        need(len(changes)<=1,'competing withdrawal fields')
        if changes:
            stop=cat.day(changes[0])
            need(stop>=date,'withdrawal predates join')
    need(r['index_date'] in (intro,date),'unexplained index date')
    return dict(state='verified' if date<=END else 'after cutoff',introduction=intro,
                event=date,role=kind,withdrawal=stop,withdrawal_state='not applicable' if not matches
                else 'unknown' if not stop else 'observed by cutoff' if stop<=END else 'observed later')


def check(draw,pin,path,status_pin,ledger=None):
    need(draw['draw_sha256']==pin,'wrong frozen selection')
    spec=read(path,status_pin)
    need(set(spec)=={'status','draw_sha256'} and spec['draw_sha256']==pin,'status scope')
    sources={}
    seen=set()
    keys={r['key'] for r in draw['rows']}
    for p in spec['status']:
        k=p['key']
        need(set(p)=={'file','key','sha256'} and k in keys and k not in sources
             and p['sha256'] not in seen,'duplicate, reused or unselected status')
        seen.add(p['sha256'])
        sources[k]=p
    direct=None
    if ledger:
        blob=ledger.read_bytes()
        census(blob,CENSUS)
        direct=Counter(r['measure'] for r in json.loads(blob))
    rows=[]
    for r in draw['rows']:
        key=r['key']
        p=sources.get(key)
        if p is None:
            fact=dict(state='unknown',need='dated owner BILLSTATUS')
        else:
            try:
                fact=event(r,local(path.parent,p))
            except (ValueError,ET.ParseError,OSError) as e:
                fact=dict(state='held',need=str(e) if type(e)==ValueError else 'readable pinned XML')
        rows.append(dict(r,**fact,status_sha256=p['sha256'] if p else None,
                         direct_question_matches=direct[key] if direct is not None else None))
    return dict(draw_sha256=pin,status_manifest=status_pin,through=END,
        census=CENSUS if ledger else None,distinct_measures=len(keys),rows=rows,
        lanes=[dict(owner=o,lane=l,states=dict(Counter(r['state'] for r in rows
               if r['owner']==o and r['lane']==l))) for o in (F,M) for l in (S,C)],
        limits='Index dates only screen candidates. Missing withdrawals and continued status unknown. Direct question matches exclude indirect coverage and imply no participation.')


class Test(unittest.TestCase):
    def test_receipt(self):
        r=dict(owner=F,lane=C,key='119hr99999',index_date='2025-01-08')
        raw=f"""<billStatus><bill><congress>119</congress><type>HR</type><number>99999</number>
        <introducedDate>2025-01-08</introducedDate><sponsors><item><bioguideId>{M}</bioguideId>
        </item></sponsors><cosponsors><item><bioguideId>{F}</bioguideId>
        <sponsorshipDate>2025-01-08</sponsorshipDate></item></cosponsors></bill></billStatus>""".encode()
        def add(s):
            return raw.replace(b'</sponsorshipDate>',b'</sponsorshipDate>'+s.encode())
        self.assertEqual(event(r,raw)['role'],'cosponsor-originality-unknown')
        for flag,kind in [('true','original'),('false','later')]:
            x=add(f'<isOriginalCosponsor>{flag}</isOriginalCosponsor>')
            self.assertEqual(event(r,x)['role'],kind)
            self.assertEqual(event(r,x)['withdrawal_state'],'unknown')
        for d,state in [('2026-12-09','observed by cutoff'),('2026-12-10','observed later')]:
            self.assertEqual(event(r,add(f'<withdrawalDate>{d}</withdrawalDate>'))['withdrawal_state'],state)
        self.assertEqual(event(r,raw.replace(b'Date>2025-01-08</sponsorship',b'Date>2026-12-10</sponsorship'))['state'],'after cutoff')
        self.assertEqual(event(dict(r,owner=M,lane=S),raw)['role'],'primary')
        for v in [dict(r,key='118hr99999'),dict(r,owner=M),dict(r,lane=S),dict(r,index_date='2025-02-01')]:
            self.assertRaises(ValueError,event,v,raw)
        for x in (raw.replace(F.encode(),F.lower().encode()),raw.replace(b'bioguideId',b'party'),
                  add('<bioguideId>F000477</bioguideId>'),raw.replace(b'cosponsors>',b'missing>'),
                  add('<withdrawalDate>2025-01-07</withdrawalDate>')):
            self.assertRaises(ValueError,event,r,x)

    def test_full_shape_synthetic(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as folder:
            def write(name,data):
                f=Path(folder)/name
                f.write_bytes(json.dumps(data).encode())
                return f,sha(f.read_bytes())
            pages=[]
            for j,(o,l) in enumerate(((F,S),(F,C),(M,S),(M,C))):
                rows=[dict(congress=118+i%2,type='HR',number=90000+2000*j+i,
                      introducedDate='2025-02-01' if i%2 else '2023-02-01') for i in range(TOTAL[o][l])]
                if o==M and l==S:
                    rows.extend(dict(congress=119 if i<13 else 117,type=None,amendmentNumber=str(i+1),
                        submittedDate='2025-02-01',url=f'https://api.congress.gov/v3/amendment/{119 if i<13 else 117}/hamdt/{i+1}')
                        for i in range(28))
                size=(len(rows)+(1 if j<2 else 2))//(2 if j<2 else 3)
                for start in range(0,len(rows),size):
                    batch=rows[start:start+size]
                    f,h=write(str(len(pages)),{'request':dict(bioguideId=o.lower(),offset=start),
                                      'pagination':dict(count=len(rows)),l:batch})
                    pages.append(dict(owner=o,lane=l,offset=start,rows=len(batch),file=f.name,sha256=h))
            path,pin=write('index',dict(pages=pages,status=[]))
            draw=freeze(path,pin)
            self.assertEqual(draw,freeze(path,pin))
            self.assertEqual([s['selected'] for s in draw['strata']],[3]*8)
            self.assertEqual(len({r['key'] for r in draw['rows']}),24)
            d=draw['draw_sha256']
            status,h=write('receipts',dict(draw_sha256=d,status=[]))
            result=check(draw,d,status,h)
            self.assertEqual([l['states'] for l in result['lanes']],[{'unknown':6}]*4)
            self.assertTrue(all(r['direct_question_matches'] is None for r in result['rows']))
            self.assertRaises(ValueError,check,draw,pin,status,h)
            self.assertRaises(ValueError,check,draw,d,status,h,path)
            self.assertRaises(ValueError,freeze,*write('short',dict(pages=pages[:-1],status=[])))
            r=draw['rows'][0]
            file=Path(folder)/'status.xml'
            file.write_bytes(f"""<billStatus><bill><congress>118</congress><type>HR</type>
            <number>{r['key'][5:]}</number><introducedDate>2023-02-01</introducedDate>
            <sponsors><item><bioguideId>{F}</bioguideId></item></sponsors></bill></billStatus>""".encode())
            p=dict(key=r['key'],file=file.name,sha256=sha(file.read_bytes()))
            def attempt(items):
                return check(draw,d,*write('batch',dict(draw_sha256=d,status=items)))
            self.assertEqual(attempt([p])['lanes'][0]['states'],{'verified':1,'unknown':5})
            self.assertEqual(attempt([dict(p,sha256='0'*64)])['rows'][0]['state'],'held')
            self.assertRaises(ValueError,attempt,[p,p])
            self.assertRaises(ValueError,attempt,[dict(p,key='119hr7733')])


if __name__=='__main__':
    cmd,*args=sys.argv[1:]
    if cmd=='controls' and not args:
        out=controls()
    elif cmd in ('freeze','check'):
        draw=freeze(Path(args[0]),args[1])
        if cmd=='check' and len(args) in (5,6):
            out=check(draw,args[2],Path(args[3]),args[4],Path(args[5]) if len(args)==6 else None)
        elif cmd=='freeze' and len(args)==2:out=draw
        else:raise SystemExit(__doc__)
    else:raise SystemExit(__doc__)
    print(json.dumps(out,indent=2))
