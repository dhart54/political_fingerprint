"""Private extension only. Run python -B test_health_jump.py BASE_SHA SLOT_SHA slot.json
after independently verifying candidate bytes. Pin raw neutral JSON with all
test_after_action.identity('Health') fields plus owner, route, ref, edition,
episode (stable episode ref), summary (stable summary ref), and exact fields
from origin(). Derive both episode references from reviewed source metadata,
never from title similarity. If those dependencies cannot be established, stop.

Use bindRenewalJump(read) after mounting receipt and finder. read() returns
{meta,root,source,heading,host,record,list,row,clerk,proposal,panel,matches} afresh
from active renderer state. meta has exactly the slot fields, independently
observed, including the two episode references. root is the active issue,
matches the complete array of summary containers matching the pinned
episode and summary IDs from the renderer, source its unique element, heading its dedicated neutral question
element, host an empty optional insertion point outside interactive elements.
record is Vote record details, list the finder list, row its target wrapper.
Supply the original anchors and actual panel from the trusted after-action
mount, never cloned nodes or matches by list position. Call cleanup before
navigation. No history entries, intercepted links, personal labels or marks.
"""
import json
import re
import shutil
import subprocess
import sys
import unittest
from hashlib import sha256
from pathlib import Path
import test_after_action as post
from test_reader_dependencies import require, unique


def origin():
    return dict(owner='F000477', heading='Which programs would the two bills renew?',
                earlier='house:118:1:715', earlierMeasure='118hr4531',
                related='house:119:1:151', relatedMeasure='119hr2483')


def compile_jump(base,pin,raw):
    require(sha256(raw).hexdigest()==pin,'capture')
    m=json.loads(raw,object_pairs_hook=unique)
    fixed={**origin(),**post.identity('Health')}
    require(set(m)==set(fixed)|{'route','ref','edition','episode','summary'}
            and all(m[k]==v for k,v in fixed.items()) and m['edition']==base
            and all(re.fullmatch('[a-zA-Z0-9_./:-]{1,160}',m[k]) for k in ('episode','summary')),
            'episode identity')
    require(sha256(Path(post.__file__).read_bytes()).hexdigest()==
            '9a0837d8413c2f728f9e5e71f48062de19f48110f19f00d84993dc82cd84ee9b','source renderer')
    target=json.dumps({k:v for k,v in m.items() if k not in ('episode','summary','heading',
                        'earlier','earlierMeasure','related','relatedMeasure')}).encode()
    post.compile_slot(base,sha256(target).hexdigest(),target)
    return JS.replace('PAYLOAD',json.dumps([m,post.evidence('Health')]).replace('<','\\u003c'))


JS=r"""function bindRenewalJump(read){
 const [pin,steps]=PAYLOAD;
 let first;
 try{first=read()}catch{return null}
 if(!first)return null;
 const {root,source,heading,host,record,list,row,clerk,proposal,panel}=first;
 const nodes={root,source,heading,host,record,list,row,clerk,proposal,panel};
 const exact=(a,url)=>a?.matches('a[href]')&&a.href===url&&a.getAttribute('href')===url;
 const children=(p,s)=>Array.from(p.querySelectorAll(':scope > '+s));
 const label=d=>children(d,'summary')[0];
 function receipt(){
   const all=children(panel,'details');
   return panel.matches('details[data-afteraction="local"]')&&
    label(panel)?.textContent==='What happened after the House vote?'&&
    steps.length===all.length&&steps.every(([name,limit,docs],i)=>{
      const step=all[i],parts=children(step,'details');
      return label(step)?.textContent===name&&children(step,'p')[0]?.textContent===limit&&
       parts.length===docs.length&&docs.every(([caption,text,url],j)=>{
         const part=parts[j];
         return label(part)?.textContent==='Read offline · '+caption&&
           children(part,'blockquote')[0]?.textContent===text&&exact(children(part,'a')[0],url);
       });
    })&&panel.querySelectorAll('a').length===3;
 }
 function valid(){
   try{
    const c=read(),m=c.meta;
    if(!Object.keys(nodes).every(k=>nodes[k] instanceof HTMLElement&&nodes[k].isConnected&&
        c[k]===nodes[k]&&root.contains(nodes[k])&&!nodes[k].closest('[hidden],[inert],[aria-hidden=true]'))||
       Object.keys(m).length!==Object.keys(pin).length||!Object.keys(pin).every(k=>Object.hasOwn(m,k)&&m[k]===pin[k]))return false;
    const a='a[data-amendment-anchor="Clerk"]';
    return Array.isArray(c.matches)&&c.matches.length===1&&c.matches[0]===source&&
      source.contains(host)&&source.contains(heading)&&heading.textContent.trim()===pin.heading&&
      !host.closest('a,summary,button')&&!record.contains(source)&&!source.contains(record)&&
      record.matches('details')&&record.contains(list)&&list.contains(row)&&row.contains(panel)&&
      panel.parentElement.contains(clerk)&&panel.parentElement.contains(proposal)&&
      row.querySelectorAll(a).length===1&&
      row.contains(clerk)&&row.contains(proposal)&&clerk.matches(a)&&exact(clerk,pin.clerk)&&
      exact(proposal,pin.proposal)&&![clerk,proposal].some(n=>n.closest('[data-local-dependency],[data-afteraction]'))&&
      [...row.querySelectorAll('a[href]')].filter(x=>!x.closest('[data-local-dependency],[data-afteraction]')&&
        x.href===pin.proposal).length===1&&list.querySelectorAll(a).length===6&&[...list.querySelectorAll(a)].filter(n=>n.href===pin.clerk).length===1&&
      (!row.hasAttribute('data-canonical-action-id')||row.dataset.canonicalActionId===pin.id)&&
      list.querySelectorAll('[data-afteraction]').length===1&&receipt();
   }catch{return false}
 }
 if(!valid()||host.childNodes.length||root.querySelector('[data-renewal-jump]'))return null;
 const button=t=>{const b=document.createElement('button');b.type='button';
   b.className='source-link py-3';b.textContent=t;b.dataset.renewalJump='';return b};
 const jump=button('Open H.R. 2483 · After the House vote (offline)');
 const back=button('Back to the renewal question');
 const target=label(panel);
 let opened=null,live=true;
 function cleanup(){
   live=false;observer.disconnect();panel.removeEventListener('keydown',escape);
   jump.remove();back.remove();
 }
 function guard(){
   if(live&&valid()&&label(panel)===target&&host.firstChild===jump&&host.childNodes.length===1&&
      back.parentElement===panel&&root.querySelectorAll('[data-renewal-jump]').length===2)return true;
   cleanup();return false;
 }
 function show(n){
   n.focus({preventScroll:true});n.scrollIntoView({block:'center',behavior:'instant'});
 }
 function restore(){
   if(!guard()||!opened)return;
   for(const d of opened)d.open=false;
   opened=null;back.hidden=true;
   for(let d=jump.parentElement;d&&d!==root;d=d.parentElement)if(d.matches('details'))d.open=true;
   show(jump);
 }
 function escape(e){if(opened&&e.key==='Escape'){e.preventDefault();restore()}}
 jump.onclick=()=>{
   if(!guard())return;
   const chain=[];
   for(let d=panel;d&&d!==root;d=d.parentElement)if(d.matches('details')&&!d.open)chain.push(d);
   if(chain.some(d=>d.name&&[...document.querySelectorAll('details[open]')].some(x=>x.name===d.name)))return;
   opened=opened||new Set();
   for(const d of chain.reverse()){opened.add(d);d.open=true}
   back.hidden=false;show(target);
 };
 back.hidden=true;back.onclick=restore;panel.addEventListener('keydown',escape);
 host.append(jump);target.after(back);
 const observer=new MutationObserver(guard);
 observer.observe(document.documentElement,{childList:true,subtree:true,attributes:true,characterData:true});
 return cleanup;
}"""


def fixture():
    import test_vote_finder as f
    data,links,m,_=f.issue_sample('Health','F000477')
    # Replace one synthetic neighbor with the earlier House identity.
    for obj in (data,links):
        obj['rows'][0]['id']=origin()['earlier']
    data['rows'][0].update(measure='118hr4531',kind='passage',clerk='https://clerk.house.gov/Votes/2023715')
    meta=dict(m,**{k:v for k,v in origin().items() if k!='owner'},episode='renewal',summary='programs')
    return data,links,m,meta


class Test(unittest.TestCase):
    def test_pin(self):
        *_,m=fixture()
        for patch in (dict(owner='M001184'),dict(area='Justice'),dict(clerk=m['clerk']+'0'),
                      dict(related=m['earlier']),dict(id=m['earlier']),dict(proposal=m['proposal'].replace('eh','ih')),
                      dict(earlierMeasure='119hr2483'),dict(stage='enacted'),dict(edition='a'*64)):
            raw=json.dumps(dict(m,**patch)).encode()
            with self.assertRaises(ValueError):compile_jump(m['edition'],sha256(raw).hexdigest(),raw)

    def test_phone(self):
        import test_vote_finder as f
        from playwright.sync_api import sync_playwright
        ui=Path(__file__).resolve().parents[2]/'frontend'
        require(sha256((ui/'components/ActionReceipt.js').read_bytes()).hexdigest()==
                'd6583ab953e2b758238fb7a9585aae00acd3cdffb8e5dae1d2c3af0d88468b23','native')
        data,links,m,meta=fixture()
        raw=json.dumps(m).encode()
        attach=post.compile_slot(m['edition'],sha256(raw).hexdigest(),raw)
        raw=json.dumps(meta).encode()
        binder=compile_jump(m['edition'],sha256(raw).hexdigest(),raw)
        # Isolate the post-vote panel without the optional legacy citation.
        link=links['rows'][1]
        link['action']=None
        for k in ('roles','other'):link[k].pop(1)
        script=f.compile_test(data,links)
        args=dict(rows=data['rows'],data=dict(slots=[dict(ref=m['ref'],proposal=m['proposal'])]),oldRows=[])
        render=f.PHONE.split('const hash=')[0]+"console.log(rows.map(render).join(''));"
        html=subprocess.check_output(['node','-e',render],cwd=ui,input=json.dumps(args).encode()).decode()
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
            for width in (360,390):
                page=browser.new_page(viewport=dict(width=width,height=780),has_touch=True,offline=True)
                page.set_default_timeout(3500)
                requests=[]
                page.on('request',lambda r:requests.append(r.url))
                page.set_content('<main><details><summary>Policy episodes</summary><section><h3>'+meta['heading']+
                    '</h3><a href="'+m['clerk']+'">Official source</a><div></div></section></details>'+
                    '<details><summary>Vote record</summary><aside></aside><div>'+html+'</div></details></main>')
                page.evaluate("""({meta,rows,m})=>{
                  const root=document.querySelector('main'),source=root.querySelector('section'),
                    heading=source.querySelector('h3'),host=source.querySelector('div'),
                    record=root.lastElementChild,list=record.lastElementChild;
                  const obs=rows.map((r,i)=>{
                    const node=list.children[i],clerkAnchor=node.querySelector('a');
                    clerkAnchor.dataset.amendmentAnchor='Clerk';
                    return {...r,node,clerkAnchor}
                  });
                  const {node:row,clerkAnchor:clerk}=obs.find(r=>r.id===m.id);
                  const section=clerk.closest('section'),proposal=section.querySelectorAll('a')[1];
                  if(!("""+attach+""")(()=>({list,row,section,clerk,proposal,meta:m})))throw Error('receipt');
                  const panel=row.querySelector('[data-afteraction]');
                  obs.forEach(t=>t.otherAnchors=[...t.node.querySelectorAll('a')].filter(a=>a!==t.clerkAnchor));
                """+script+"""
                  if(!mountVoteFinder(record.querySelector('aside'),list,()=>meta,obs))throw Error('finder');
                  window.c={meta,root,source,heading,host,record,list,row,clerk,proposal,panel,matches:[source]};
                  window.mount=()=>("""+binder+""")(()=>c);
                }""",dict(meta=meta,rows=data['rows'],m=m))
                self.assertTrue(page.evaluate("""()=>{
                  for(const k of ['owner','route','edition','ref','area','summary','episode']){
                    const v=c.meta[k];c.meta[k]='other';if(mount())return false;c.meta[k]=v
                  }
                  c.matches.push(c.source);if(mount())return false;c.matches.pop();
                  const p=c.panel,copy=p.cloneNode(true);p.after(copy);
                  if(mount())return false;copy.remove();
                  c.panel=null;if(mount())return false;c.panel=p;
                  const a=c.clerk.cloneNode(true);c.row.append(a);if(mount())return false;a.remove();
                  return !!mount()&&!mount()
                }"""))
                invariant="()=>[history.length,history.state,location.href,[...document.links].map(a=>a.href)]"
                before=page.evaluate(invariant)
                page.get_by_text('Policy episodes',exact=True).tap()
                jump=page.get_by_text('Open H.R. 2483 · After the House vote (offline)',exact=True)
                jump.tap()
                self.assertTrue(page.evaluate('c.record.open&&c.panel.open&&document.activeElement===c.panel.firstElementChild'))
                page.get_by_text('Enacted authorization · December 1, 2025',exact=True).tap()
                panel=page.locator('[data-afteraction] > details[open]')
                panel.locator('details summary').tap()
                self.assertEqual(panel.locator('blockquote').text_content(),post.export('Health')['caveat']['excerpt'])
                page.get_by_text('Back to the renewal question',exact=True).tap()
                self.assertTrue(page.evaluate('!c.record.open&&!c.panel.open&&document.activeElement===c.host.firstChild'))
                page.get_by_text('Vote record',exact=True).tap()
                field=page.get_by_role('searchbox')
                field.fill('2023 Roll 715')
                field.press('Enter')
                jump.press('Enter')
                page.keyboard.press('Escape')
                self.assertEqual(field.input_value(),'2023 Roll 715')
                self.assertTrue(page.get_by_text('1 match in this list.',exact=True).is_visible())
                self.assertTrue(page.evaluate('c.record.open&&!c.panel.open&&document.activeElement===c.host.firstChild'))
                self.assertEqual(before,page.evaluate(invariant))
                self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                self.assertTrue(page.evaluate("""()=>{c.meta.route='stale';c.host.firstChild.click();
                  return !c.panel.open&&!c.host.childNodes.length}"""))
                self.assertTrue(page.evaluate("""()=>{c.meta.route=c.meta.area+'-'+c.meta.owner;
                  if(!mount())return false;
                  c.panel.querySelector('blockquote').textContent='changed';
                  c.host.firstChild.click();return !c.panel.open&&!c.host.childNodes.length}"""))
                self.assertFalse(requests)
                page.close()
            browser.close()


if __name__=='__main__':
    print(compile_jump(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes()))
