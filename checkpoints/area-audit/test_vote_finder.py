"""Offline jump aid for an isolated candidate. Run in checkpoints/area-audit:
 python -B test_vote_finder.py --phone /path/to/frontend
 python -B test_vote_finder.py BASE_SHA TRUST_SHA neutral.json LINKS_SHA links.json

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
Clerk citation (2024220 or 202583). Other routes have no Clerk allowance.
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


def generate(base,pin,raw,links_pin,links_raw):
    require(re.fullmatch('[a-f0-9]{64}',base) and base not in ('0'*64,prior.edu.OLD)
            and sha256(raw).hexdigest()==pin,'edition or trust pin')
    data=json.loads(raw,object_pairs_hook=unique)
    require(type(data)==dict and set(data)=={'edition','rows'} and data['edition']==base
            and type(data['rows'])==list and 0<len(data['rows'])<=256,'scope')
    require(sha256(links_raw).hexdigest()==links_pin,'independent links pin')
    links=json.loads(links_raw,object_pairs_hook=unique)
    require(type(links)==dict and set(links)=={'edition','rows'} and links['edition']==base
            and type(links['rows'])==list and len(links['rows'])==len(data['rows']),'link scope')
    pins={}
    for link in links['rows']:
        require(type(link)==dict and set(link)==set(KEY)|{'action','other'} and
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
        require(type(r)==dict and set(r)==FIELDS and all(type(r[k])==str for k in FIELDS-{'measure'}),
                'neutral fields')
        route=r['route']
        require(all(re.fullmatch('[A-Za-z0-9:._/-]{1,128}',r[k]) for k in ('route','ref'))
                and r['owner'] in prior.OWNERS and r['area'] in AREAS and r['kind'] in KINDS
                and routes.setdefault(route,(r['owner'],r['area']))==(r['owner'],r['area']),'route')
        match=re.fullmatch('house:(118|119):([12]):([1-9][0-9]{0,3})',r['id'])
        require(match,'question')
        congress,session,roll=match.groups()
        year=2023+2*(int(congress)-118)+int(session)-1
        require(r['clerk']==f'https://clerk.house.gov/Votes/{year}{roll}' and
                (r['measure'] is None or type(r['measure'])==str and
                 re.fullmatch(congress+'(?:hr|s)[1-9][0-9]{0,4}',r['measure'])),'source identity')
        for k in ('id','ref'):
            key=(route,k,r[k])
            require(key not in seen,'duplicate slot')
            seen.add(key)
        link=pins.pop(tuple(r[k] for k in KEY),None)
        require(link is not None,'missing independent link record')
        spec=PASSAGES.get(r['area'])
        allowed=spec is not None and r['id']==spec[0]
        require(link['action']==(r['clerk'] if allowed else None) and
                (not allowed or (r['measure']==spec[1] and r['kind']=='passage')),'wrong archive role')
        r.update(action=link['action'],other=link['other'])
    for route,(_,area) in routes.items():
        if area in PASSAGES:
            scoped=[r for r in data['rows'] if r['route']==route]
            require(len(scoped)==(7 if area==prior.JU else 15) and
                    sum(r['action'] is not None for r in scoped)==1,'incomplete route')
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
   const original=rows.map(r=>[r?.node,r?.clerkAnchor,r?.archiveBox,r?.archivePanel,r?.archiveAnchor]);
   const exact=(a,url)=>a instanceof HTMLAnchorElement&&a.getAttribute('href')===url&&a.href===url;
   function links(s,r,i){
     const {node:n,clerkAnchor:c,archiveBox:b,archivePanel:p,archiveAnchor:x}=r;
     if(![n,c,b,p,x].every((item,k)=>item===original[i][k])||
        !exact(c,s.clerk)||!n.contains(c)||!c.matches(primary)||c.closest(dep)||
        n.querySelectorAll(primary).length!==1)return false;
     const actions=n.querySelectorAll('[data-local-dependency="action"]');
     if(s.action){
       if(!(b instanceof HTMLElement)||!n.contains(b)||b.closest(dep)||
          !(p instanceof HTMLDetailsElement)||p.parentElement!==b||actions.length!==1||actions[0]!==p||
          !exact(x,s.action)||x.parentElement!==p||!x.matches('a.source-link')||
          x.hasAttribute('data-amendment-anchor')||p.querySelectorAll('a').length!==1||
          !p.querySelector(':scope > summary')||!p.querySelector(':scope > blockquote')||
          p.querySelector(':scope > blockquote').getAttribute('cite')!==s.action)return false;
     }else if(b||p||x||(actions.length&&['Education','Justice/Public Safety'].includes(s.area)))return false;
     const rest=[...n.querySelectorAll('a')].filter(a=>a!==c&&a!==x);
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
   observer.observe(list,{subtree:true,childList:true,attributes:true,attributeFilter:['href','data-amendment-anchor','data-local-dependency','class','cite']});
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
    script=legacy+prior.compile_fixture(data)+compile_test(sample())+'\nwindow.mount=mountVoteFinder;window.bind=bindAmendmentSlots;'
    payload=dict(oldRows=old.contexts(*args),oldDocs=old.sources(),rows=sample()['rows'],data=data,script=script)
    subprocess.run(['node','-e',PHONE],cwd=ui,input=json.dumps(payload).encode(),check=True)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--phone':
        phone(Path(sys.argv[2]).resolve())
    elif len(sys.argv)==6:
        print(generate(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes(),sys.argv[4],Path(sys.argv[5]).read_bytes()))
    else:
        sys.exit('Blocked without independently pinned candidate and neutral list')
