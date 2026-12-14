"""Private adapter only. No reader bytes or DOM copy requested.
At build time pin the untouched input candidate SHA256 separately. Freeze one
JSON record per observed row (see spec plus edition, route and slot). Retain
its canonical digest outside the reader. Bind only if a second independent
renderer observation matches, including exact issue and stable source ID.
No matching role/area or no separate history host means skip that attachment.
Do not assign foreign affairs to a release area. No vote-row attachment.

Call prepare(manifest, trusted_digest, actual_input_sha256) in the private
builder. Pass the result to ATTACH and a synchronous current() which returns
{meta,scope,panel,row,anchor}. meta comes from the actual route and typed
source row, never from the manifest. scope is the single active route root,
panel the existing member-actions or separate committee-history section,
row the dedicated action container, anchor its existing original. Expose
data-source-slot on that container only and data-role-panel on its section.
Call the returned cleanup before navigation/re-render. Do not inject a new
script tag or change CSP. Use existing permitted build pipeline only.
Tests use native VerifiedRoleLine and isolated DOM contract controls.
"""
from pathlib import Path
import subprocess
import unittest
import test_initiative_reader as reader

check = reader.inv.check
digest = reader.gate.b.digest
F, M = reader.F, reader.M
HR, RES, SIX = reader.gate.INTRO, reader.RES, reader.gate.DOCKET


def spec(owner,key):
    reader.inv.pinned(Path(reader.__file__),'7f96eedfd1195708fe5db757422786c9796e8fcd2babc1d904c660e09cc83e3e')
    check(owner in (F,M),'owner')
    if key==SIX:
        source=reader.gate.inspect(key)
        pair=reader.gate.pair
        d=pair.inspect_case('B',M,'Evidence',SIX,pair.READ)
        check(d['member_id'] is None and not d['personal_actions'] and
              d['scope']==pair.Scope.CONTEXT and d['amendment_text'] is None,'context')
        return (dict(owner=owner,issue='Immigration',panel='committee-history',actor=None,
                     role='committee-context',stage=source['stage'],day=source['day'],
                     source=key,url=d['original'],pin=d['excerpt_sha256']),
                ['Read committee docket offline',d['locator'],d['excerpt'],
                 'Committee voice adoption only. The named offerer’s member ID is unverified. '
                 'No individual vote or amendment wording is available here.'])
    _,_,scope,locator,span,note,url=reader.sponsor(owner,key)
    issue,day,pin=('Health','2026-02-26',reader.gate.view.gate.role.introduction()['receipt']) if key==HR else (
        'Foreign Affairs','2025-06-17',reader.PIN)
    return (dict(owner=owner,issue=issue,panel='member-actions',actor=owner,
                 role='sponsor',stage='IH',day=day,source=key+'ih',url=url,pin=pin),
            ['Read introduction evidence offline',locator,span,
             note+' '+scope+' Sponsorship alone cannot establish a vote, passage, enactment or implementation.'])


def prepare(manifest,trusted_digest,actual_input_sha256):
    check(type(manifest) is dict and digest(manifest)==trusted_digest,'missing or changed capture')
    check(isinstance(actual_input_sha256,str) and len(actual_input_sha256)==64 and
          all(c in '0123456789abcdef' for c in actual_input_sha256),'missing input digest')
    key={HR+'ih':HR,RES+'ih':RES,SIX:SIX}.get(manifest.get('source'))
    check(key and all(type(manifest.get(k)) is str and manifest[k].strip() for k in ('route','slot')),'slot')
    expected,lines=spec(manifest.get('owner'),key)
    expected.update(edition=actual_input_sha256,route=manifest['route'],slot=manifest['slot'])
    check(expected==manifest,'wrong scope, source or role')
    return dict(meta=expected,lines=lines)


ATTACH="""(packet,current)=>{
 const {meta:m,lines:[label,locator,span,limit]}=packet;
 const {scope,panel,row,anchor}=current();
 const group='pf-source-only';
 const box=document.createElement('details');
 box.name=group;
 box.dataset.initiativeSource=m.source;
 function valid(){
   const c=current(), a=c.meta;
   if(!a || Object.keys(a).length!==Object.keys(m).length ||
      !Object.keys(m).every(k=>Object.hasOwn(a,k)&&a[k]===m[k]) ||
      c.scope!==scope||c.panel!==panel||c.row!==row||c.anchor!==anchor) return false;
   if(!row || !anchor || !panel || !scope?.isConnected || !scope.contains(panel)|| !panel.contains(row)||
      !row.contains(anchor)||!anchor.matches('a[href]')||anchor.getAttribute('href')!==m.url||
      panel.dataset.rolePanel!==m.panel||row.dataset.sourceSlot!==m.slot||
      row.closest('[data-role-panel]')!==panel||anchor.closest('[data-source-slot]')!==row||
      row.closest('a,button,summary,[hidden],[inert],[aria-hidden=true]')) return false;
   const count=(s,test)=>[...scope.querySelectorAll(s)].filter(test).length;
   return count('[data-source-slot]',x=>x.dataset.sourceSlot===m.slot)===1 &&
     count('a[href]',x=>x.href===m.url)===1 &&
     !count('[data-initiative-source]',x=>x!==box&&x.dataset.initiativeSource===m.source) &&
     ![...row.querySelectorAll('details')].some(x=>x!==box) &&
     !document.querySelector('details[name=pf-source-only]:not([data-initiative-source])') &&
     (!box.isConnected||box.parentElement===row);
 }
 if(!valid()) return null;
 for(const [tag,value] of [['summary',label],['p',locator],['blockquote',span],['p',limit]]){
   const e=document.createElement(tag); e.textContent=value; box.append(e);
 }
 row.append(box);
 const cleanup=()=>{watch.disconnect();box.remove()};
 function guard(){try{if(valid())return true}catch{}cleanup();return false}
 const watch=new MutationObserver(guard);
 watch.observe(document.documentElement,{subtree:true,childList:true,attributes:true});
 box.addEventListener('click',e=>{if(!guard())e.preventDefault()},true);
 return cleanup;
}"""


# Native component renderer. Same Babel transform as frontend/tests/role-phone.cjs.
NODE="""
const fs=require('fs'),babel=require('next/dist/compiled/babel/core'),React=require('react');
const render=require('react-dom/server').renderToStaticMarkup;
const load=require.extensions['.js'];
require.extensions['.js']=(mod,file)=>{
 if(file.includes('/node_modules/')) return load(mod,file);
 mod._compile(babel.transformSync(fs.readFileSync(file,'utf8'),{
 babelrc:false,configFile:false,presets:[
 [require('next/dist/compiled/babel/preset-env'),{targets:{node:'current'},modules:'commonjs'}],
 [require('next/dist/compiled/babel/preset-react'),{runtime:'automatic'}]]}).code,file);
};
const Line=require('./components/VerifiedRoleLine.js').default;
const {introduction,context}=require('./tests/role-fixtures.mjs');
const proof=require('./lib/roleEvidence.mjs').default.find(p=>p.key==='119hconres38');
const row=introduction(proof);
const line=x=>render(React.createElement(Line,{row:x,context:{...context,scope:'119'},kind:'introduction'}));
if(line({...row,role:'cosponsor'})||line({...row,document_id:'119hr7733ih'}))throw Error('role');
console.log(line(row));
"""


class Native(unittest.TestCase):
    def test_pins(self):
        self.assertRaises(ValueError,prepare,None,None,None)
        for owner,key in ((F,HR),(M,RES),(F,SIX),(M,SIX)):
            m=dict(spec(owner,key)[0],route='test',slot='test',edition='a'*64)
            p=prepare(m,digest(m),m['edition'])
            self.assertEqual(p['meta']['actor'],None if key==SIX else owner)
            self.assertRaises(ValueError,prepare,m,digest(m),'b'*64)
            for k,v in [('role','cosponsor'),('issue','Education'),('stage','EH'),('url','wrong'),('actor','unknown')]:
                bad=dict(m,**{k:v})
                self.assertRaises(ValueError,prepare,bad,digest(bad),m['edition'])
            self.assertRaises(ValueError,prepare,dict(m,route='other'),digest(m),m['edition'])

    def test_native(self):
        from playwright.sync_api import sync_playwright
        from shutil import which
        native=subprocess.check_output(['node','-e',NODE],cwd=Path(__file__).resolve().parents[2]/'frontend',text=True)
        self.assertIn('Sponsor of H.Con.Res. 38',native)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=which('chromium'))
            for owner,key in ((F,HR),(M,RES),(M,SIX),(F,SIX)):
                m=dict(spec(owner,key)[0],route='test/'+owner+'/'+key,slot='item',edition='a'*64)
                p=prepare(m,digest(m),m['edition'])
                original=native if key==RES else '<a href="'+m['url']+'">Original</a>'
                for width in (360,390):
                    page=browser.new_page(offline=True,has_touch=True,viewport=dict(width=width,height=780))
                    page.set_content('<main><section data-role-panel="'+m['panel']+'"><div data-source-slot="item">'+original+'</div></section><a href="#other">Other</a></main>')
                    before=page.locator('main').inner_html()
                    page.evaluate("""packet=>{
                      window.meta={...packet.meta};
                      window.scope=document.querySelector('main');
                      window.row=document.querySelector('div');
                      const live=()=>({meta,scope,panel:scope.firstElementChild,row,anchor:row.querySelector('a')});
                      window.mount=()=>("""+ATTACH+""")(packet,live);
                    }""",p)
                    for field in ('route','issue','owner','source','role','slot'):
                        self.assertTrue(page.evaluate("k=>{let v=meta[k];meta[k]='wrong';let ok=mount()===null;meta[k]=v;return ok}",field))
                    self.assertTrue(page.evaluate("""()=>{
                      const other=row.cloneNode(true);scope.append(other);
                      const duplicate=mount()===null;other.remove();
                      const a=row.querySelector('a'),url=a.getAttribute('href');
                      a.setAttribute('href',url+'#wrong');const changed=mount()===null;
                      a.setAttribute('href',url);
                      const existing=document.createElement('details');row.append(existing);
                      const conflict=mount()===null;existing.remove();
                      return duplicate&&changed&&conflict;
                    }"""))
                    self.assertTrue(page.evaluate("()=>{window.stopBinding=mount();return !!stopBinding&&!mount()}"))
                    page.locator('summary').tap()
                    self.assertEqual(page.locator('blockquote').text_content(),p['lines'][2])
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                    page.locator('summary').focus()
                    page.keyboard.press('Enter')
                    self.assertFalse(page.locator('blockquote').is_visible())
                    page.evaluate("()=>{meta.route='away';row.setAttribute('title','changed')}")
                    self.assertEqual(page.locator('details').count(),0)
                    page.evaluate("()=>row.removeAttribute('title')")
                    self.assertEqual(page.locator('main').inner_html(),before)
                    page.close()
            browser.close()
