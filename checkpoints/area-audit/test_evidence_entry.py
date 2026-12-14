"""Private candidate only. python -B test_evidence_entry.py
For JS use python -B test_evidence_entry.py BASE_SHA MANIFEST_SHA routes.json
Verify actual base bytes and freeze the independent JSON array before generation.
Each row has exactly edition (BASE_SHA), owner, area, route, slot (existing
summary/jump host identifier), questions (bool). Use route IDs observed in
that edition. Omit unavailable routes. After native binders succeed call
bindEvidenceEntry(read), dispose before switching. read() returns live
{meta,root,host,record,field,group}; meta independently matches a row.
root is the active issue, host a dedicated empty sibling at existing summary
navigation, record the Vote record container, field the existing finder
input. group is the exact mounted bindEvidenceQuestions section or null.
Use retained renderer references, not a query for any similar heading.
No substitute if an expected mount failed. Keep script in existing CSP flow.

Cold protocol: independently assign one unfamiliar reader per issue and
version (original vs shortcut), starting at issue top, identical viewport.
Ask "Choose a measure on this page. Find a source for it. What happened,
what can you tell about this member, and what remains uncertain? Return
to where you started." No route hints. Log chosen measure, labels in order,
manual scrolls before first readable evidence, return focus, and any help.
Seal responses before checking exact role, stage, locator and limit. Log
original link not tried / inaccessible / opened separately from comprehension.
Do not credit an offline excerpt as an original open or simulated timing as
a human phone run. Include an unsupported lane in the assigned issue mix.
"""
import hashlib
import inspect
import json
from pathlib import Path
import sys
import textwrap
import unittest
from unittest.mock import patch

BASE='ce7d64cd6d5cb23912b890affdddee82085fbf75f15b92eaca07c2961d39025b'
AREAS=('Health','Immigration','Education','Justice/Public Safety')


def compile_entry(base,pin,raw):
    if base!=BASE or hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError('edition or manifest')
    def unique(items):
        if len(dict(items))!=len(items):
            raise ValueError('duplicate field')
        return dict(items)
    rows=json.loads(raw,object_pairs_hook=unique)
    if type(rows)!=list or not 1<=len(rows)<=8:
        raise ValueError('routes')
    seen=set()
    for r in rows:
        if (type(r)!=dict or set(r)!=set('edition owner area route slot questions'.split())
            or r['edition']!=base or r['owner'] not in ('F000477','M001184')
            or r['area'] not in AREAS or type(r['questions'])!=bool
            or r['questions'] and r['area'] not in AREAS[:2]
            or any(type(r[k])!=str or not r[k].isprintable() or not r[k].strip()
                   or '<' in r[k] for k in ('route','slot'))):
            raise ValueError('scope')
        key=r['owner'],r['area']
        if key in seen:
            raise ValueError('duplicate')
        seen.add(key)
    return JS.replace('PINS',json.dumps(rows))


JS=r"""function bindEvidenceEntry(read){
 const pins=PINS;
 const same=(m,p)=>m&&Object.keys(m).length===6&&Object.keys(p).every(k=>m[k]===p[k]);
 let a;
 try{a=read()}catch{return null}
 const pin=pins.find(p=>same(a?.meta,p));
 if(!pin)return null;
 const {root,host,record,field,group}=a, refs={root,host,record,field,group};
 const only=(n,s)=>n?.querySelectorAll(s).length===1?n.querySelector(s):null;
 const boxes=group?[...group.querySelectorAll(':scope > details')]:[];
 const titles=boxes.map(d=>only(d,':scope > summary'));
 const nav=document.createElement('div');
 nav.dataset.evidenceEntry='';
 nav.setAttribute('role','group');nav.setAttribute('aria-label','Go to evidence');
 const hidden='[hidden],[inert],[aria-hidden=true]';
 function valid(){
  try{
   const b=read();
   return same(b.meta,pin)&&Object.keys(refs).every(k=>b[k]===refs[k])&&
    [root,host,record,field,...(group?[group]:[])].every(n=>n instanceof HTMLElement&&
      n.isConnected&&root.contains(n)&&!n.closest(hidden))&&
    host!==root&&!host.closest('details,a,button,summary,label,form')&&!record.contains(host)&&
    !host.contains(record)&&!field.disabled&&only(record,'input[type=search]')===field&&
    root.querySelectorAll('[data-evidence-questions]').length===Number(pin.questions)&&
    (pin.questions?group===only(root,'[data-evidence-questions]')&&!group.contains(host)&&
      !record.contains(group)&&boxes.length===2&&group.children.length===2&&boxes.every((d,i)=>
       d===group.children[i]&&titles[i]&&titles[i]===only(d,':scope > summary')&&
       !titles[i].closest(hidden)&&titles[i].textContent===['What they proposed','What came before the House'][i])
      :group===null)&&[...root.querySelectorAll('[data-evidence-entry]')].every(x=>x===nav);
  }catch{return false}
 }
 if(!valid()||host.childNodes.length)return null;
 let active=true, origin, back, opened=[];
 const observer=new MutationObserver(check);
 function drop(){
   active=false;observer.disconnect();root.removeEventListener('keydown',escape);
   nav.remove();back?.remove();
 }
 function check(){
   if(active&&valid()&&nav.parentElement===host)return true;
   drop();return false;
 }
 function focus(n){
   n.focus({preventScroll:true});n.scrollIntoView({block:'start',behavior:'instant'});
 }
 function restore(){
   if(!check()||!origin)return;
   back.remove();for(const d of opened)d.open=false;
   opened=[];focus(origin);origin=null;
 }
 function escape(e){
   if(!e.defaultPrevented&&origin&&e.key==='Escape'&&
      (e.target===back||titles.includes(e.target))){e.preventDefault();restore()}
 }
 function button(label,fn){
   const b=document.createElement('button');b.type='button';b.className='source-link py-3';
   b.textContent=label;b.onclick=fn;return b;
 }
 back=button('Back to evidence shortcuts',restore);
 function link(label,target){
   const b=button(label,()=>{
     if(!check())return;
     if(origin)restore();
     const chain=[];
     for(let n=target.parentElement;n&&n!==root;n=n.parentElement)
       if(n.matches('details')&&!n.open)chain.unshift(n);
     if(chain.some(d=>d.name))return;
     origin=b;opened=chain;for(const d of opened)d.open=true;
     if(target===field)(field.closest('label')||field).after(back);else group.after(back);
     focus(target);
   });
   nav.append(b);
 }
 if(group){
   link('Member proposal evidence',titles[0]);
   link('House action evidence',titles[1]);
 }
 link('Find a bill or roll in this issue',field);
 const hint=document.createElement('small');
 hint.textContent='Check the stage and source. A House result alone cannot show a member’s position. Some originals require internet access.';
 nav.append(hint);host.append(nav);root.addEventListener('keydown',escape);
 observer.observe(root,{subtree:true,attributes:true,characterData:true,childList:true});
 return drop;
}"""


def fixture(area,owner,route):
    return dict(edition=BASE,area=area,owner=owner,route=route,slot='summary',questions=area in AREAS[:2])


def script(rows):
    raw=json.dumps(rows).encode()
    return compile_entry(BASE,hashlib.sha256(raw).hexdigest(),raw)


class Entry(unittest.TestCase):
    def test_pins(self):
        r=fixture('Health','F000477','h')
        for rows in ([],[r,r],[dict(r,owner='other')],[dict(r,edition='old')],
                     [dict(r,area='Education')],[dict(r,slot='')],[dict(r,mark='x')]):
            with self.assertRaises(ValueError):script(rows)
        with self.assertRaises(ValueError):compile_entry(BASE,'0'*64,b'[]')

    def visit(self,page,meta):
        r=fixture(meta['area'],meta['owner'],meta['route'])
        page.evaluate("""p=>{
          const {root,record,host}=c,entry=document.createElement('div');
          root.prepend(entry);entry.style.marginBottom='1250px';
          const group=host.querySelector('[data-evidence-questions]');
          window.state={meta:p,root,host:entry,record,field:record.querySelector('input'),group};
          window.start=()=>("""+script([r])+""")(()=>state);
          window.scrollTo(0,0);
        }""",r)
        self.assertTrue(page.evaluate("""()=>{
          for(const k of ['owner','area','route','slot','edition']){
            const v=state.meta[k];state.meta[k]='other';if(start())return false;state.meta[k]=v
          }
          const g=state.group.cloneNode(true);state.group.after(g);
          if(start())return false;g.remove();
          window.stopEntry=start();return !!stopEntry&&!start()
        }"""))
        for i,label in enumerate(('Member proposal evidence','House action evidence')):
            trigger=page.get_by_text(label,exact=True)
            self.assertGreater(page.locator('#pane summary').nth(i).bounding_box()['y'],780)
            if i:trigger.press('Enter')
            else:trigger.tap()
            self.assertTrue(page.evaluate("""i=>{
              const d=state.group.children[i], y=d.lastElementChild.getBoundingClientRect();
              return d.open&&document.activeElement===d.firstChild&&
                d.firstChild.getBoundingClientRect().top>=-1&&y.top<innerHeight&&
                document.documentElement.scrollWidth<=innerWidth
            }""",i))
            if i:
                page.get_by_role('button',name='Open '+('S. 5' if r['area']=='Immigration' else 'H.R. 2483')+' House result offline').tap()
                self.assertTrue(page.evaluate('c.action.open&&c.record.open'))
                page.get_by_text('Back to the two questions',exact=True).tap()
                page.get_by_text('Back to evidence shortcuts',exact=True).tap()
            else:
                page.keyboard.press('Escape')
            self.assertTrue(trigger.evaluate('(b)=>b===document.activeElement'))
        page.get_by_text('Find a bill or roll in this issue',exact=True).tap()
        self.assertTrue(page.evaluate('document.activeElement===state.field&&c.record.open'))
        page.get_by_text('Back to evidence shortcuts',exact=True).tap()
        self.assertTrue(page.evaluate("""()=>{
          if(c.record.open)return false;
          state.meta.route='gone';state.host.querySelector('button').click();
          state.host.remove();return !state.group.firstChild.open&&!document.querySelector('[data-evidence-entry]')
        }"""))

    def test_questions(self):
        # Insert a test hook only into the in-memory Playwright driver, before
        # its existing interactions. Run the entire original regression too.
        import test_evidence_questions as q
        driver=textwrap.dedent(inspect.getsource(q.Test.exercise))
        point="first=page.get_by_text('What they proposed',exact=True)"
        self.assertEqual(driver.count(point),1)
        env=dict(vars(q),visit=self.visit)
        exec(driver.replace(point,'visit(page,meta); '+point),env)
        env['exercise'](q.Test(),True)

    def test_finders(self):
        import test_vote_finder as f
        routes={(r['area'],r['owner'],r['route']) for r in f.alias_sample()[0]['rows']}
        code=script([fixture(*r) for r in sorted(routes)])
        point="const order=await ids();"
        self.assertEqual(f.PHONE.count(point),1)
        hook="""assert(await page.evaluate(edition=>{
          const root=document.getElementById(active.route),host=document.createElement('div');
          root.prepend(host);
          const record=root.querySelector('aside'),field=record.querySelector('input');
          window.dropEntry=("""+code+""")(()=>({root,record,field,host,group:null,
             meta:{...active,edition,slot:'summary',questions:false}}));
          return !!dropEntry;
        },"""+json.dumps(BASE)+"""));
        await page.getByText('Find a bill or roll in this issue',{exact:true}).tap();
        assert(await field.evaluate(n=>document.activeElement===n));
        await find(route.startsWith('j-')?'2025 Roll 32':'2025 Roll 79',1);
        await page.keyboard.press('Enter');
        assert.equal(await focus(),route.startsWith('j-')?'house:119:1:32':'house:119:1:79');
        await page.getByText('Back to evidence shortcuts').tap();
        await page.getByRole('button',{name:'Clear',exact:true}).tap();
        await page.evaluate(()=>{dropEntry();document.getElementById(active.route).firstChild.remove()});
        assert.deepEqual(order,await ids());"""
        with patch.object(f,'PHONE',f.PHONE.replace(point,point+hook)):
            f.phone(Path(__file__).resolve().parents[2]/'frontend')


if __name__=='__main__':
    if len(sys.argv)==4 and len(sys.argv[1])==64:
        print(compile_entry(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes()))
    else:
        unittest.main()
