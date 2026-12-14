"""Offline, alongside test_catalog_union.py at 71164431. No private inputs in repo.
python -B test_intro_candidates.py private.json SHA256 OWNER
Independently pin a private manifest with these three keys:
{"catalog":{"file":"ten.json","sha256":"..."},"status":[],"prints":[]}
catalog refers to the previous unchanged ten-page manifest (including its
status pins). Additional status and prints lists each use {key,file,sha256}
with canonical key e.g. 119hr5622. Paths relative to private.json. Supply
exact GovInfo BILLSTATUS-{key}.xml and optional BILLS-{key}ih.xml for cycles.
Omit missing sources. First run emits required package IDs and actual keys.
No title, party, directions, outcomes, editorial selection or live access.
"""
import json, sys, unittest
from pathlib import Path
from hashlib import sha256
from xml.etree import ElementTree as ET
import test_catalog_union as catalog

F,M,S,need=catalog.F,catalog.M,catalog.S,catalog.need
# External nomination strata only. No inferred topic, replacement or scoring.
NOMINEES={F:[('Immigration','8683'),('Health','7535')],
          M:[('Justice','8470'),('Health','4388'),('Immigration','118hr4726')]}
CYCLES={F:('118hr9253','119hr5622'),M:('118hr6824','119hr2267')}


def slots(owner,report):
    for lens,n in NOMINEES[owner]+[('cycle check',key) for key in CYCLES[owner]]:
        options=[n] if 'hr' in n else [c+'hr'+n for c in ('118','119')]
        hits=[row for row in report['review'] if row['measure'] in options
              and any(r[0]==S for r in row['index_rows'])]
        if len(hits)!=1 or len(hits[0]['index_rows'])!=1 or hits[0]['role']=='held':
            yield dict(stratum=lens,possible_keys=options,hold='missing, conflicting or ambiguous sponsor row')
            continue
        hit=hits[0]
        lane,stamp,page,index=hit['index_rows'][0]
        yield dict(stratum=lens,key=hit['measure'],index_date=stamp,page=page,row=index)


def role(owner,slot,raw):
    key=slot['key']
    intro,facts=catalog.evidence(raw,key)
    need(facts.get(owner)==('primary',intro,None) and intro==slot['index_date'],'actor or date')
    return dict(stage='House introduction',role='primary sponsor',day=intro,
                status_sha256=sha256(raw).hexdigest(),locator='bill/sponsors/item/bioguideId + bill/introducedDate',
                limit='No vote, passage, implementation or continuing position established.')


def body(raw,key,owner,stamp):
    # Exact source edition externally pinned. Preserve cross-references and
    # internal dates. No fuzzy match, title comparison or numerical stripping.
    need(b'<!ENTITY' not in raw,'entity')
    doc=ET.fromstring(raw)
    need(doc.tag=='bill' and doc.get('bill-stage')=='Introduced-in-House'
         and doc.findtext('form/congress')==key[:3]+'th CONGRESS'
         and ''.join(doc.findtext('form/legis-num','').split())=='H.R.'+key[5:],'IH identity')
    action,=doc.findall('form/action')
    sponsor,=action.findall('action-desc/sponsor')
    need(sponsor.get('name-id')==owner and action.find('action-date').get('date')==stamp.replace('-',''),
         'IH actor or date')
    text,=doc.findall('legis-body')
    sections=text.findall('.//section')
    need(sections and any(any(''.join(t.itertext()).strip() for t in s.findall('.//text')) and
         'short title' not in s.findtext('header','').lower() for s in sections),'text needed')
    # Any markup change also requires review. Equality proves only this body.
    return sha256(ET.tostring(text,encoding='utf-8')).hexdigest()


def compare(owner,rows):
    a,b=[next((r for r in rows if r.get('key')==k),{}) for k in CYCLES[owner]]
    if not all(r.get('body_sha256') and r.get('fact') for r in (a,b)):
        return 'held: need both actor-bound introductions and complete IH bodies'
    if a['body_sha256']!=b['body_sha256']:
        return 'review differences: compare operative sections, affected class, exceptions and dates'
    return 'identical parsed IH body: group repeated wording, retain both introduction dates and check legal context'


def run(path,pin,owner):
    need(owner in NOMINEES,'owner')
    catalog.load(Path(catalog.__file__),'c4ceac03f3d5aa4712c50d646e80f7f6b1fd67fde49688f19927b404465f1af6')
    m=json.loads(catalog.load(path,pin))
    need(set(m)=={'catalog','status','prints'},'manifest')
    def local(entry):
        f=(path.parent/entry['file']).resolve()
        need(f.is_relative_to(path.parent.resolve()),'relative paths')
        return f
    c=m['catalog']
    report=catalog.replay(local(c),c['sha256'])[owner]
    need(report['reference_counts_match'] and not report['intersection'] and
         not report['within_lane_extra_rows'],'unexpected catalog')
    prior={r['measure']:r['status_sha256'] for r in report['review'] if r['status_sha256']}
    rows=list(slots(owner,report))
    for kind in ('status','prints'):
        entries={r['key']:r for r in m[kind]}
        need(len(entries)==len(m[kind]),'duplicate edition')
        for r in rows:
            if 'key' not in r: continue
            k=r['key']
            if kind=='prints' and k not in CYCLES[owner]: continue
            package='BILLSTATUS-'+k if kind=='status' else 'BILLS-'+k+'ih'
            if k not in entries:
                r.setdefault('needed',[]).append(package+'.xml')
                continue
            e=entries[k]
            raw=catalog.load(local(e),e['sha256'])
            try:
                if kind=='status':
                    need(k not in prior or prior[k]==e['sha256'],'competing status edition')
                    r['fact']=role(owner,r,raw)
                elif 'fact' in r:
                    r['body_sha256']=body(raw,k,owner,r['fact']['day'])
                    r['print_sha256']=e['sha256']
            except (ValueError,ET.ParseError,AttributeError,TypeError):
                r.setdefault('held',[]).append(package+' identity, stage or source conflict')
    return dict(owner=owner,catalog=c['sha256'],manifest=pin,slots=rows,cycle=compare(owner,rows),
                boundary='Nominated discovery only. Issue relevance and persistence unadjudicated.')


class Tests(unittest.TestCase):
    def test_selection(self):
        def hit(k): return dict(measure=k,index_rows=[[S,'2025-01-10','page',1]],role='unknown')
        rows=[hit('119hr8683'),hit('118hr8683'),hit('119hr7535')]
        a=list(slots(F,dict(review=rows)))
        self.assertIn('hold',a[0])
        self.assertEqual(a[1]['key'],'119hr7535')
        self.assertEqual(len(a),4)
        self.assertTrue(all('hold' in x for x in slots(M,dict(review=rows))))

    def test_synthetic_only(self):
        rows=[]
        for key,year in zip(CYCLES[F],('2023','2025')):
            d=year+'-02-01'
            status=f'<billStatus><bill><congress>{key[:3]}</congress><type>HR</type><number>{key[5:]}</number><introducedDate>{d}</introducedDate><sponsors><item><bioguideId>{F}</bioguideId></item></sponsors></bill></billStatus>'.encode()
            slot=dict(key=key,index_date=d)
            fact=role(F,slot,status)
            self.assertRaises(ValueError,role,M,slot,status)
            self.assertRaises(ValueError,role,F,dict(slot,index_date=year+'-02-02'),status)
            xml=f'<bill bill-stage="Introduced-in-House" bill-type="ol"><form><congress>{key[:3]}th CONGRESS</congress><legis-num>H. R. {key[5:]}</legis-num><action><action-date date="{year}0201"/><action-desc><sponsor name-id="{F}"/></action-desc></action></form><legis-body><section><header>Eligibility</header><text>Before 2030</text></section></legis-body></bill>'.encode()
            rows.append(dict(key=key,fact=fact,body_sha256=body(xml,key,F,d)))
            self.assertRaises(ValueError,body,xml.replace(b'Introduced',b'Engrossed'),key,F,d)
            self.assertRaises(ValueError,body,xml.replace(b'Eligibility',b'Short title'),key,F,d)
        self.assertTrue(compare(F,rows[:1]).startswith('held'))
        self.assertTrue(compare(F,rows).startswith('identical'))
        rows[-1]['body_sha256']=body(xml.replace(b'2030',b'2031'),key,F,d)
        self.assertTrue(compare(F,rows).startswith('review'))


if __name__=='__main__':
    need(len(sys.argv)==4,'manifest, digest, owner')
    print(json.dumps(run(Path(sys.argv[1]),sys.argv[2],sys.argv[3]),indent=2))
