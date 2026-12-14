"""Private offline candidate only. From checkpoints/area-audit run
python -B test_amendment_slots.py BASE_SHA TRUST_SHA slots.json
python -B test_amendment_slots.py --phone /path/to/frontend

Independently hash the separate input candidate and raw UTF-8 trusted manifest.
No manifest means blocked. Supply {edition:BASE_SHA,slots:[...]} with six
records. Each has exactly the fields returned by fixture()['slots'][0].
Use neutral tokens for route and ref, unique by owner/area and row respectively.
Pin from the actual navigation and underlying record, never DOM order. Use
independent census identity including date even for the held row. No link text,
member positions, HTML, or other reader data. A mismatch stops integration.

Stdout replaces the previous optional pair helper in the existing private
script scope. Preserve CSP by updating only that script's approved hash.
Call bindAmendmentSlots(null) before navigation or reusing a container.
After render call bindAmendmentSlots(list,active,rows) with active containing
edition,owner,area,route from current navigation and rows for that route
from the renderer, independently of the trusted manifest. Each row has
owner,area,route,ref,id,date,measure,question,stage,slotRole, plus node
(unique connected source container), clerkAnchor and proposalAnchor (actual
anchor elements assigned by the two source roles). Pass all matching rows.
Never derive identity by link text or infer roles from order. A false return
leaves original links only. Recheck all routes after separately pinning output.
"""
from hashlib import sha256
from pathlib import Path
import json
import re
import sys
import unittest
import test_education_slots as edu
import test_justice_slot as justice
from test_reader_dependencies import require, unique

ED='Education'
JU='Justice/Public Safety'
OWNERS=('F000477','M001184')
A,B=edu.pair.PAIR
J=justice.UID
ROLE='vote-list-amendment'
STAGE='recorded-amendment-question'
FIELDS={'owner','area','route','ref','id','date','measure','question','stage','slotRole','clerk','proposal'}
H1241='https://www.govinfo.gov/content/pkg/CREC-2025-03-25/html/CREC-2025-03-25-pt1-PgH1241.htm'


def fixture():
    slots=[]
    for owner in OWNERS:
        for uid in (A,B,J):
            j=uid==J
            slots.append(dict(owner=owner,area=JU if j else ED,route=('j-' if j else 'e-')+owner,
                ref='test-'+owner+'-'+uid,id=uid,date=justice.DATE if j else '2025-03-27',
                measure='119hr27' if j else '119hr1048',question='On Agreeing to the Amendment',
                stage=STAGE,slotRole=ROLE,clerk='https://clerk.house.gov/Votes/2025'+uid[-2:],
                proposal=justice.ORIGINAL if j else H1241))
    return dict(edition=sha256(b'isolated native test only').hexdigest(),slots=slots)


def validate(base,pin,raw):
    require(re.fullmatch('[0-9a-f]{64}',base) and base not in (edu.OLD,'0'*64)
            and sha256(raw).hexdigest()==pin,'candidate or trust pin')
    data=json.loads(raw,object_pairs_hook=unique)
    require(type(data)==dict and set(data)=={'edition','slots'} and data['edition']==base
            and type(data['slots'])==list and len(data['slots'])==6,'manifest')
    pending={(o,u) for o in OWNERS for u in (A,B,J)}
    routes={}
    refs=set()
    for r in data['slots']:
        require(type(r)==dict and set(r)==FIELDS and all(type(v)==str for v in r.values()),'fields')
        o,u=r['owner'],r['id']
        require((o,u) in pending and r['slotRole']==ROLE and r['stage']==STAGE,'identity or stage')
        pending.remove((o,u))
        require(all(re.fullmatch('[a-zA-Z0-9:._/-]{1,128}',r[k]) for k in ('route','ref'))
                and r['ref'] not in refs,'handles')
        refs.add(r['ref'])
        area=JU if u==J else ED
        require(r['area']==area and routes.setdefault((o,area),r['route'])==r['route'],'scope')
        require(r['question']=='On Agreeing to the Amendment' and
                r['clerk']=='https://clerk.house.gov/Votes/2025'+u[-2:],'Clerk')
        if u==J:
            require(r['measure']=='119hr27' and r['date']==justice.DATE and
                    r['proposal']==justice.ORIGINAL,'Justice source')
        else:
            require(r['measure']=='119hr1048' and r['date']=='2025-03-27' and
                    re.fullmatch(re.escape(H1241[:-4])+r'(?:-[0-9]+)?[.]htm(?:#[a-zA-Z0-9=._-]+)?',
                                 r['proposal']),'Education source')
    require(not pending and len(set(routes.values()))==4,'route collision')
    return data


def evidence():
    for mod,pin in [(edu,'f6c18fd6077f399dd4919eb5173699482a418c3a3fbcbb384e885fca4c0cd9d5'),
                    (justice,'2b354491be944ee650189bffeea3b6a7e6334954afdbb3f1f41c7e7c1daea2f6')]:
        require(sha256(Path(mod.__file__).read_bytes()).hexdigest()==pin,'source version')
    docs=justice.lookup(J,'bundle')['documents']
    return {
        A:dict(note='Roll 79 · No verified local offer or outcome in this view.',docs=[]),
        B:dict(note='Roll 80 · Amendment 4 · Independent committee print unavailable in this view.',
               docs=[dict(stage=d['stage'],label=d['label']+' · '+d['date'],excerpt=d['excerpt'],
                          cite=d['source_link_only'],locator=d['locator']) for d in edu.documents()]),
        J:dict(note='Roll 32 · Part B amendment 2 was rejected. Passage was a separate question on Roll 33.',
               docs=[dict(stage=k,label=d['label'],excerpt=d['excerpt'],cite=d['original_link_only'],
                          locator='H.R. 27 · '+d['label']) for k,d in docs.items()])}


JS=r"""
const bindAmendmentSlots=(()=>{
 const {edition,slots,proof}=__DATA__;
 let installed=[],watch;
 function clear(){
   if(watch)watch.disconnect();
   for(const n of installed)n.remove();
   installed=[];
   return false;
 }
 const make=(tag,value)=>{const n=document.createElement(tag);if(value)n.textContent=value;return n};
 function build(s){
   const data=proof[s.id],wrap=make('div');
   wrap.dataset.localAmendment=s.id;
   wrap.append(make('p',s.date+' · '+data.note));
   for(const d of data.docs){
     const box=make('details'),quote=make('blockquote',d.excerpt);
     box.dataset.localStage=d.stage;
     quote.cite=d.cite;
     box.append(make('summary','Read offline · '+d.label),quote,make('p',d.locator));
     wrap.append(box);
   }
   return wrap;
 }
 const exact=(node,a,url)=>a instanceof HTMLAnchorElement && node.contains(a) &&
       a.getAttribute('href')===url && a.href===url;
 const keys=['owner','route','area','ref','id','date','measure','question','stage','slotRole'];
 return function(list,active,rows){
   clear();
   if(!(list instanceof Element)||!list.isConnected||!active||active.edition!==edition||
      !Array.isArray(rows)||list.querySelector('[data-local-amendment]'))return false;
   const chosen=slots.filter(s=>['owner','area','route'].every(k=>active[k]===s[k]));
   if(!chosen.length||rows.length!==chosen.length)return false;
   const all=[...list.querySelectorAll('a')],nodes=[];
   for(const s of chosen){
     const hits=rows.filter(r=>r&&keys.every(k=>r[k]===s[k]));
     if(hits.length!==1)return false;
     const {node,clerkAnchor,proposalAnchor}=hits[0];
     if(!(node instanceof Element)||node===list||!list.contains(node)||
        nodes.some(n=>n.contains(node)||node.contains(n))||node.querySelectorAll('a').length!==2||
        !exact(node,clerkAnchor,s.clerk)||!exact(node,proposalAnchor,s.proposal)||
        all.filter(a=>a.href===s.clerk).length!==1||
        all.filter(a=>a.href===s.proposal).length!==chosen.filter(t=>t.proposal===s.proposal).length)
        return false;
     nodes.push(node);
   }
   installed=chosen.map(build);
   nodes.forEach((n,i)=>n.append(installed[i]));
   watch=new MutationObserver(clear);
   watch.observe(list,{subtree:true,childList:true,attributes:true,attributeFilter:['href','data-owner','data-route','data-area','data-ref','data-id','data-stage']});
   return true;
 };
})();
"""


def generate(base,pin,raw):
    data=validate(base,pin,raw)
    return JS.replace('__DATA__',json.dumps(dict(**data,proof=evidence()),sort_keys=True).replace('<',r'\u003c'))


def compile_fixture(data):
    raw=json.dumps(data).encode()
    return generate(data['edition'],sha256(raw).hexdigest(),raw)


class Contract(unittest.TestCase):
    def test_neutral(self):
        js=compile_fixture(fixture())
        for forbidden in ('.innerText','.innerHTML','.textContent.trim','clerkLabel','proposalLabel'):
            self.assertNotIn(forbidden,js)
        self.assertEqual([len(evidence()[u]['docs']) for u in (A,B,J)],[0,3,6])
        self.assertEqual(compile_fixture(fixture()),js)

    def test_manifest(self):
        for edit in (dict(owner=OWNERS[1]),dict(area=JU),dict(id=B),dict(stage='passage'),
                     dict(slotRole='passage'),dict(measure='119hr27'),dict(clerkLabel='forbidden'),
                     dict(proposal=justice.ORIGINAL),dict(clerk=justice.CLERK),dict(route='other')):
            d=fixture()
            d['slots'][0].update(edit)
            with self.assertRaises(ValueError):
                compile_fixture(d)
        for data in (dict(fixture(),slots=[]),dict(fixture(),edition=edu.OLD)):
            with self.assertRaises(ValueError):
                compile_fixture(data)
        with self.assertRaises(ValueError):
            generate(fixture()['edition'],'0'*64,b'{}')


# Reuse only the pinned native SSR bootstrap, never the legacy anchor reader.
PHONE=edu.PHONE.split("const proposal=")[0]+r"""
const {data,js,proof}=JSON.parse(fs.readFileSync(0,'utf8'));
function render(s){
 const n=Number(s.id.slice(-2));
 const data={canonical_action_id:s.id,chamber:'house',session:1,congress:119,rollcall_number:n,
    vote_date:s.date,question:s.question,measure_reference:{congress:119,type:'hr',number:Number(s.measure.slice(5))},
    source_url:s.clerk,source_basis:[{label:'Read proposal text',url:s.proposal}],action_label:'Roll '+n};
 return renderToStaticMarkup(React.createElement(Old,{row:data,expanded:true}));
}
const script=js+'\nwindow.applySlots=bindAmendmentSlots;';
const hash=require('node:crypto').createHash('sha256').update(script).digest('base64');
(async()=>{
 const browser=await chromium.launch({executablePath:'/usr/bin/chromium'});
 try{
 for(const width of [320,360,390]){
 const context=await browser.newContext({viewport:{width,height:780},isMobile:true,hasTouch:true,offline:true});
 const page=await context.newPage();let requests=0;page.on('request',()=>requests++);
 const main=['Education','Justice/Public Safety'].map((area,i)=>'<main id="r'+i+'">'+
   data.slots.filter(s=>s.area===area&&s.owner===data.slots[0].owner).reverse()
   .map(s=>'<article id="s'+s.id.slice(-2)+'">'+render(s)+'</article>').join('')+'</main>').join('');
 await page.setContent('<meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'sha256-'+hash+'\'">'+main+'<script>'+script+'</script>');
 const urls=()=>page.locator('a').evaluateAll(as=>as.map(a=>a.getAttribute('href')));
 const before=await urls();
 const call=(route,mode)=>page.evaluate(({data,route,mode})=>{
   const slots=data.slots.filter(s=>s.route===route);
   const {owner,area}=slots[0],active={edition:data.edition,owner,area,route};
   const list=document.getElementById(area==='Education'?'r0':'r1');
   document.querySelectorAll('main').forEach(m=>m.hidden=m!==list);
   const rows=slots.map(s=>{
     const node=list.querySelector('#s'+s.id.slice(-2)+' section:has(a)');
     const a=[...node.querySelectorAll('a')];
     return {...s,node,clerkAnchor:a.find(x=>x.href===s.clerk),proposalAnchor:a.find(x=>x.href===s.proposal)};
   });
   const r=rows[0];
   if(mode==='owner') active.owner=data.slots[3].owner;
   if(mode==='area')active.area='Immigration';
   if(mode==='edition')active.edition='wrong';
   if(mode==='stale')r.route='old';
   if(mode==='bill')r.measure='118hr467';
   if(mode==='unknown')r.id='house:119:1:999';
   if(mode==='stage')r.stage='passage';
   if(mode==='role')[r.clerkAnchor,r.proposalAnchor]=[r.proposalAnchor,r.clerkAnchor];
   if(mode==='duplicate')rows.push(r);
   if(mode==='swap')[r.ref,rows[1].ref]=[rows[1].ref,r.ref];
   if(mode==='neighbor')[r.node,rows[1].node]=[rows[1].node,r.node];
   let undo=()=>{};
   if(mode==='anchor'){const a=r.clerkAnchor.cloneNode(false);list.append(a);undo=()=>a.remove()}
   if(mode==='passage'){r.clerkAnchor.href='https://clerk.house.gov/Votes/202533';undo=()=>r.clerkAnchor.href=r.clerk}
   const ok=window.applySlots(list,mode==='leave'?null:active,rows.reverse());
   undo();return ok;
 },{data,route,mode});
 let opens=0,negatives=0;
 for(const route of new Set(data.slots.map(s=>s.route))){
   const slots=data.slots.filter(s=>s.route===route);
   assert(await call(route,'ok'));assert(await call(route,'ok'));
   assert.equal(await page.locator('[data-local-amendment]').count(),slots.length);
   for(const s of slots){
     const div=page.locator('#s'+s.id.slice(-2)+' [data-local-amendment]');
     assert.equal(await div.getAttribute('data-local-amendment'),s.id);
     assert((await div.locator('p').first().textContent()).includes(proof[s.id].note));
     assert.equal(await div.locator('details').count(),proof[s.id].docs.length);
     for(const d of proof[s.id].docs){
       const box=div.locator('details[data-local-stage="'+d.stage+'"]');
       await box.locator('summary').tap();
       assert(await box.locator('blockquote').isVisible());
       assert.equal(await box.locator('blockquote').textContent(),d.excerpt);
       assert.equal(await box.locator('blockquote').getAttribute('cite'),d.cite);
       assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
       opens++;
     }
   }
   assert.deepEqual(await urls(),before);
 }
 for(const route of [data.slots[0].route,data.slots[2].route]){
   for(const mode of ['owner','area','edition','stale','bill','unknown','stage','role','duplicate','anchor','passage','leave',
                     ...(route===data.slots[0].route?['swap','neighbor']:[])]){
     assert(await call(route,'ok'));assert.equal(await call(route,mode),false,mode);
     assert.equal(await page.locator('[data-local-amendment]').count(),0);negatives++;
   }
   assert(await call(route,'ok'));
   await page.evaluate(async()=>{
     const a=document.querySelector('main:not([hidden]) a'),old=a.href;
     a.href+='#changed';await Promise.resolve();a.href=old;
   });
   assert.equal(await page.locator('[data-local-amendment]').count(),0);negatives++;
 }
 assert.deepEqual(await urls(),before);assert.equal(requests,0);
 console.log(width,'4 routes',opens,'offline opens',negatives,'refusals/invalidations, zero requests');
 await context.close();
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
"""


def phone(ui):
    import subprocess
    require(sha256((ui/'components/ActionReceipt.js').read_bytes()).hexdigest()==
            'd6583ab953e2b758238fb7a9585aae00acd3cdffb8e5dae1d2c3af0d88468b23','native version')
    data=fixture()
    payload=dict(data=data,js=compile_fixture(data),proof=evidence())
    subprocess.run(['node','-e',PHONE],cwd=ui,input=json.dumps(payload).encode(),check=True)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--phone':
        phone(Path(sys.argv[2]).resolve())
    elif len(sys.argv)==4:
        print(generate(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes()))
    else:
        sys.exit('Blocked without independently pinned candidate and slots')
