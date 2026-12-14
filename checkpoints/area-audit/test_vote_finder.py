"""Offline jump aid for an isolated candidate. Run in checkpoints/area-audit:
 python -B test_vote_finder.py --phone /path/to/frontend
 python -B test_vote_finder.py BASE_SHA TRUST_SHA neutral.json

Independently verify separate candidate bytes and the raw UTF-8 manifest.
Manifest = {edition:BASE_SHA,rows:[...]}, one row per Clerk record on each
participating route, in original DOM order. Fields as in sample(). Use opaque
stable refs unique within route, area as below, neutral kind from exact
question metadata (other if unknown), measure e.g. 119hr27 or null if
unindexed. No markup, position, link label or member record as input.
Stdout goes into existing approved script scope, keeping CSP restrictions.
Pin resulting bytes separately. Do not run on sealed or live copies.

Call mountVoteFinder(null) before navigation. After render and local binding:
mountVoteFinder(host,list,getActive,rows). host is a dedicated empty element
outside list but inside this Vote record disclosure. getActive() returns
{edition,owner,route,area} from current navigation. rows from renderer carry
the exact neutral fields plus node (focusable row wrapper or article) and
clerkAnchor (source role). Never populate observations from trust or DOM text.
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


def generate(base,pin,raw):
    require(re.fullmatch('[a-f0-9]{64}',base) and base not in ('0'*64,prior.edu.OLD)
            and sha256(raw).hexdigest()==pin,'edition or trust pin')
    data=json.loads(raw,object_pairs_hook=unique)
    require(type(data)==dict and set(data)=={'edition','rows'} and data['edition']==base
            and type(data['rows'])==list and 0<len(data['rows'])<=256,'scope')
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
   function valid(){
     const a=getActive();
     if(!live||!host.isConnected||!list.isConnected||!scope.length||rows.length!==scope.length||
        a?.edition!==edition||list.querySelectorAll('a[href^="https://clerk.house.gov/Votes/"]').length!==rows.length)return false;
     return scope.every((s,i)=>{
       const r=rows[i],node=r?.node,c=r?.clerkAnchor,prev=rows[i-1]?.node;
       return ['owner','route','area'].every(k=>a[k]===s[k])&&
         ['owner','route','area','ref','id','kind','measure','clerk'].every(k=>r?.[k]===s[k])&&
         node instanceof HTMLElement&&node!==list&&list.contains(node)&&
         (!prev||(!prev.contains(node)&&(prev.compareDocumentPosition(node)&4)))&&
         c instanceof HTMLAnchorElement&&node.contains(c)&&c.getAttribute('href')===s.clerk&&c.href===s.clerk;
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
   observer.observe(list,{subtree:true,childList:true,attributes:true,attributeFilter:['href']});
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
        if row['id']==prior.J:
            # Synthetic list depth only. No attributed interactions or outcomes.
            for n in range(401,425):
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


def compile_test(data):
    raw=json.dumps(data).encode()
    return generate(data['edition'],sha256(raw).hexdigest(),raw)


class Contract(unittest.TestCase):
    def test_reject(self):
        for edit in [dict(owner=prior.OWNERS[1]),dict(measure='118hr27'),dict(id=prior.B),
                     dict(kind='unknown'),dict(clerkLabel='forbidden'),dict(clerk=prior.justice.CLERK)]:
            d=sample()
            d['rows'][0].update(edit)
            with self.assertRaises(ValueError): compile_test(d)
        for base in [prior.edu.OLD,'0'*64]:
            with self.assertRaises(ValueError): compile_test(dict(sample(),edition=base))
        with self.assertRaises(ValueError): generate(sample()['edition'],'0'*64,b'{}')

    def test_noread(self):
        code=compile_test(sample())
        for forbidden in ('innerText','innerHTML','textContent.trim','localStorage','fetch(','location.',
                          'clerkLabel','proposalLabel','console.'):
            self.assertNotIn(forbidden,code)


PHONE=prior.PHONE.split('const {data,js,proof}')[0]+r"""
const {rows,data,script}=JSON.parse(fs.readFileSync(0,'utf8'));
function render(r){
 const [,congress,session,n]=r.id.split(':');
 const m=r.measure?.match(/^\d+(hr|s)(\d+)$/);
 const record={canonical_action_id:r.id,chamber:'house',session:+session,congress:+congress,rollcall_number:+n,
   question:r.kind==='amendment'?'On Agreeing to the Amendment':r.kind==='passage'?'On Passage':'Other',
   source_url:r.clerk,action_label:'Roll '+n,
   source_basis:data.slots.filter(s=>s.ref===r.ref).map(s=>({label:'Read proposal text',url:s.proposal}))};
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
 const before=await links();
 const boot=(route,mode='ok')=>page.evaluate(({route,mode,rows,data})=>{
   window.mount(null);window.bind(null);
   for(const m of document.querySelectorAll('main'))m.hidden=m.id!==route;
   const m=document.getElementById(route),list=m.querySelector('main>div'),host=m.querySelector('aside');
   const observed=rows.filter(r=>r.route===route).map((r,i)=>{
     const node=list.children[i];
     return {...r,node,clerkAnchor:node.querySelector('a[href^="https://clerk.house.gov/Votes/"]')};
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
   return window.mount(host,list,()=>window.active,observed);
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
   const ids=()=>page.locator('main:visible article').evaluateAll(ns=>ns.map(n=>n.dataset.key));
   const order=await ids();
   const justice=route.startsWith('j-');
   if(justice){
     await page.evaluate(()=>window.scrollTo(0,0));
     const target=page.locator('main:visible [data-key="house:119:1:32"]');
     assert((await target.boundingBox()).y>3*760);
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
     await find('hr1048',2,true);await buttons.first().tap();assert.equal(await focus(),'house:119:1:79');
     assert(await page.locator('main:visible [data-local-amendment="house:119:1:79"] p').isVisible());
     await find('Roll 80',1);await buttons.first().tap();assert.equal(await focus(),'house:119:1:80');
     assert.equal(await page.locator('main:visible details').count(),3);
     await find('H.R. 27',0);
   }
   await page.getByRole('button',{name:'Clear',exact:true}).tap();
   assert.equal(await field.inputValue(),'');assert.equal(await buttons.count(),0);
   assert.deepEqual(await ids(),order);assert.deepEqual(await links(),before);
   await find(justice?'hr27':'hr1048',2);
   await page.evaluate(()=>{window.active.owner='stale'});
   await buttons.first().tap();assert.equal(await field.count(),0);
 }
 for(const mode of ['owner','area','route','edition','swap','extra','missing','neighbor','wrongbill']){
   assert.equal(await boot(routes[1],mode),false,mode);assert.equal(await field.count(),0);
 }
 assert(await boot(routes[1]));
 await page.evaluate(()=>{window.observed[0].clerkAnchor.href+='#altered'});
 assert.equal(await field.count(),0);
 assert.equal(requests,0);console.log(width,'4 routes, keyboard/touch and local evidence, 9 invalid mounts, stale click and changed URL blocked, 0 requests');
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
    script=prior.compile_fixture(data)+compile_test(sample())+'\nwindow.mount=mountVoteFinder;window.bind=bindAmendmentSlots;'
    payload=dict(rows=sample()['rows'],data=data,script=script)
    subprocess.run(['node','-e',PHONE],cwd=ui,input=json.dumps(payload).encode(),check=True)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--phone':
        phone(Path(sys.argv[2]).resolve())
    elif len(sys.argv)==4:
        print(generate(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes()))
    else:
        sys.exit('Blocked without independently pinned candidate and neutral list')
