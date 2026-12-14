"""Offline jump aid for an isolated candidate. Run in checkpoints/area-audit:
 python -B test_vote_finder.py --phone /path/to/frontend
 python -B test_vote_finder.py BASE_SHA TRUST_SHA neutral.json LINKS_SHA links.json [CENSUS_SHA census.json]

For the single candidate with the Education Roll 19 exception supply the
independently pinned stripped 1949-question array accepted by
test_recommit_gate.census (never XML, viewer, personal records or link text).
Both 118:2:19 Education rows in neutral.json and runtime observations must
add date and question from the verified record and retain raw 2024019 href.
Only those two links.json rows add alias={raw,canonical,census}, using the
complete observed and canonical Clerk URLs and the census SHA256. Keep the
normal id, owner, area, route and ref. Keep measure exact for bills, null
for non-bill measures with the actual census measure in alias.measure.
Include alias.measure for bills too. Use alias_kind(question) for kind. Never navigate, redirect or replace
an anchor. Identity correspondence does not attest live URL equivalence.

Independently verify separate candidate bytes and the raw UTF-8 manifest.
Manifest = {edition:BASE_SHA,rows:[...]}, one row per Clerk record on each
participating route, in original DOM order. Fields as in sample(). Use opaque
stable refs unique within route, area as below, neutral kind from exact
question metadata (other if unknown), measure e.g. 119hr27 or null if
unindexed. No markup, position, link label or member record as input.
Independently pin links.json raw bytes. Same {edition,rows} envelope, each
row has owner,area,route,ref,id plus action (exact nested Clerk href or null)
and other (ordered raw href strings for all remaining non-Clerk anchors
inside this row, excluding the primary and nested Clerk links). Preserve
duplicates in other if genuinely present. No extra list anchors permitted.
For each participating Justice/Public Safety or Education route require
7 or 15 primaries respectively, including exactly one passage with a nested
Clerk citation (2024220 or 202583). Health and Immigration use 6 and 7 rows respectively.
For these two areas only, add roles parallel to other on every links row.
Use original for ordinary anchors, caveat for the legacy local caveat,
afteraction for the post-House control and hr2494 for the stage trail.
action is null unless an archived action panel is present. For Health 151
it holds the original Cloakroom result URL, for Immigration 23 the exact
Clerk URL. Exclude this anchor from other. Supply the same archiveBox,
archivePanel and archiveAnchor references as above. Always pass otherAnchors
in other order from trusted renderer references on these two routes.
Only enroll observed routes. Compile separately against the actual current
base (no Education alias inheritance), after all disclosures have mounted.
Stdout goes into existing approved script scope, keeping CSP restrictions.
Pin resulting bytes separately. Do not run on sealed or live copies.

Call mountVoteFinder(null) before navigation. After render and local binding:
mountVoteFinder(host,list,getActive,rows). host is a dedicated empty element
outside list but inside this Vote record disclosure. getActive() returns
{edition,owner,route,area} from current navigation. rows from renderer carry
the exact neutral fields plus node (focusable row wrapper or article) and
clerkAnchor (a[data-amendment-anchor="Clerk"]). For each allowed action
also pass archiveBox (actual box given to bindOfflineSources), archivePanel
and archiveAnchor captured directly after that trusted bind from its direct
details[data-local-dependency="action"] and direct a.source-link. Retain
these exact objects until teardown. Never rediscover via an untrusted wrapper.
For other rows omit these three properties. Never populate observations from trust or DOM text.
Supply complete mounted list, not a virtual window. False means no finder.
No notices or rows are hidden. Reset clears search only. Re-pin on rerender.

Independent task: assign unfamiliar readers randomly to the same candidate
with or without this helper. Start at the same issue with Vote record closed.
Ask each to locate H.R. 27, identify what was decided on its amendment and
one limit, and open the supporting source. No list scan by facilitator.
Use a separate group for Roll 79. Log unaided time to correct row, wrong
jumps, source opens, justified uncertainty and accurate explanation separately.
Compare within task, keep prior familiarity separate. No human result here.
"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from hashlib import sha256
import test_amendment_slots as prior
from test_reader_dependencies import require, unique

FIELDS={'owner','area','route','ref','id','clerk','measure','kind'}
AREAS=(prior.JU,prior.ED,'Health','Immigration')
KINDS=('passage','amendment','procedure','other')


PASSAGES={prior.JU:('house:118:2:220','118hr3019'),prior.ED:('house:119:1:83','119hr1048')}
KEY=('owner','area','route','ref','id')


# Fingerprint of the ASCII candidate digest, not a new reader edition.
EDITION_PIN='994a1ed40ff98a7a631f46ba36758f07369e4916499a47cd39b3eb79747f62e4'
SPECIAL='house:118:2:19'
RAW='https://clerk.house.gov/Votes/2024019'
CANON='https://clerk.house.gov/Votes/202419'


def read_census(blob,pin):
    import test_recommit_gate as gate
    require(sha256(Path(gate.__file__).read_bytes()).hexdigest()==
            '9760e3d375177fa1f91c7d8b3c8d951535c539863fb0c63cc4fe47031d0cac2b','census parser')
    gate.census(blob,pin)
    one,=[x for x in json.loads(blob) if x['id']==SPECIAL]
    require(all(one[k] for k in ('date','question','measure')),'unknown census fields')
    return {k:one[k] for k in ('date','question','measure')}


def alias_kind(question):
    import test_question_admission as admission
    if question in admission.PASS:
        return 'passage'
    if question in ('On Agreeing to the Amendment','On Agreeing to the Amendment, as Amended'):
        return 'amendment'
    if question==admission.gate.QUESTION:
        return 'procedure'
    return 'other'


EXT = {'Health':(6,'house:119:1:151','119hr2483'),
       'Immigration':(7,'house:119:1:23','119s5')}


def extended(r,link):
    from test_offline_pairs import export
    area=r['area']
    _,target,bill=EXT[area]
    roles=link['roles']
    require(type(roles)==list and len(roles)==len(link['other']) and
            all(k in ('original','caveat','afteraction','hr2494') for k in roles),'source roles')
    scoped=r['id']==target
    originals=[u for k,u in zip(roles,link['other']) if k=='original']
    if scoped:
        pair=export(area)
        from test_six_disclosures import sources
        proposal=sources()[area]['house'] if area=='Health' else pair['caveat']['url']
        require(originals.count(proposal)==1,'missing exact proposal')
        require(r['kind']=='passage' and r['measure']==bill and pair['action']['event']==target
                and link['action'] in (None,pair['action']['url']),'action citation')
    else:
        require(link['action'] is None,'unrelated citation')
    for role in set(roles)-{'original'}:
        urls=[u for k,u in zip(roles,link['other']) if k==role]
        if role=='caveat':
            require(scoped and urls==[pair['caveat']['url']],'caveat citation')
        elif role=='afteraction':
            import test_after_action as post
            require(scoped and area=='Health' and urls==[u for _,_,docs in post.evidence(area)
                                                         for _,_,u in docs],'funding citation')
        else:
            import test_immigration_receipt as trail
            require(area=='Immigration' and r['id']==trail.identity()['id'] and
                    r['measure']=='118hr2494' and r['kind']=='passage' and
                    originals.count(trail.identity()['proposal'])==1 and
                    urls==[u for _,_,docs in trail.sources() for _,_,u in docs],'trail citation')
    r['roles']=roles


def generate(base,pin,raw,links_pin,links_raw,census_pin=None,census=None):
    require(re.fullmatch('[a-f0-9]{64}',base) and base not in ('0'*64,prior.edu.OLD)
            and sha256(raw).hexdigest()==pin,'edition or trust pin')
    data=json.loads(raw,object_pairs_hook=unique)
    require(type(data)==dict and set(data)=={'edition','rows'} and data['edition']==base
            and type(data['rows'])==list and 0<len(data['rows'])<=256,'scope')
    require(sha256(links_raw).hexdigest()==links_pin,'independent links pin')
    links=json.loads(links_raw,object_pairs_hook=unique)
    require(type(links)==dict and set(links)=={'edition','rows'} and links['edition']==base
            and type(links['rows'])==list and len(links['rows'])==len(data['rows']),'link scope')
    exact=sha256(base.encode('ascii')).hexdigest()==EDITION_PIN
    known=None
    if census is not None or census_pin is not None:
        require(exact and type(census)==bytes and sha256(census).hexdigest()==census_pin,'wrong census')
        known=read_census(census,census_pin)
    aliases=set()
    pins={}
    for link in links['rows']:
        require(type(link)==dict,'link record')
        extra={'alias'} if link.get('id')==SPECIAL and link.get('area')==prior.ED and known else set()
        if link.get('area') in EXT: extra.add('roles')
        require(set(link)==set(KEY)|{'action','other'}|extra and
                all(type(link[k])==str for k in KEY) and type(link['other'])==list and
                all(type(url)==str and re.fullmatch(r'https://(?:[a-z0-9-]+[.])+(?:gov|house[.]gov)/[^\s<>"]+',url)
                    and not re.match(r'https://clerk[.]house[.]gov/',url,re.I) for url in link['other']),
                'neutral links only')
        key=tuple(link[k] for k in KEY)
        require(key not in pins,'duplicate allowance')
        pins[key]=link
    seen=set()
    routes={}
    for r in data['rows']:
        special=type(r)==dict and r.get('id')==SPECIAL and r.get('area')==prior.ED and exact
        extra={'date','question'} if special else set()
        require(type(r)==dict and set(r)==FIELDS|extra and all(type(r[k])==str for k in FIELDS-{'measure'}),
                'neutral fields')
        route=r['route']
        require(all(re.fullmatch('[A-Za-z0-9:._/-]{1,128}',r[k]) for k in ('route','ref'))
                and r['owner'] in prior.OWNERS and r['area'] in AREAS and r['kind'] in KINDS
                and routes.setdefault(route,(r['owner'],r['area']))==(r['owner'],r['area']),'route')
        match=re.fullmatch('house:(118|119):([12]):([1-9][0-9]{0,3})',r['id'])
        require(match,'question')
        congress,session,roll=match.groups()
        year=2023+2*(int(congress)-118)+int(session)-1
        require(r['clerk']==(RAW if special else f'https://clerk.house.gov/Votes/{year}{roll}') and
                (r['measure'] is None or type(r['measure'])==str and
                 re.fullmatch(congress+'(?:hr|s)[1-9][0-9]{0,4}',r['measure'])),'source identity')
        for k in ('id','ref'):
            key=(route,k,r[k])
            require(key not in seen,'duplicate slot')
            seen.add(key)
        link=pins.pop(tuple(r[k] for k in KEY),None)
        require(link is not None,'missing independent link record')
        if special:
            require(known and r['owner'] not in aliases and
                    link.get('alias')==dict(raw=RAW,canonical=CANON,census=census_pin,measure=known['measure'])
                    and r['kind']==alias_kind(known['question'])
                    and r['date']==known['date'] and r['question']==known['question']
                    and r['measure']==(known['measure'] if re.fullmatch('118(?:hr|s)[1-9][0-9]*',
                                                                        known['measure']) else None),
                    'unattested Roll 19')
            aliases.add(r['owner'])
        else:
            require('alias' not in link,'unexpected alias')
        spec=PASSAGES.get(r['area'])
        allowed=spec is not None and r['id']==spec[0]
        if r['area'] in EXT:
            extended(r,link)
        else:
            require(link['action']==(r['clerk'] if allowed else None) and
                (not allowed or (r['measure']==spec[1] and r['kind']=='passage')),'wrong archive role')
        r.update(action=link['action'],other=link['other'])
    for route,(_,area) in routes.items():
        if area in EXT:
            scoped=[r for r in data['rows'] if r['route']==route]
            size,target,_=EXT[area]
            require(len(scoped)==size and sum(r['id']==target for r in scoped)==1,'incomplete issue')
        if area in PASSAGES:
            scoped=[r for r in data['rows'] if r['route']==route]
            require(len(scoped)==(7 if area==prior.JU else 15) and
                    sum(r['action'] is not None for r in scoped)==1,'incomplete route')
    if known or (exact and any(area==prior.ED for _,area in routes.values())):
        require(aliases==set(prior.OWNERS),'missing paired alias')
    return JS.replace('__PIN__',json.dumps(data,sort_keys=True,ensure_ascii=True))


JS=r"""
const mountVoteFinder=(()=>{
 const {edition,rows:trust}=__PIN__;
 let dispose=()=>false;
 const el=(tag,t)=>{const e=document.createElement(tag);if(t)e.textContent=t;return e};
 const button=t=>{const b=el('button',t);b.type='button';return b};
 function parse(q){
   const m=/^(h\.?\s*r\.?|s\.?)\s*([1-9]\d{0,4})$/i.exec(q);
   if(m)return r=>r.measure?.slice(3)===(/^h/i.test(m[1])?'hr':'s')+m[2];
   const n=/^(?:(202[3-6])\s+)?roll\s+([1-9]\d{0,3})$/i.exec(q);
   if(n)return r=>(!n[1]||n[1]===r.year)&&r.roll===n[2];
 }
 return function(host,list,getActive,rows){
   dispose();
   if(!(host instanceof HTMLElement)||!(list instanceof HTMLElement)||list.contains(host)||
      host.childNodes.length||typeof getActive!=='function'||!Array.isArray(rows))return false;
   const active=getActive(),scope=trust.filter(s=>s.route===active?.route).map(s=>({
     ...s,roll:s.id.split(':')[3],year:s.clerk.split('/').pop().slice(0,4)}));
   let live=true,focusNode;
   const primary='a[data-amendment-anchor="Clerk"]',dep='[data-local-dependency]';
   const frozen=rows.map(r=>Array.isArray(r?.otherAnchors)?[...r.otherAnchors]:[]);
   const nested='[data-local-dependency],[data-afteraction],[data-hr2494]';
   function typed(a,role,n){
     const box=a.closest(nested);
     if(role==='original')return !box;
     if(!box||!n.contains(box)||box.parentElement?.closest(nested)||!a.matches('a.source-link'))return false;
     if(role==='caveat')return box.matches('details[data-local-dependency="caveat"]')&&
       a.parentElement===box&&box.querySelector(':scope > blockquote')?.getAttribute('cite')===a.href;
     return box.matches('details[data-'+role+'="local"]')&&a.parentElement.matches('details')&&
       a.parentElement.parentElement?.parentElement===box&&!!a.parentElement.querySelector(':scope > blockquote');
   }
   const original=rows.map(r=>[r?.node,r?.clerkAnchor,r?.archiveBox,r?.archivePanel,r?.archiveAnchor]);
   const exact=(a,url)=>a instanceof HTMLAnchorElement&&a.getAttribute('href')===url&&a.href===url;
   function links(s,r,i){
     const {node:n,clerkAnchor:c,archiveBox:b,archivePanel:p,archiveAnchor:x}=r;
     if(![n,c,b,p,x].every((item,k)=>item===original[i][k])||
        !exact(c,s.clerk)||!n.contains(c)||!c.matches(primary)||c.closest(s.roles?nested:dep)||
        n.querySelectorAll(primary).length!==1)return false;
     const actions=n.querySelectorAll('[data-local-dependency="action"]');
     if(s.action){
       if(!(b instanceof HTMLElement)||!n.contains(b)||b.closest(s.roles?nested:dep)||
          !(p instanceof HTMLDetailsElement)||p.parentElement!==b||actions.length!==1||actions[0]!==p||
          !exact(x,s.action)||x.parentElement!==p||!x.matches('a.source-link')||
          x.hasAttribute('data-amendment-anchor')||p.querySelectorAll('a').length!==1||
          !p.querySelector(':scope > summary')||!p.querySelector(':scope > blockquote')||
          p.querySelector(':scope > blockquote').getAttribute('cite')!==s.action)return false;
     }else if(b||p||x||(actions.length))return false;
     const rest=[...n.querySelectorAll('a')].filter(a=>a!==c&&a!==x);
     if(s.roles&&(!Array.isArray(r.otherAnchors)||r.otherAnchors.length!==rest.length||
        rest.some((a,j)=>a!==frozen[i][j]||a!==r.otherAnchors[j]||!typed(a,s.roles[j],n))))return false;
     return rest.length===s.other.length&&rest.every((a,j)=>exact(a,s.other[j]));
   }
   function valid(){
     const a=getActive();
     if(!live||!host.isConnected||!list.isConnected||!scope.length||rows.length!==scope.length||
        a?.edition!==edition||list.querySelectorAll('a').length!==
        scope.reduce((total,s)=>total+1+Number(!!s.action)+s.other.length,0)||
        list.querySelectorAll(primary).length!==rows.length)return false;
     return scope.every((s,i)=>{
       const r=rows[i],node=r?.node,c=r?.clerkAnchor,prev=rows[i-1]?.node;
       return ['owner','route','area'].every(k=>a[k]===s[k])&&
         ['owner','route','area','ref','id','kind','measure','clerk'].every(k=>r?.[k]===s[k])&&
         (!s.date||(r.date===s.date&&r.question===s.question))&&
         node instanceof HTMLElement&&node!==list&&list.contains(node)&&
         (!prev||(!prev.contains(node)&&(prev.compareDocumentPosition(node)&4)))&&
         links(s,r,i);
     });
   }
   if(!valid())return false;
   const box=el('div'),label=el('label','Find in this vote record '),input=el('input');
   input.type='search';input.autocomplete='off';input.maxLength=32;input.enterKeyHint='search';
   input.placeholder='Bill or roll';input.size=14;input.spellcheck=false;
   const find=button('Find'),reset=button('Clear'),status=el('p'),hits=el('div');
   const help='Use H.R. 123, S. 123, Roll 123 or 2025 Roll 123.';
   const missing=scope.filter(s=>!s.measure).length;
   const count=missing?' '+missing+' record(s) indexed by roll only.':'';
   status.setAttribute('role','status');
   label.append(input);box.append(label,find,reset,el('p',help+count),status,hits);host.append(box);
   function unfocus(){if(focusNode)focusNode.removeAttribute('tabindex');focusNode=null}
   const observer=new MutationObserver(()=>{if(!valid())clear()});
   function clear(){live=false;observer.disconnect();unfocus();box.remove();return false}
   dispose=clear;
   observer.observe(list,{subtree:true,childList:true,attributes:true,attributeFilter:['href','data-amendment-anchor','data-local-dependency','class','cite','data-afteraction','data-hr2494']});
   function empty(){hits.replaceChildren();status.textContent='';unfocus()}
   function search(){
     if(!valid())return clear();
     empty();
     const test=parse(input.value.trim());
     if(!test){status.textContent=help;return}
     scope.forEach((s,i)=>{
       if(!test(s))return;
       const bill=s.measure?s.measure.slice(3).replace(/^hr/,'H.R. ').replace(/^s/,'S. '):'Bill unavailable';
       const b=button(bill+' · '+s.year+' Roll '+s.roll+' · '+s.kind);
       b.onclick=()=>{
         if(!valid())return clear();
         if(!hits.contains(b))return;
         unfocus();
         const n=rows[i].node;
         if(!n.hasAttribute('tabindex')){n.tabIndex=-1;focusNode=n}
         n.focus({preventScroll:true});n.scrollIntoView({block:'start'});
       };
       const p=el('p');p.append(b);hits.append(p);
     });
     const n=hits.childElementCount;
     status.textContent=n?n+(n===1?' match':' matches')+' in this list.':'No exact match in this list.';
     if(n)hits.querySelector('button').focus();
   }
   input.oninput=empty;
   reset.onclick=()=>{input.value='';empty();input.focus()};
   find.onclick=search;
   input.onkeydown=e=>{
     if(e.isComposing)return;
     if(e.key==='Enter'||e.key==='Escape'){e.preventDefault();e.key==='Enter'?search():reset.click()}
   };
   return true;
 };
})();
"""


def sample():
    data=prior.fixture()
    rows=[]
    for r in data['slots']:
        row={k:v for k,v in r.items() if k in FIELDS}
        row['kind']='amendment'
        if row['id'] in (prior.J,prior.A):
            action,measure=PASSAGES[row['area']]
            rows.append(dict(row,id=action,clerk='https://clerk.house.gov/Votes/'+
                             ('2024220' if row['id']==prior.J else '202583'),
                             ref='archive-'+row['ref'],measure=measure,kind='passage'))
            # Synthetic list depth only. No attributed interactions or outcomes.
            for n in range(401,402 if row["id"]==prior.J else 413):
                rows.append(dict(row,id=f'house:118:1:{n}',clerk=f'https://clerk.house.gov/Votes/2023{n}',
                             measure=None,kind='other',ref=row['ref']+'-depth-'+str(n)))
        rows.append(row)
        if row['id']==prior.J:
            # Real passage identity, plus synthetic collisions solely for lookup testing.
            for year,n,m in [(2025,33,'119hr27'),(2025,320,'119hr270'),(2024,32,'118s27'),(2025,12,None)]:
                rows.append(dict(row,id=f'house:{118 if year==2024 else 119}:{2 if year==2024 else 1}:{n}',
                    clerk=f'https://clerk.house.gov/Votes/{year}{n}',measure=m,ref=row['ref']+'-'+str(year)+str(n),
                    kind='passage' if n==33 else 'other'))
    return dict(edition=data['edition'],rows=rows)


def sample_links():
    import test_six_disclosures as old
    docs=old.sources()
    out=sample()
    for r in out['rows']:
        proposal=[s['proposal'] for s in prior.fixture()['slots'] if s['ref']==r['ref']]
        source=docs['Justice' if r['area']==prior.JU else 'Education']
        is_archive=r['clerk']==source['clerk']
        other=[source['house'],source['docs'][1]['url']] if is_archive else proposal
        r.update(action=r['clerk'] if is_archive else None,other=other)
        for k in FIELDS-set(KEY):
            del r[k]
    return out


def alias_sample():
    # Explicitly synthetic semantics. No historical bill, date or question inferred.
    data,links=sample(),sample_links()
    known=dict(date='2024-01-01',measure='118hr99999',question='Fixture question')
    blob=b'isolated synthetic census stub'
    for r,l in zip(data['rows'],links['rows']):
        if r['area']!=prior.ED: continue
        if r['id']=='house:118:1:401':
            r.update(known,id=SPECIAL,clerk=RAW)
            l.update(id=SPECIAL,alias=dict(raw=RAW,canonical=CANON,census=sha256(blob).hexdigest(),
                                          measure=known['measure']))
        elif r['id']=='house:118:1:402':
            r.update(id='house:118:1:19',clerk='https://clerk.house.gov/Votes/202319')
            l.update(id=r['id'])
    return data,links,known,blob


def compile_alias(sample_args):
    from unittest.mock import patch
    data,links,known,blob=sample_args
    raw,extra=json.dumps(data).encode(),json.dumps(links).encode()
    with patch(__name__+'.EDITION_PIN',sha256(sample()['edition'].encode()).hexdigest()), \
         patch(__name__+'.read_census',return_value=known):
        return generate(data['edition'],sha256(raw).hexdigest(),raw,sha256(extra).hexdigest(),
                        extra,sha256(blob).hexdigest(),blob)


def compile_test(data,links=None):
    raw=json.dumps(data).encode()
    extra=json.dumps(links or sample_links()).encode()
    return generate(data['edition'],sha256(raw).hexdigest(),raw,sha256(extra).hexdigest(),extra)


class Contract(unittest.TestCase):
    def test_reject(self):
        for edit in [dict(owner=prior.OWNERS[1]),dict(measure='118hr27'),dict(id=prior.B),
                     dict(kind='unknown'),dict(clerkLabel='forbidden'),dict(clerk=prior.justice.CLERK)]:
            d=sample()
            d['rows'][0].update(edit)
            with self.assertRaises(ValueError): compile_test(d)
        for base in [prior.edu.OLD,'0'*64]:
            with self.assertRaises(ValueError): compile_test(dict(sample(),edition=base))
        with self.assertRaises(ValueError): generate(sample()['edition'],'0'*64,b'{}','0'*64,b'{}')

    def test_link_scope(self):
        for mutation in (dict(action=None),dict(route='fake'),dict(action=prior.justice.CLERK),
                         dict(other=[prior.justice.CLERK]),dict(owner=prior.OWNERS[1])):
            d=sample_links()
            d['rows'][0].update(mutation)
            with self.assertRaises(ValueError): compile_test(sample(),d)
        d=sample_links()
        d['rows'][1]['action']=sample()['rows'][1]['clerk']
        with self.assertRaises(ValueError): compile_test(sample(),d)
        raw=json.dumps(sample()).encode()
        with self.assertRaises(ValueError):
            generate(sample()['edition'],sha256(raw).hexdigest(),raw,'0'*64,json.dumps(d).encode())

    def test_incomplete_route(self):
        d,links=sample(),sample_links()
        for obj in (d,links):
            obj['rows'].pop(0)
        with self.assertRaises(ValueError):
            compile_test(d,links)

    def test_alias_boundary(self):
        data,links,known,blob=alias_sample()
        js=compile_alias((data,links,known,blob))
        self.assertEqual(js.count(RAW),2)
        self.assertNotIn(CANON,js)
        raw,extra=json.dumps(data).encode(),json.dumps(links).encode()
        with self.assertRaises(ValueError):
            generate(data['edition'],sha256(raw).hexdigest(),raw,sha256(extra).hexdigest(),
                     extra,sha256(blob).hexdigest(),blob)
        with self.assertRaises(ValueError):
            read_census(blob,sha256(blob).hexdigest())
        for change in (dict(clerk=CANON),dict(clerk=RAW+'0'),dict(clerk=RAW+'#a'),
                       dict(clerk=RAW.replace('019','0019')),dict(owner=prior.OWNERS[1]),
                       dict(area=prior.JU),dict(route='peer'),dict(id='house:119:1:19'),
                       dict(kind='passage'),dict(question='On Passage'),dict(measure='118hr27'),dict(date='2024-01-02')):
            args=alias_sample()
            args[0]['rows'][1].update(change)
            with self.assertRaises(ValueError): compile_alias(args)
        for change in (dict(raw=CANON),dict(canonical=RAW),dict(census='0'*64),dict(measure='118hr1')):
            args=alias_sample()
            args[1]['rows'][1]['alias'].update(change)
            with self.assertRaises(ValueError): compile_alias(args)
        args=alias_sample()
        args[0]['rows'][2]['clerk']='https://clerk.house.gov/Votes/2023019'
        with self.assertRaises(ValueError): compile_alias(args)

    def test_noread(self):
        code=compile_test(sample())
        for forbidden in ('innerText','innerHTML','textContent.trim','localStorage','fetch(','location.',
                          'clerkLabel','proposalLabel','console.'):
            self.assertNotIn(forbidden,code)


PHONE=prior.PHONE.split('const {data,js,proof}')[0]+r"""
const {rows,data,script,oldRows,oldDocs}=JSON.parse(fs.readFileSync(0,'utf8'));
function render(r){
 const [,congress,session,n]=r.id.split(':');
 const m=r.measure?.match(/^\d+(hr|s)(\d+)$/);
 const old=oldRows.find(x=>x.candidate===r.id);
 const record={canonical_action_id:r.id,chamber:'house',session:+session,congress:+congress,rollcall_number:+n,
   question:r.kind==='amendment'?'On Agreeing to the Amendment':r.kind==='passage'?'On Passage':'Other',
   source_url:r.clerk,action_label:'Roll '+n,
   source_basis:old?[{label:'Read proposal text',url:oldDocs[old.area].house}]:data.slots.filter(s=>s.ref===r.ref).map(s=>({label:'Read proposal text',url:s.proposal}))};
 if(m)record.measure_reference={congress:+congress,type:m[1],number:+m[2]};
 return renderToStaticMarkup(React.createElement(Old,{row:record,expanded:true}));
}
const hash=require('node:crypto').createHash('sha256').update(script).digest('base64');
(async()=>{
const browser=await chromium.launch({executablePath:'/usr/bin/chromium'});
try{
for(const width of [320,360,390]){
 const ctx=await browser.newContext({viewport:{width,height:760},hasTouch:true,isMobile:true,offline:true});
 const page=await ctx.newPage();page.setDefaultTimeout(4000);
 let requests=0;page.on('request',()=>requests++);
 const routes=[...new Set(rows.map(r=>r.route))];
 const lists=routes.map(route=>'<main hidden id="'+route+'"><aside></aside><div>'+
    rows.filter(r=>r.route===route).map(r=>'<article data-key="'+r.id+'">'+render(r)+'</article>').join('')+
    '</div></main>').join('');
 await page.setContent('<meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'sha256-'+hash+'\'">'+lists+'<script>'+script+'</script>');
 const links=()=>page.locator('a').evaluateAll(as=>as.map(a=>a.getAttribute('href')));
 await page.evaluate(({oldRows,rows})=>{
   window.known=new Map();
   for(const m of document.querySelectorAll('main')){
     const scoped=rows.filter(r=>r.route===m.id);
     scoped.forEach((r,i)=>{
       const node=m.querySelector('main>div').children[i];
       const c=node.querySelector('a[href^="https://clerk.house.gov/Votes/"]');
       c.dataset.amendmentAnchor='Clerk';
       const current=oldRows.find(x=>x.candidate===r.id&&x.owner===r.owner);
       if(!current)return;
       const b=c.closest('section');
       if(!window.legacy(b,current))throw Error('legacy component failed');
       const p=b.querySelector(':scope > details[data-local-dependency="action"]');
       window.known.set(r.ref,{archiveBox:b,archivePanel:p,archiveAnchor:p.querySelector(':scope > a')});
     });
   }
 },{oldRows,rows});
 const before=await links();
 const boot=(route,mode='ok')=>page.evaluate(({route,mode,rows,data})=>{
   window.mount(null);window.bind(null);
   for(const m of document.querySelectorAll('main'))m.hidden=m.id!==route;
   const m=document.getElementById(route),list=m.querySelector('main>div'),host=m.querySelector('aside');
   const observed=rows.filter(r=>r.route===route).map((r,i)=>{
     const node=list.children[i];
     return {...r,node,clerkAnchor:node.querySelector('a[data-amendment-anchor="Clerk"]'),...window.known.get(r.ref)};
   });
   const {owner,area}=observed[0];
   window.active={owner,area,route,edition:data.edition};
   const sourceRows=data.slots.filter(s=>s.route===route).map(s=>{
     const r=observed.find(r=>r.ref===s.ref);
     const node=r.node.querySelector('section:has(a)');
     return {...s,node,clerkAnchor:r.clerkAnchor,proposalAnchor:node.querySelector('a[href^="https://www.govinfo.gov/"]')};
   });
   if(!window.bind(list,window.active,sourceRows))throw Error('missing local sources');
   window.observed=observed;
   if(mode==='owner')window.active.owner='other';
   if(mode==='route')window.active.route='wrong';
   if(mode==='edition')window.active.edition='other';
   if(mode==='area')window.active.area='Health';
   if(mode==='swap')observed.reverse();
   if(mode==='extra')observed.push(observed[0]);
   if(mode==='missing')observed.pop();
   if(mode==='neighbor')observed[0].clerkAnchor=observed[1].clerkAnchor;
   if(mode==='wrongbill')observed[0].measure='119hr270';
   const {archiveAnchor:x,archivePanel:p,archiveBox:b,clerkAnchor:c}=observed[0]||{};
   let undo=()=>{};
   if(mode==='primary'||mode==='secondary'||mode==='random'){
     const copy=(mode==='primary'?c:x).cloneNode(false);
     if(mode==='random')copy.href='https://example.gov/extra';
     (mode==='secondary'?p:b).append(copy);undo=()=>copy.remove();
   }
   if(mode==='changed'){const saved=x.href;x.href+='#wrong';undo=()=>x.href=saved}
   if(mode==='untyped'){delete c.dataset.amendmentAnchor;undo=()=>c.dataset.amendmentAnchor='Clerk'}
   if(mode==='lost'){const next=x.nextSibling;x.remove();undo=()=>p.insertBefore(x,next)}
   if(mode==='misplaced'){const next=p.nextSibling;observed[1].node.append(p);undo=()=>b.insertBefore(p,next)}
   if(mode==='fake'){const fake=document.createElement('details');fake.dataset.localDependency='action';
     p.replaceWith(fake);fake.append(p);undo=()=>fake.replaceWith(p)}
   if(mode==='role'){p.dataset.localDependency='caveat';undo=()=>p.dataset.localDependency='action'}
   const ok=window.mount(host,list,()=>window.active,observed);undo();return ok;
 },{route,mode,rows,data});
 const field=page.getByRole('searchbox'),buttons=page.locator('main:visible aside p button');
 const focus=()=>page.evaluate(()=>document.activeElement.dataset.key);
 async function find(query,count,touch=false){
   await field.fill(query);
   if(touch)await page.getByRole('button',{name:'Find',exact:true}).tap();
   else await field.press('Enter');
   assert.equal(await buttons.count(),count,query);
   assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 }
 for(const route of routes){
   assert(await boot(route));
   assert.equal(await field.inputValue(),'');
   const ids=()=>page.locator('main:visible article[data-key]').evaluateAll(ns=>ns.map(n=>n.dataset.key));
   const order=await ids();
   const justice=route.startsWith('j-');
   const archived=page.locator('main:visible details[data-local-dependency="action"]');
   await archived.locator('summary').tap();
   assert(await archived.locator('blockquote').isVisible());
   await find(justice?'2024 Roll 220':'2025 Roll 83',1);
   await page.keyboard.press('Enter');
   assert.equal(await focus(),justice?'house:118:2:220':'house:119:1:83');
   assert(await archived.locator('blockquote').isVisible());
   assert.equal(order.length,justice?7:15);
   await find('Roll 9999',0);
   assert(await archived.locator('blockquote').isVisible());
   if(justice){
     await page.evaluate(()=>window.scrollTo(0,0));
     const target=page.locator('main:visible [data-key="house:119:1:32"]');
     assert((await target.boundingBox()).y>760);
     await find('H.R. 27',2);
     assert.deepEqual(await buttons.allTextContents(),['H.R. 27 · 2025 Roll 32 · amendment','H.R. 27 · 2025 Roll 33 · passage']);
     await page.keyboard.press('Enter');assert.equal(await focus(),'house:119:1:32');
     assert((await target.boundingBox()).y>=-1 && (await target.boundingBox()).y<760);
     const detail=page.locator('main:visible [data-local-stage=offer]');
     await detail.locator('summary').tap();assert(await detail.locator('blockquote').isVisible());
     await find('roll 32',2,true);await buttons.last().tap();assert.equal(await focus(),'house:118:2:32');
     await find('2025 Roll 32',1);await find('S.27',1);await find('hr270',1);
     await find('Roll 12',1);await find('27',0);
     await find('hr 2',0);assert.match(await page.getByRole('status').first().textContent(),/No exact match/);
     await field.press('Escape');assert.equal(await field.inputValue(),'');
     await find('HR27',2);await buttons.last().tap();assert.equal(await focus(),'house:119:1:33');
     assert.equal(await page.locator('main:visible [data-key="house:119:1:33"] details').count(),0);
     assert(await detail.locator('blockquote').isVisible());
   }else{
     await find('Roll 19',2);
     await find('2023 Roll 19',1);await buttons.first().tap();assert.equal(await focus(),'house:118:1:19');
     await find('2024 Roll 19',1);await page.keyboard.press('Enter');assert.equal(await focus(),'house:118:2:19');
     assert.equal(await page.evaluate(()=>document.activeElement.querySelector('a[data-amendment-anchor="Clerk"]').getAttribute('href')),'https://clerk.house.gov/Votes/2024019');
     await find('2025 Roll 19',0);
     await find('hr1048',3,true);await buttons.nth(1).tap();assert.equal(await focus(),'house:119:1:79');
     assert(await page.locator('main:visible [data-local-amendment="house:119:1:79"] p').isVisible());
     await find('Roll 80',1);await buttons.first().tap();assert.equal(await focus(),'house:119:1:80');
     assert.equal(await page.locator('main:visible details[data-local-stage]').count(),3);
     await find('H.R. 27',0);
   }
   await page.getByRole('button',{name:'Clear',exact:true}).tap();
   assert.equal(await field.inputValue(),'');assert.equal(await buttons.count(),0);
   assert(await archived.locator('blockquote').isVisible());
   assert(await page.evaluate(()=>window.observed[0].archivePanel===window.known.get(window.observed[0].ref).archivePanel));
   assert.deepEqual(await ids(),order);assert.deepEqual(await links(),before);
   await find(justice?'hr27':'hr1048',justice?2:3);
   await page.evaluate(()=>{window.active.owner='stale'});
   await buttons.first().tap();assert.equal(await field.count(),0);
 }
 for(const mode of ['primary','secondary','random','changed','untyped','lost','misplaced','fake','role','owner','area','route','edition','swap','extra','missing','neighbor','wrongbill']){
   for(const route of routes)assert.equal(await boot(route,mode),false,mode);assert.equal(await field.count(),0);
 }
 for(const route of [routes[0],routes[2]]){
   assert(await boot(route));
   await find('2024 Roll 19',1);
   await page.evaluate(()=>{window.observed.find(x=>x.id==='house:118:2:19').clerkAnchor.href='https://clerk.house.gov/Votes/202419'});
   assert.equal(await field.count(),0);
   await page.evaluate(()=>{window.observed.find(x=>x.id==='house:118:2:19').clerkAnchor.href='https://clerk.house.gov/Votes/2024019'});
 }
 assert(await boot(routes[1]));
 await page.evaluate(()=>{const p=window.observed[0].archivePanel;p.replaceWith(p.cloneNode(true))});
 assert.equal(await field.count(),0);
 assert(await boot(routes[0]));
 await page.evaluate(()=>{window.observed[0].archiveAnchor.href+='#altered'});
 assert.equal(await field.count(),0);
 assert.equal(requests,0);console.log(width,'4 routes, keyboard/touch and local evidence, 72 invalid mounts, stale click and changed URL blocked, 0 requests');
 await ctx.close();
}
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
"""


def phone(ui):
    require(sha256(Path(prior.__file__).read_bytes()).hexdigest()=='8068ce235bee6080e29202b2f53d07b3d8ad00f3d4c6ede4bcf4c314d383cd85'
            and sha256((ui/'components/ActionReceipt.js').read_bytes()).hexdigest()==
            'd6583ab953e2b758238fb7a9585aae00acd3cdffb8e5dae1d2c3af0d88468b23','component drift')
    data=prior.fixture()
    import test_six_disclosures as old
    require(sha256(Path(old.__file__).read_bytes()).hexdigest()=='c7c439106d0dcb9475ace5a86b3ceeab68bc1e2f80075f19ca4bea4c135c193f','older binder drift')
    sel=old.fixture()
    sel['edition']=data['edition']
    for route in sel['routes']:
        route['owner']=prior.OWNERS[route['owner']=='sample-B']
        route['route']=route['area'][0].lower()+'-'+route['owner']
    raw=json.dumps(sel).encode()
    args=data['edition'],sha256(raw).hexdigest(),raw
    legacy=old.generate(*args)+'\nwindow.legacy=bindOfflineSources;\n'
    alias=alias_sample()
    script=legacy+prior.compile_fixture(data)+compile_alias(alias)+'\nwindow.mount=mountVoteFinder;window.bind=bindAmendmentSlots;'
    payload=dict(oldRows=old.contexts(*args),oldDocs=old.sources(),rows=alias[0]['rows'],data=data,script=script)
    subprocess.run(['node','-e',PHONE],cwd=ui,input=json.dumps(payload).encode(),check=True)



def issue_sample(area,owner):
    """Synthetic neighbors only. Actual selected source tuples, no viewer rows."""
    from test_offline_pairs import export
    import test_after_action as post
    import test_immigration_receipt as trail
    size,target,bill=EXT[area]
    edition='b'*64
    pair=export(area)
    script=post if area=='Health' else trail
    meta=dict(post.identity(area),edition=edition,owner=owner,route=area+'-'+owner,ref='detail')
    rows=[]
    links=[]
    for i in range(size):
        q=target if i==1 else meta['id'] if i==3 and area=='Immigration' else f'house:119:1:{901+i}'
        _,congress,_,roll=q.split(':')
        r=dict(area=area,owner=owner,route=meta['route'],ref='detail' if q==meta['id'] else 'r'+str(i),
               id=q,clerk='https://clerk.house.gov/Votes/'+('2025' if congress=='119' else '2023')+roll,
               measure=bill if i==1 else meta['measure'] if i==3 and area=='Immigration' else '119hr'+str(9900+i),
               kind='passage' if i in (1,3) else 'other')
        rows.append(r)
        link=dict({k:r[k] for k in KEY},other=[],roles=[],action=None)
        if i==1 or (i==3 and area=='Immigration'):
            link['other'].append(pair['caveat']['url'] if area=='Immigration' and i==1 else meta['proposal'])
            link['roles'].append('original')
        if i==1:
            link['action']=pair['action']['url']
            if area=='Health':
                link['other'].append(pair['caveat']['url'])
                link['roles'].append('caveat')
        if q==meta['id']:
            items=post.evidence(area) if area=='Health' else trail.sources()
            for _,_,docs in items:
                for _,_,url in docs:
                    link['other'].append(url)
                    link['roles'].append('afteraction' if area=='Health' else 'hr2494')
        links.append(link)
    return dict(edition=edition,rows=rows),dict(edition=edition,rows=links),meta,script


class IssueFinder(unittest.TestCase):
    def test_roles(self):
        for area in EXT:
            data,links,_,_=issue_sample(area,prior.OWNERS[0])
            compile_test(data,links)
            for i,patch in [(1,dict(action=data['rows'][0]['clerk'])),(1,dict(owner=prior.OWNERS[1])),
                            (1,dict(roles=[])),(1,dict(other=['https://example.gov/fake']*len(links['rows'][1]['other'])))]:
                link=links['rows'][i]
                links['rows'][i]=dict(link,**patch)
                with self.assertRaises(ValueError): compile_test(data,links)
                links['rows'][i]=link
            for obj in (data,links): obj['rows'].pop()
            with self.assertRaises(ValueError): compile_test(data,links)

    def test_issue_phone(self):
        from playwright.sync_api import sync_playwright
        from test_offline_pairs import export
        import test_six_disclosures as legacy
        import shutil
        ui=Path(__file__).resolve().parents[2]/'frontend'
        require(sha256((ui/'components/ActionReceipt.js').read_bytes()).hexdigest()==
                'd6583ab953e2b758238fb7a9585aae00acd3cdffb8e5dae1d2c3af0d88468b23','component drift')
        render=PHONE.split('const hash=')[0].replace('source_url:r.clerk',"vote_date:r.id==='house:119:1:23'?'2025-01-22':undefined,source_url:r.clerk")+"console.log(rows.map(render).join(''));"
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
            for area in EXT:
                for width,owner in zip((360,390),prior.OWNERS):
                    data,links,m,module=issue_sample(area,owner)
                    rows=data['rows']
                    pair=export(area)
                    slots=[dict(ref=r['ref'],proposal=l['other'][0]) for r,l in zip(rows,links['rows'])
                           if l['other']]
                    args=dict(rows=rows,data=dict(slots=slots),oldRows=[])
                    html=subprocess.check_output(['node','-e',render],cwd=ui,input=json.dumps(args).encode()).decode()
                    raw=json.dumps(m).encode()
                    attach=module.compile_slot(m['edition'],sha256(raw).hexdigest(),raw)
                    # Existing disclosure renderer, neutral test route and exact paired excerpts.
                    context=dict(candidate=rows[1]['id'],area=area,owner=owner,route=m['route'])
                    docs=[]
                    for slot in ('action','caveat'):
                        source=pair[slot]
                        lines=source['excerpt']
                        docs.append(dict(source,slot=slot,label=source['stage'],lines=lines if isinstance(lines,list) else [lines]))
                    old=dict(house=links['rows'][1]['other'][0],clerk=rows[1]['clerk'],docs=docs)
                    binder=legacy.JS.replace('__ROUTES__',json.dumps([context])).replace('__SOURCES__',json.dumps({area:old}))
                    page=browser.new_page(viewport=dict(width=width,height=780),has_touch=True,offline=True)
                    page.set_default_timeout(4000)
                    requests=[]
                    page.on('request',lambda r:requests.append(r.url))
                    page.set_content('<details><summary>Vote record</summary><aside></aside><main>'+html+'</main></details>')
                    page.evaluate("""({rows,m,context})=>{
                      const list=document.querySelector('main'),host=document.querySelector('aside');
                      window.state={edition:m.edition,owner:m.owner,area:m.area,route:m.route};
                      window.obs=rows.map((r,i)=>{
                        const node=list.children[i],clerkAnchor=node.querySelector('a');
                        clerkAnchor.dataset.amendmentAnchor='Clerk';
                        return {...r,node,clerkAnchor}
                      });
                      const {node:row,clerkAnchor:clerk}=obs.find(r=>r.id===m.id);
                      const section=clerk.closest('section'),proposal=section.querySelectorAll('a')[1];
                      const r=obs[1],b=r.clerkAnchor.closest('section');
                      if(!("""+binder+""")(b,context))throw Error('receipt');
                      if(!("""+attach+""")(()=>({list,row,section,clerk,proposal,meta:m})))throw Error('trail');
                      const p=b.querySelector('[data-local-dependency="action"]');
                      Object.assign(r,{archiveBox:b,archivePanel:p,archiveAnchor:p.querySelector('a')});
                      obs.forEach(t=>t.otherAnchors=[...t.node.querySelectorAll('a')].filter(a=>a!==t.clerkAnchor&&a!==t.archiveAnchor));
                    """+compile_test(data,links)+"""
                      window.boot=()=>mountVoteFinder(host,list,()=>state,obs);
                    }""",dict(rows=rows,m=m,context=context))
                    self.assertTrue(page.evaluate('boot()'))
                    page.get_by_text('Vote record',exact=True).tap()
                    field=page.get_by_role('searchbox')
                    before=page.locator('main').inner_html()
                    field.fill('H.R. 248' if area=='Health' else 'S. 50')
                    field.press('Enter')
                    self.assertTrue(page.get_by_text('No exact match in this list.',exact=True).is_visible())
                    page.get_by_text('Clear',exact=True).tap()
                    self.assertEqual(field.input_value(),'')
                    for i,query in [(1,'H.R. 2483' if area=='Health' else 'S. 5'),
                                    (1 if area=='Health' else 3,'2025 Roll 151' if area=='Health' else '2023 Roll 225')]:
                        field.fill(query)
                        field.press('Enter')
                        self.assertEqual(page.locator('aside p button').count(),1)
                        page.keyboard.press('Enter')
                        self.assertTrue(page.evaluate('i=>document.activeElement===obs[i].node',i))
                        step=page.locator('main > article').nth(i)
                        if 'Roll' not in query:
                            self.assertEqual(before,page.locator('main').inner_html().replace(' tabindex="-1"','',1))
                            panel=step.locator('[data-local-dependency="action"]')
                            panel.locator('summary').tap()
                            self.assertTrue(panel.locator('blockquote').is_visible())
                        else:
                            trail=step.locator('[data-afteraction],[data-hr2494]')
                            trail.locator(':scope > summary').tap()
                            trail.locator(':scope > details > summary').first.tap()
                            source=trail.locator(':scope > details > details').first
                            source.locator('summary').tap()
                            self.assertTrue(source.locator('blockquote').is_visible())
                            self.assertTrue(panel.locator('blockquote').is_visible())
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                    for k in ('owner','route','area','edition'):
                        self.assertTrue(page.evaluate("""k=>{const v=state[k];state[k]='wrong';
                         const held=!boot();state[k]=v;return held&&boot()}""",k))
                    field.fill('2025 Roll 151' if area=='Health' else '2025 Roll 23')
                    field.press('Enter')
                    self.assertTrue(page.evaluate("""()=>{const last=document.activeElement;
                      state.route='stale';last.click();state.route=obs[0].route;
                      return !document.querySelector('aside input')&&boot()}"""))
                    self.assertTrue(page.evaluate("""()=>{
                      const a=obs[1].otherAnchors[0],copy=a.cloneNode(true);
                      a.replaceWith(copy);const held=!boot();copy.replaceWith(a);
                      return held&&boot()
                    }"""))
                    self.assertTrue(page.evaluate("""()=>{
                      const a=obs[1].archiveAnchor.cloneNode(true);
                      obs[1].node.append(a);const held=!boot();a.remove();
                      return held&&boot()
                    }"""))
                    page.evaluate("obs[1].archiveAnchor.href+='#altered'")
                    self.assertFalse(field.count())
                    self.assertFalse(requests)
                    page.close()
            browser.close()


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--phone':
        phone(Path(sys.argv[2]).resolve())
    elif len(sys.argv) in (6,8):
        print(generate(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes(),sys.argv[4],Path(sys.argv[5]).read_bytes(),
                       *([sys.argv[6],Path(sys.argv[7]).read_bytes()] if len(sys.argv)==8 else [])))
    else:
        sys.exit('Blocked without independently pinned candidate and neutral list')
