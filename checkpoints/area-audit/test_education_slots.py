"""Private candidate only. Python 3.11+ in checkpoints/area-audit.
python -B test_education_slots.py BASE_SHA TRUST_SHA slots.json
python -B test_education_slots.py --phone /path/to/frontend
Phone test uses Node 24, existing frontend dependencies and /usr/bin/chromium.
Synthetic slots only, actual static ActionReceipt, offline, isolated hash CSP.
Stdout is source for the separate candidate's existing approved script scope.
No HTML input. Independently verify actual input bytes against BASE_SHA before
building. Recompute only changed inline script's existing CSP hash, then pin
the new candidate. Never evaluate generated strings or relax the sandbox.

slots.json (independent raw-byte TRUST_SHA) has exactly edition=BASE_SHA and
slots=array of four objects. Each has owner,route,ref (opaque stable tokens),
id (house:119:1:79 or house:119:1:80), date, measure, question, clerk, proposal,
clerkLabel and proposalLabel (exact trimmed anchor text). Use independently
frozen identity from neutral census, original source hrefs including fragments,
and separate slot refs tied to the issuer's record, never derived by position.
Only use Read proposal text on the candidate. Native test has its own label.

After each render call bindEducationPair(list, {edition,owner,route,area:'Education'},
[{node,owner,route,ref,id,date,measure,question}, ...]). list is the connected
vote list for the active route. Each node is the existing unique source
container of one record. Pass both observed rows from the current renderer,
with owner from the underlying record and route from active navigation.
No fields from the frozen table may fill missing runtime values. On change,
invalidate with bindEducationPair(list,null,[]) before reusing a list.
Returns false with no additions on mismatch. If the two rows are not available
together or their identities cannot be bound independently, stop. No fetch.
Reobserve both routes, links and unrelated rows before considering acceptance.
"""
import json
import re
import sys
import unittest
from hashlib import sha256
from pathlib import Path
import test_education_pair as pair
from test_reader_dependencies import unique, require

PIN='52733f31d008db420a3d8498240154813a212c1ca855e4827db1efe4ddc9a2f6'
OLD='4629a217df45ceef41074a6a007058fad14a6efcc07fc2e3f44716d0281bdcc5'
FIELDS={'owner','route','ref','id','date','measure','question','clerk','proposal','clerkLabel','proposalLabel'}
LABELS={'offer':'Floor offer','question':'Resumed question and tally','decision':'Recorded disposition'}


def documents():
    require(sha256(Path(pair.__file__).read_bytes()).hexdigest()==PIN,'source version')
    docs=pair.documents()
    require('print' not in docs,'recheck print availability')
    return [dict(label=label,**docs[k]) for k,label in LABELS.items()]


def validate(base,pin,raw,native=False):
    require(re.fullmatch('[0-9a-f]{64}',base) and base not in (OLD,'0'*64)
            and sha256(raw).hexdigest()==pin,'wrong candidate or trust pin')
    data=json.loads(raw,object_pairs_hook=unique)
    require(type(data) is dict and set(data)=={'edition','slots'} and data['edition']==base
            and type(data['slots']) is list and len(data['slots'])==4,'scope')
    owners={}
    refs=set()
    for r in data['slots']:
        require(type(r) is dict and set(r)==FIELDS and all(type(v) is str for v in r.values()),'fields')
        require(all(re.fullmatch('[a-zA-Z0-9:._/-]{1,128}',r[k]) for k in ('owner','route','ref')),
                'opaque handles')
        uid=r['id']
        require(uid in pair.PAIR and r['clerk']=='https://clerk.house.gov/Votes/2025'+uid[-2:]
                and r['date']=='2025-03-27' and r['measure']=='119hr1048'
                and r['question']=='On Agreeing to the Amendment','question')
        require(re.fullmatch(r'https://www[.]govinfo[.]gov/content/pkg/CREC-2025-03-25/(?:html/CREC-2025-03-25-pt1-PgH1241(?:-\d+)?[.]htm|pdf/CREC-2025-03-25-pt1-PgH1241(?:-\d+)?[.]pdf)(?:#[A-Za-z0-9=._-]+)?',r['proposal'])
                and r['proposalLabel']==('Bill or amendment text' if native else 'Read proposal text')
                and re.fullmatch('[A-Za-z0-9 .·#:-]{1,80}',r['clerkLabel']),'source controls')
        require(r['ref'] not in refs,'duplicate ref')
        refs.add(r['ref'])
        owner=owners.setdefault(r['owner'],{})
        require(uid not in owner,'duplicate action')
        owner[uid]=r['route']
    require(len(owners)==2 and all(set(v)==set(pair.PAIR) and len(set(v.values()))==1 for v in owners.values())
            and len({v[pair.B] for v in owners.values()})==2,'route ownership')
    return data['slots']


JS=r"""
const bindEducationPair=(()=>{
 const {edition,slots,docs}=__PAYLOAD__;
 const tag='data-education-pair-local';
 const signature=(a,k)=>a.getAttribute('href')===k[0] && a.href===k[0] && a.textContent.trim()===k[1];
 const el=(type,text)=>{const n=document.createElement(type);if(text)n.textContent=text;return n};
 function block(uid){
   const wrap=el('div');
   wrap.setAttribute(tag,uid);
   if(uid==='house:119:1:79'){
     wrap.append(el('p','Roll 79 · No verified local offer or outcome in this view.'));
     return wrap;
   }
   wrap.append(el('p','Roll 80 · Amendment 4 · Independent committee print unavailable in this view.'));
   for(const d of docs){
     const box=el('details');
     box.dataset.pairStage=d.stage;
     box.append(el('summary','Read offline · '+d.label+' · '+d.date));
     const quote=el('blockquote',d.excerpt);
     quote.cite=d.source_link_only;
     box.append(quote,el('p',d.locator));
     wrap.append(box);
   }
   return wrap;
 }
 return function(list,active,rows){
   if(!(list instanceof Element))return false;
   for(const old of list.querySelectorAll('['+tag+']'))old.remove();
   if(!list.isConnected||!active||active.edition!==edition||active.area!=='Education'||
      !Array.isArray(rows)||rows.length!==2)return false;
   const chosen=slots.filter(s=>s.owner===active.owner&&s.route===active.route);
   if(chosen.length!==2)return false;
   const all=[...list.querySelectorAll('a')];
   const nodes=[];
   for(const s of chosen){
     const matches=rows.filter(r=>r&&['owner','route','ref','id','date','measure','question'].every(k=>s[k]===r[k]));
     if(matches.length!==1)return false;
     const n=matches[0].node;
     if(!(n instanceof Element)||n===list||!list.contains(n)||nodes.some(x=>x.contains(n)||n.contains(x)))return false;
     const anchors=[...n.querySelectorAll('a')];
     if(anchors.length!==2||all.filter(a=>a.href===s.clerk).length!==1||
        ![[s.clerk,s.clerkLabel],[s.proposal,s.proposalLabel]].every(k=>anchors.filter(a=>signature(a,k)).length===1))
        return false;
     nodes.push(n);
   }
   if(all.filter(a=>chosen.some(s=>s.proposal===a.href)).length!==2)return false;
   const additions=chosen.map(s=>block(s.id));
   nodes.forEach((node,i)=>node.append(additions[i]));
   return true;
 };
})();
"""


def generate(base,pin,raw,native=False):
    slots=validate(base,pin,raw,native)
    source=json.dumps(dict(edition=base,slots=slots,docs=documents()),sort_keys=True,ensure_ascii=True)
    return JS.replace('__PAYLOAD__',source.replace('<',r'\u003c'))


def fixture(native=False):
    edition=sha256(b'isolated synthetic pair only').hexdigest()
    rows=[dict(owner=o,route='education-'+o,ref='slot-'+o+str(n),id=f'house:119:1:{n}',
               date='2025-03-27',measure='119hr1048',question='On Agreeing to the Amendment',
               clerk='https://clerk.house.gov/Votes/2025'+str(n),
               proposal='https://www.govinfo.gov/content/pkg/CREC-2025-03-25/html/CREC-2025-03-25-pt1-PgH1241.htm',
               clerkLabel='Official vote',proposalLabel='Bill or amendment text' if native else 'Read proposal text')
          for o in ('fixtureA','fixtureB') for n in (79,80)]
    return dict(edition=edition,slots=rows)


class Slots(unittest.TestCase):
    def test_pair(self):
        data=fixture()
        raw=json.dumps(data).encode()
        js=generate(data['edition'],sha256(raw).hexdigest(),raw)
        self.assertEqual([d['stage'] for d in documents()],list(LABELS))
        self.assertIn('No verified local offer or outcome',js)
        with self.assertRaises(ValueError):
            generate(OLD,sha256(raw).hexdigest(),raw)
        with self.assertRaises(ValueError):
            generate(data['edition'],'0'*64,raw)

    def test_negative(self):
        for change in (dict(id=pair.B),dict(route='education-fixtureB'),dict(owner='fixtureB'),
                       dict(date='2025-03-25'),dict(question='On Passage'),dict(ref='slot-fixtureA80'),
                       dict(proposalLabel='Other'),dict(proposal='https://www.govinfo.gov/')):
            data=fixture()
            data['slots'][0].update(change)
            raw=json.dumps(data).encode()
            with self.assertRaises(ValueError):
                generate(data['edition'],sha256(raw).hexdigest(),raw)


PHONE=r'''
// Local component check only. Render static HTML, without an API or external navigation.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const babel = require("next/dist/compiled/babel/core");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const { chromium } = require("@playwright/test");



const load = require.extensions[".js"];
require.extensions[".js"] = (module, file) => {
  if (file.includes("/node_modules/")) return load(module, file);
  const { code } = babel.transformSync(fs.readFileSync(file, "utf8"), {
    babelrc: false, configFile: false,
    presets: [[require("next/dist/compiled/babel/preset-env"), { targets: { node: "current" }, modules: "commonjs" }],
      [require("next/dist/compiled/babel/preset-react"), { runtime: "automatic" }]],
  });
  module._compile(code, file);
};
const ui=process.cwd();
const file=ui+'/components/ActionReceipt.js';
const Old=require(file).default;
const proposal='https://www.govinfo.gov/content/pkg/CREC-2025-03-25/html/CREC-2025-03-25-pt1-PgH1241.htm';
function render(n){
 const data={canonical_action_id:'house:119:1:'+n,chamber:'house',session:1,congress:119,rollcall_number:n,vote_date:'2025-03-27',question:'On Agreeing to the Amendment',measure_reference:{congress:119,type:'hr',number:1048},source_url:'https://clerk.house.gov/Votes/2025'+n,source_basis:[{label:'Read proposal text',url:proposal}],action_label:'H.R. 1048 · Roll '+n};
 return renderToStaticMarkup(React.createElement(Old,{row:data,expanded:true}));
}
const {data,js,docs}=JSON.parse(fs.readFileSync(0,'utf8'));
const crypto=require('node:crypto');
const script=js+'\nwindow.bindFixture=bindEducationPair;';
const hash=crypto.createHash('sha256').update(script).digest('base64');
(async()=>{
const browser=await chromium.launch({executablePath:'/usr/bin/chromium'});
try{
for(const width of [320,360,390]){
 const context=await browser.newContext({viewport:{width,height:780},isMobile:true,hasTouch:true,offline:true});
 const page=await context.newPage();let requests=0;page.on('request',()=>requests++);
 const root='<main>'+[80,79].map(n=>'<article id="slot'+n+'">'+render(n)+'</article>').join('')+'</main>';
 await page.setContent('<meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="Content-Security-Policy" content="default-src \'none\'; script-src \'sha256-'+hash+'\'">'+root+'<script>'+script+'</script>');
 const before=await page.locator('main').innerHTML();
 const call=(owner,mode)=>page.evaluate(({owner,mode,data})=>{
 const list=document.querySelector('main');
 const active={owner,route:'education-'+owner,area:'Education',edition:data.edition};
 const rows=data.slots.filter(s=>s.owner===owner).map(s=>({...s,node:document.querySelector('#slot'+s.id.slice(-2)+' section:has(a)')}));
 let undo=()=>{};
 const anchor=rows[1].node.querySelectorAll('a')[1];
 if(mode==='owner')active.owner=owner==='fixtureA'?'fixtureB':'fixtureA';
 if(mode==='route')active.route='education-fixtureB';
 if(mode==='edition')active.edition='0'.repeat(64);
 if(mode==='stale')rows[1].owner='fixtureB';
 if(mode==='swap') [rows[0].node,rows[1].node]=[rows[1].node,rows[0].node];
 if(mode==='id') [rows[0].id,rows[1].id]=[rows[1].id,rows[0].id];
 if(mode==='alter'){const saved=anchor.href;anchor.href+='#wrong';undo=()=>anchor.href=saved}
 if(mode==='dup'){const copy=anchor.cloneNode(true);list.append(copy);undo=()=>copy.remove()}
 if(mode==='clerk'){const copy=rows[0].node.querySelector('a').cloneNode(true);list.append(copy);undo=()=>copy.remove()}
 if(mode==='date') rows[0].date='2025-03-25';
 if(mode==='stage')rows[1].question='On Passage';
 if(mode==='label'){const saved=anchor.innerHTML;anchor.textContent='Other';undo=()=>anchor.innerHTML=saved}
 const ok=window.bindFixture(list,mode==='clear'?null:active,rows.reverse());
 undo();return ok;
 },{owner,mode,data});
 for(const owner of ['fixtureA','fixtureB']){
 assert(await call(owner,'ok'));assert(await call(owner,'ok'));
 assert.equal(await page.locator('#slot79 details').count(),0);
 assert.equal(await page.locator('#slot80 details').count(),3);
 assert.equal(await page.locator('a').count(),4);
 assert((await page.locator('#slot79').innerText()).includes('No verified local offer or outcome'));
 for(const d of docs){
 const detail=page.locator('details[data-pair-stage="'+d.stage+'"]');await detail.locator('summary').tap();
 assert(await detail.locator('blockquote').isVisible());
 assert.equal(await detail.locator('blockquote').textContent(),d.excerpt);
 assert.equal(await detail.locator('blockquote').getAttribute('cite'),d.source_link_only);
 assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
 }
 assert.equal(await call(owner,'clear'),false);assert.equal(await page.locator('main').innerHTML(),before);
 }
 for(const mode of ['owner','route','edition','stale','swap','id','alter','dup','clerk','date','stage','label']){
 assert(await call('fixtureA','ok'));assert.equal(await call('fixtureA',mode),false,mode);
 assert.equal(await page.locator('main').innerHTML(),before,mode);
 }
 assert.equal(requests,0);console.log(width,'2 routes, 6 excerpt opens, 12 negatives, 0 requests');
 await context.close();
}
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
'''

def phone(ui):
    import subprocess
    source=(ui/'components'/'ActionReceipt.js').read_bytes()
    require(sha256(source).hexdigest()=='d6583ab953e2b758238fb7a9585aae00acd3cdffb8e5dae1d2c3af0d88468b23',
            'wrong component')
    data=fixture(True)
    raw=json.dumps(data).encode()
    js=generate(data['edition'],sha256(raw).hexdigest(),raw,True)
    payload=json.dumps(dict(data=data,js=js,docs=documents())).encode()
    subprocess.run(['node','-e',PHONE],cwd=ui,input=payload,check=True)


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--phone':
        phone(Path(sys.argv[2]).resolve())
        sys.exit(0)
    require(len(sys.argv)==4,'expected candidate digest, trust digest and neutral slots path')
    print(generate(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes()))
