"""Private offline replay, stdlib only. python -B test_catalog_union.py manifest.json SHA256
Pin manifest bytes independently, with owner, role and offset from acquisition
records, never from a title. Paths relative to the private manifest directory.
{"pages":[{"file":"p.json","sha256":"...","owner":"F000477",
 "lane":"sponsoredLegislation","offset":0,"rows":123}, ...],
 "status":[{"file":"s.xml","sha256":"...","key":"119hconres38"}, ...]}
Other lane cosponsoredLegislation. status accepts authenticated GovInfo
BILLSTATUS only. Omit unavailable status files (use []). Raw member API JSON
and plain XML, no ZIP, no network. Source rows are 1-based within each SHA.
Require request Bioguide and pagination.count (or independently pinned page
total in manifest field total). Preserve raw bytes. Scope is a literal index-date screen, not historical membership or current status.
index_rows entries are [lane, literal index date, page SHA, 1-based position].
Date alignment describes equality only. No general field semantics inferred.
"""
import json, re, sys, unittest
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from pathlib import Path
from xml.etree import ElementTree as ET

F,M='F000477','M001184'
S,C='sponsoredLegislation','cosponsoredLegislation'
END='2026-12-09'
# Exact fixed baseline af4b2a2. No negative membership carried forward.
BASE={'119hconres'+str(i) for i in (38,40,61,64,68,75,84,108)}|{'119hr7733'}
KNOWN={F:{'119hr7733':('primary','2026-02-26')},
       M:{'119hconres38':('primary','2025-06-17'),'119hconres68':('original','2026-01-07')}}
PRIORITY={'119hr7733','119hconres38','119hconres68','119hr569','119hr1061'}


def need(ok,msg):
    if not ok: raise ValueError(msg)


def ident(congress,kind,num):
    key=str(congress)+str(kind).lower().replace('.','')+str(num)
    need(re.fullmatch(r'(118|119)(hr|s|[hs](?:conres|jres|res|amdt))[1-9][0-9]*',key),'measure')
    need(str(congress) in ('118','119') and re.fullmatch('[1-9][0-9]*',str(num)),'parts')
    return key


def day(s):
    need(isinstance(s,str) and date.fromisoformat(s).isoformat()==s,'date')
    return s


def window(k,d):
    return k[:3] in ('118','119') and d is not None and (('2023-01-03'<=d<'2025-01-03') if k[:3]=='118'
                              else ('2025-01-03'<=d<=END))


def member(value):
    for owner in (F,M):
        if value in (owner,owner.lower()): return owner
    raise ValueError('unrecognized owner')


def natural(n):
    need(re.fullmatch(r'0|[1-9][0-9]*',str(n)), 'noncanonical integer')
    return int(n)


def item(r):
    # Do not use the amendment's parent bill or a title to repair a missing ID.
    path=None
    if 'url' in r:
        path=re.fullmatch(r'https://api\.congress\.gov/v3/(bill|amendment)/([1-9][0-9]{0,2})/([a-z]+)/([1-9][0-9]*)(?:\?format=json)?',r['url'])
        need(path,'official item URL')
    congress=str(r.get('congress',''))
    need(re.fullmatch('[1-9][0-9]{0,2}',congress),'Congress required')
    kinds={str(r[f]).lower().replace('.','') for f in ('type','amendmentType','billType') if r.get(f) is not None}
    numbers={str(r[f]) for f in ('number','amendmentNumber','billNumber') if r.get(f) is not None}
    if path and path[1]=='amendment' and path[3]=='hamdt':
        kinds.add(path[3])
        numbers.add(path[4])
    need(len(kinds)==len(numbers)==1,'missing or conflicting item fields')
    kind,num=kinds.pop(),numbers.pop()
    need(re.fullmatch('hr|s|[hs](?:conres|jres|res|amdt)',kind) and
         re.fullmatch('[1-9][0-9]*',num),'item parts')
    am=kind.endswith('amdt')
    if am: need(path,'amendment URL required')
    if path:
        need(path.groups()==('amendment' if am else 'bill',congress,kind,num),'index URL conflict')
    k=congress+kind+num
    if congress in ('118','119'):
        need(ident(congress,kind,num)==k,'target identity')
    d=r.get('submittedDate') if am else r.get('introducedDate')
    if am and not d: d=r.get('introducedDate')
    return k,day(d) if d else None,am


def page_meta(doc,p,o,l):
    ids=[]
    for meta in (doc,doc.get('request',{})):
        ids.extend(member(v) for f,v in meta.items() if f.lower() in ('bioguideid','memberid'))
        if 'offset' in meta: need(natural(meta['offset'])==p['offset'],'offset')
    need(ids and set(ids)=={o},'wrong or missing page owner')
    totals={natural(d[k]) for d,k in ((doc.get('pagination',{}),'count'),(p,'total')) if k in d}
    need(len(totals)==1,'missing or conflicting lane total')
    total=totals.pop()
    need(natural(p['offset'])+natural(p['rows'])<=total and len(doc[l])==p['rows'],'page range')
    return total


def evidence(raw,key):
    need(b'<!DOCTYPE' not in raw,'plain GovInfo XML only')
    root=ET.fromstring(raw)
    for node in root.iter(): node.tag=node.tag.split('}')[-1]
    need(root.tag=='billStatus','status edition')
    bill,=root.findall('bill')
    need(ident(*(bill.findtext(t) for t in ('congress','type','number')))==key and 'amdt' not in key,'status identity')
    intro=day(bill.findtext('introducedDate'))
    need(window(key,intro),'outside scope')
    sponsor,=bill.findall('sponsors/item')
    lead=sponsor.findtext('bioguideId')
    need(re.fullmatch('[A-Z][0-9]{6}',lead or ''),'sponsor ID')
    facts={lead:('primary',intro,None)} if lead in (F,M) else {}
    for row in bill.findall('cosponsors/item'):
        who=row.findtext('bioguideId')
        if who not in (F,M):
            need(not who or who.strip().upper() not in (F,M),'noncanonical status ID')
            continue
        original=(row.findtext('isOriginalCosponsor') or '').lower()
        when=row.findtext('sponsorshipDate')
        stop=row.findtext('sponsorshipWithdrawnDate') or row.findtext('withdrawalDate')
        valid=(original in ('true','false') and when and day(when)>=intro and
               (original!='true' or when==intro) and (not stop or day(stop)>=when))
        facts[who]=( ('original' if original=='true' else 'later'),when,stop or None
                    ) if valid and who not in facts else ('held',None,None)
    return intro,facts


def load(path,pin):
    raw=path.read_bytes()
    need(sha256(raw).hexdigest()==pin,'digest')
    return raw


def replay(path,pin):
    spec=json.loads(load(path,pin))
    need(set(spec)=={'pages','status'} and len(spec['pages'])==10,'ten pages')
    seen=set()
    def read(p):
        f=(path.parent/p['file']).resolve()
        need(f.is_relative_to(path.parent.resolve()) and p['sha256'] not in seen,'path or reused capture')
        seen.add(p['sha256'])
        return load(f,p['sha256'])
    pages=defaultdict(list)
    for p in spec['pages']:
        o,l=member(p['owner']),p['lane']
        need(o in (F,M) and l in (S,C),'lane')
        doc=json.loads(read(p))
        rows=doc[l]
        need(isinstance(rows,list) and len(rows)==p['rows'] and not ({S,C}-{l}) & doc.keys(),'page shape')
        total=page_meta(doc,p,o,l)
        pages[o,l].append((p['offset'],p['sha256'],rows,total))
    status={}
    for p in spec['status']:
        k=p['key']
        need(k not in status,'competing status editions')
        status[k]=(*evidence(read(p),k),p['sha256'])
    result={}
    for owner in (F,M):
        rows=[]
        for lane in (S,C):
            offset=0
            need(pages[owner,lane],'missing lane')
            totals={v[3] for v in pages[owner,lane]}
            need(len(totals)==1,'inconsistent lane counts')
            for start,sha,batch,total in sorted(pages[owner,lane]):
                need(start==offset and batch,'page gap/overlap')
                rows.extend((lane,*item(r),sha,i) for i,r in enumerate(batch,1))
                offset+=len(batch)
            need(offset==total,'missing trailing page')
        result[owner]=audit(owner,rows,status)
        result[owner]['page_inventory']=[
            dict(lane=l,offset=start,sha256=sha,rows=len(batch),raw_total=total)
            for l in (S,C) for start,sha,batch,total in sorted(pages[owner,l])]
    return result


def audit(owner,rows,status):
    need(owner in (F,M),'owner')
    lanes={S:set(),C:set()}
    groups=defaultdict(list)
    counts=Counter()
    excluded=[]
    for lane,k,d,am,sha,i in rows:
        need(lane in lanes,'role')
        counts[lane]+=1
        if k[:3] not in ('118','119'):
            counts[lane+('_other_amendment' if am else '_other_bill')]+=1
        if am or not window(k,d):
            reason=('amendment_' if am else '')+('outside_congress' if k[:3] not in ('118','119') else 'unknown_date' if not d else
                    'in_window' if window(k,d) else 'outside_window')
            counts[reason]+=1
            excluded.append([k,lane,d,reason,sha,i])
            continue
        lanes[lane].add(k)
        groups[k].append((lane,d,sha,i))
    both=lanes[S]&lanes[C]
    union=lanes[S]|lanes[C]
    events=dict(KNOWN[owner])
    facts={k:(v[0],v[1],None) for k,v in events.items()}
    for k,(_,actors,_) in status.items():
        if owner not in actors: continue
        ev=actors[owner]
        facts[k]=('held',None,None) if k in events and events[k]!=ev[:2] else ev
    queue=[]
    for k in sorted(union|BASE|set(facts),key=lambda x:(x not in PRIORITY,x)):
        links=groups[k]
        dates={x[1] for x in links}
        role,when,withdrawn=facts.get(k,('unknown',None,None))
        # The member endpoint label introducedDate alone cannot establish
        # either date. Only an exact independent event can explain a match.
        intro=status[k][0] if k in status else None
        indexed=next(iter(dates)) if len(dates)==1 else None
        matches_intro=bool(intro and indexed==intro)
        matches_join=bool(k in lanes[C] and role in ('original','later')
                          and k in status and status[k][1].get(owner)==(role,when,withdrawn)
                          and indexed==when)
        alignment='uninterpreted' if links else 'unobserved'
        issue=[]
        if not links: issue.append('index unobserved: check original owner pages')
        if k in both or len(dates)>1 or role=='held' or (links and (
           (role=='primary' and k in lanes[C]) or (role in ('original','later') and k in lanes[S]) or
           (role in ('primary','original') and when not in dates) or
           (intro and not (matches_intro or matches_join)))):
            issue.append('hold conflict: reconcile exact print, owner ID and dated status')
            role,when,withdrawn='held',None,None
            alignment='held'
        elif matches_intro and matches_join:
            alignment='matches_both'
        elif matches_join:
            alignment='matches_owner_cosponsorship'
        elif matches_intro:
            alignment='matches_measure_introduction'
        if role=='unknown' and links:
            issue.append('need BILLSTATUS owner ID and sponsorship date/original flag' if k in lanes[C]
                         else 'need introduced print with sponsor ID or BILLSTATUS sponsor')
        if role in ('original','later') and not withdrawn:
            issue.append('withdrawal unknown: need dated change history')
        if when and when>END: issue.append('event after cutoff')
        queue.append(dict(measure=k,baseline=k in BASE,index_rows=links,
            index_date=indexed,index_alignment=alignment,status_introduction=intro,
            role=role,event=when,withdrawal=withdrawn,within_cutoff=when<=END if when else None,
            withdrawn_by_cutoff=withdrawn<=END if withdrawn else None,
            status_sha256=status[k][2] if k in status else None,needs=issue))
    expected=(49,882) if owner==F else (57,180)
    observed=(len(lanes[S]),len(lanes[C]))
    return dict(role_states_in_index=dict(Counter(x['role'] for x in queue if x['index_rows'])),
                scope='118/119 index date screen through '+END+'; role history incomplete',raw_rows=len(rows),counts=dict(counts),
                distinct_sponsored=observed[0],distinct_cosponsored=observed[1],
                within_lane_extra_rows=sum(map(len,groups.values()))-sum(observed),
                distinct_union=len(union),intersection=sorted(both),baseline_matched=sorted(BASE&union),
                outside_baseline=len(union-BASE),reference_counts_match=observed==expected,
                amendment_reference_match=(sum(1 for x in excluded if 'amdt' in x[0])==28 and
                    counts['amendment_in_window']==13) if owner==M else None,
                excluded=excluded,review=queue)


class Replay(unittest.TestCase):
    def test_union(self):
        k='119hconres38'
        xml=b'<billStatus><bill><congress>119</congress><type>HCONRES</type><number>38</number><introducedDate>2025-06-17</introducedDate><sponsors><item><bioguideId>M001184</bioguideId></item></sponsors><cosponsors><item><bioguideId>F000477</bioguideId><sponsorshipDate>2025-06-24</sponsorshipDate><isOriginalCosponsor>false</isOriginalCosponsor></item></cosponsors></bill></billStatus>'
        status={k:(*evidence(xml,k),'synthetic')}
        def row(o,lane):
            return next(r for r in audit(o,[(lane,k,'2025-06-17',False,'sample',1)],status)['review'] if r['measure']==k)
        self.assertEqual(row(F,C)['role'],'later')
        self.assertIsNone(row(F,C)['withdrawn_by_cutoff'])
        self.assertEqual(row(M,S)['role'],'primary')
        self.assertEqual(row(M,C)['role'],'held')
        self.assertRaises(ValueError,evidence,xml,'119hr38')
        for stop in ('2026-12-09','2026-12-10'):
            alt=xml.replace(b'</isOriginalCosponsor>',('</isOriginalCosponsor><sponsorshipWithdrawnDate>'+stop+'</sponsorshipWithdrawnDate>').encode())
            status[k]=(*evidence(alt,k),'synthetic')
            self.assertEqual(row(F,C)['withdrawn_by_cutoff'],stop<=END)

    def test_overlap(self):
        x=(S,'119hr38','2025-06-17',False,'sample',1)
        r=audit(F,[x,x,(C,*x[1:]),(S,'119hamdt38',x[2],True,'sample',4)],{})
        self.assertEqual((r['distinct_union'],r['within_lane_extra_rows'],r['intersection']),(1,1,['119hr38']))
        self.assertEqual(r['counts']['amendment_in_window'],1)
        self.assertRaises(ValueError,item,dict(type='HR',number=38,congress=119,url='/bill/119/s/38'))

    def test_pages(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as directory:
            path=Path(directory)/'manifest.json'
            spec=dict(pages=[],status=[])
            for n in range(10):
                owner,lane=[(F,S),(F,C),(M,S),(M,C)][n%4]
                page=dict(request=dict(bioguideId=owner.lower(),offset=n//4),pagination=dict(count=3 if owner==F else 2))
                page[lane]=[dict(congress=119,type='HR',number=100+n,introducedDate='2025-02-01')]
                data=json.dumps(page).encode()
                f=path.parent/str(n)
                f.write_bytes(data)
                spec['pages'].append(dict(owner=owner,lane=lane,offset=n//4,rows=1,
                                     file=f.name,sha256=sha256(data).hexdigest()))
            def run():
                data=json.dumps(spec).encode()
                path.write_bytes(data)
                return replay(path,sha256(data).hexdigest())
            r=run()
            self.assertEqual([r[o]['distinct_union'] for o in (F,M)],[6,4])
            self.assertFalse(r[F]['reference_counts_match'])
            self.assertRaises(ValueError,replay,path,'0'*64)
            for n in (0,4,8):
                meta=spec['pages'][n]
                f=path.parent/meta['file']
                page=json.loads(f.read_bytes())
                page['pagination']['count']=4
                data=json.dumps(page).encode()
                f.write_bytes(data)
                meta['sha256']=sha256(data).hexdigest()
            with self.assertRaisesRegex(ValueError,'missing trailing page'): run()
            spec['pages'][0]['owner']=M
            self.assertRaises(ValueError,run)
            spec['pages'][0]['owner']=F
            spec['pages'][4]['offset']=0
            self.assertRaises(ValueError,run)

    def test_raw(self):
        url='https://api.congress.gov/v3/amendment/119/hamdt/13'
        r=dict(url=url+'?format=json',congress=119,submittedDate=END)
        self.assertEqual(item(r),('119hamdt13',END,True))
        self.assertEqual(item(dict(r,url=url,amendmentType='HAMDT')),item(r))
        for change in (dict(congress=118),dict(number=14),dict(amendmentNumber='013'),
                       dict(type='HR'),dict(url=url+'#other'),dict(url=url.replace('/hamdt/','/samdt/')),
                       dict(url=url.replace('api.congress.gov','api.congress.gov.example')),
                       dict(url=url.replace('amendment','bill')),dict(url=url+'?url=x')):
            self.assertRaises(ValueError,item,dict(r,**change))
        old=dict(type='HR',number=13,congress=117,introducedDate='2021-01-03',
                 url='https://api.congress.gov/v3/bill/117/hr/13?format=json')
        self.assertRaises(ValueError,item,dict(old,number=14))
        rows=[(S,*item(old),'s',1),(C,*item(old),'c',1),(S,*item(r),'s',2),
              (S,*item(dict(r,submittedDate='2026-12-10')),'s',3)]
        a=audit(M,rows,{})
        self.assertEqual((a['raw_rows'],a['distinct_union']),(4,0))
        for label in (S+'_other_bill',C+'_other_bill','amendment_in_window','amendment_outside_window'):
            self.assertEqual(a['counts'][label],1)
        self.assertEqual(a['excluded'][2],['119hamdt13',S,END,'amendment_in_window','s',2])

    def test_bill_cutoff(self):
        def row(n,d):
            return (C,*item(dict(type='HR',number=n,congress=119,introducedDate=d)),'c',n)
        result=audit(F,[row(1,END),row(2,'2026-12-10'),row(3,None)],{})
        self.assertEqual(result['distinct_union'],1)
        self.assertEqual([e[3] for e in result['excluded']],['outside_window','unknown_date'])

    def test_page_owner(self):
        p=dict(offset=0,rows=1,total=1)
        doc={S:[{}],'request':{'bioguideId':'m001184'},'pagination':{'count':1}}
        self.assertEqual(page_meta(doc,p,M,S),1)
        for change in (dict(memberId=F),dict(request={}),dict(request={'bioguideId':'M001184 '}),
                       dict(pagination={'count':2})):
            self.assertRaises(ValueError,page_meta,dict(doc,**change),p,M,S)
        for bad in ('M001185','m001184/',' M001184','ｍ001184'):
            self.assertRaises(ValueError,member,bad)

    def test_nullable_amendment_aliases(self):
        r=dict(type=None,amendmentNumber='13',congress=119,
               url='https://api.congress.gov/v3/amendment/119/hamdt/13',
               introducedDate='2025-02-06')
        expected=('119hamdt13','2025-02-06',True)
        self.assertEqual(item(r),expected)
        self.assertEqual(item(dict(r,number=None)),expected)
        self.assertEqual(item(dict(r,amendmentNumber=None)),expected)
        for bad in [dict(type=''),dict(type=' '),dict(number=''),dict(number=' '),
                    dict(amendmentNumber='14'),dict(amendmentType='SAMDT'),dict(type='HR'),
                    dict(url=r['url'].replace('/hamdt/','/HAMDT/'))]:
            self.assertRaises(ValueError,item,dict(r,**bad))
        del r['url']
        self.assertRaises(ValueError,item,dict(r,type='HAMDT'))

    def test_cosponsor_index_dates(self):
        # Synthetic XML matching the two sanitized date pairs, no archive bytes.
        for n,intro,joined in [('38','2025-06-17','2025-06-24'),('68','2026-01-07','2026-01-08')]:
            key='119hconres'+n
            lead=M if n=='38' else 'X000001'
            xml=(f'<billStatus><bill><congress>119</congress><type>HCONRES</type><number>{n}</number>'
                 f'<introducedDate>{intro}</introducedDate><sponsors><item><bioguideId>{lead}</bioguideId>'
                 f'</item></sponsors><cosponsors><item><bioguideId>{F}</bioguideId>'
                 f'<sponsorshipDate>{joined}</sponsorshipDate><isOriginalCosponsor>false</isOriginalCosponsor>'
                 '</item></cosponsors></bill></billStatus>').encode()
            status={key:(*evidence(xml,key),sha256(xml).hexdigest())}
            def result(d,lane=C,owner=F,proof=status):
                raw=dict(type='HCONRES',number=n,congress=119,introducedDate=d,
                         url=f'https://api.congress.gov/v3/bill/119/hconres/{n}?format=json')
                rows=[(lane,*item(raw),'page',1)]
                return next(x for x in audit(owner,rows,proof)['review'] if x['measure']==key)
            r=result(joined)
            self.assertEqual((r['index_date'],r['status_introduction'],r['event'],r['role']),
                             (joined,intro,joined,'later'))
            self.assertEqual(r['index_alignment'],'matches_owner_cosponsorship')
            self.assertIsNone(r['withdrawn_by_cutoff'])
            self.assertEqual(result(intro)['index_alignment'],'matches_measure_introduction')
            self.assertEqual(result(joined,proof={})['index_alignment'],'uninterpreted')
            self.assertEqual(result(joined,proof={})['role'],'unknown')
            self.assertEqual(result(joined,S)['role'],'held')
            self.assertEqual(result(joined,C,M)['role'],'held')
            self.assertEqual(result('2026-02-02')['role'],'held')
            self.assertRaises(ValueError,evidence,xml.replace(F.encode(),F.lower().encode()),key)
            self.assertRaises(ValueError,evidence,xml,key.replace('119','118'))

    def test_actual_baseline(self):
        import test_introduction_union as old
        for o in (F,M):
            items=list(old.sources(o))
            self.assertEqual({x['key'] for x in items},BASE)
            self.assertEqual({x['key']:('primary' if x['state']=='primary' else 'original',x['day'])
                              for x in items if x['state'] in ('primary','original_cosponsor')},KNOWN[o])


if __name__=='__main__':
    need(len(sys.argv)==3,'manifest and independent SHA256')
    print(json.dumps(replay(Path(sys.argv[1]),sys.argv[2]),sort_keys=True))
