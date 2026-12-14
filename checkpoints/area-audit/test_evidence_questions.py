"""Optional private extension, no viewer bytes. Python 3.11+ in area-audit.
python -B test_evidence_questions.py ACTUAL_SHA MANIFEST_SHA slots.json
Verify the base separately. Raw pinned JSON array, one entry per approved
route, fields from slot(owner,area,route,pane,ref,intro). route/pane/ref
are observed stable route, issue evidence pane and vote-row IDs. intro is
null for unavailable, otherwise independently authorized exact IH measure
key. Verify that no equivalent initiative card is already present.
Do not infer a grant from the supplied key or reconstruct a missing role.

After mounting existing disclosures, finder and jump, use the generated
bindEvidenceQuestions(read) inside the existing authorized script. read()
returns {meta,root,pane,host,record,list,row,clerk,proposal,action}.
meta is the independent active renderer tuple matching slot(), including
the actual base SHA, source stage, section and approved role key. root is
the single active owner/issue; pane its evidence container; host a dedicated
empty mount in pane outside Vote record, other source cards and controls.
record is Vote record details containing list. Use the original row wrapper,
primary Clerk and proposal anchors, and exact mounted action details from
the trusted local disclosure renderer. Never read marks or derive metadata
from pins, label text or offsets. Return cleanup before render/navigation.
For the captured native structure pass native=True to slot and include
its layout in observed meta. Immigration requires row=li, record=details
scoped to #vote-record, action=direct details[data-slot=action]
in the captured Roll 23 panel. Finder action citation is null here.
Foushee Health requires one existing IH anchor in #overview-evidence.
No mode discovery or fallback. Legacy slots retain their previous contract.
Never change CSP, history, or existing URLs.
"""
from hashlib import sha256
from pathlib import Path
import json
import re
import shutil
import subprocess
import sys
import unittest

import test_standalone_review as review
from test_offline_pairs import export
from test_reader_dependencies import require, unique

BASE='756b2ea30027f7cd78651ebc3b608f80f62341199862263c3817599da99363fa'
F,M=review.prior.F,review.prior.M
# Reviewed public print paraphrases. No introduced text is passed off as a
# verbatim archive. A valid sponsor/section hash pair remains mandatory.
IH={
 '119hr8683':(2,'2026-05-07','The proposal would allow related employment training for up to 24 months, or up to 48 months for qualifying STEM training. It would direct DHS to include nursing under the STEM provision.'),
 '118hr4726':(1,'2023-07-19','Beginning at enactment, the proposal would eliminate specified CDC and DHS COVID-19 vaccination requirements and federal funding for their administration in the covered visa, entry, adjustment and naturalization cases.')}


def slot(owner,area,route,pane,ref,intro=None,*,native=False):
    require(owner in (F,M) and area in ('Immigration','Health'),'scope')
    require(all(type(k)==str and re.fullmatch('[a-zA-Z0-9_./:-]{1,160}',k)
                for k in (route,pane,ref)),'stable IDs')
    health=area=='Health'
    mode={}
    if native:
        if health:
            require(intro==('119hr7733' if owner==F else None),'overview scope')
            mode['layout']='overview-ih' if owner==F else 'health-unavailable'
        else:
            mode['layout']='roll23'
    return dict(**mode,edition=BASE,owner=owner,area=area,route=route,pane=pane,ref=ref,
                section='vote-record-sources',id='house:119:1:151' if health else 'house:119:1:23',
                measure='119hr2483' if health else '119s5',version='EH' if health else 'ES',
                date='2025-06-04' if health else '2025-01-22',question='On Passage',intro=intro)


def role(owner,area,key):
    if key is None:
        return dict(text='No verified primary proposal is available in this selection. Other activity is unknown.',links=[])
    if area=='Health':
        import test_initiative_reader as old
        require(owner==F and key==old.gate.INTRO,'unverified Health role')
        bill,day,scope,_,_,_,url=old.sponsor(owner,key)
        return dict(text=f'{bill} · {day} · Primary sponsor at introduction. {scope} '
                    'An introduction alone does not show passage or delivery.',
                    links=[['Introduction · official print online',url]])
    require(area=='Immigration' and key in IH,'wrong role scope')
    session,day,text=IH[key]
    identity=dict(issue=area,key=key,session=session,day=day,version='IH')
    a,c=review.urls(key)
    receipt=dict(sponsor=dict(identity,owner=owner,role='primary sponsor',source=a),
                 clause=dict(identity,locator=review.LOCATOR,source=c,paraphrase=text))
    sponsor,clause=review.admit(owner,receipt,review.PINS)
    return dict(text=f"H.R. {key[5:]} · {key[:3]}th Congress · {day} · Primary sponsor at introduction. "
                +clause['paraphrase']+' This proposal does not establish enactment, implementation or a vote.',
                links=[['Sponsor · GovInfo online',sponsor['source']],
                       ['Introduced text · §1(a)–(c) online',clause['source']]])


def compile_routes(base,pin,raw):
    require(base==BASE and sha256(raw).hexdigest()==pin,'edition or capture')
    require(sha256(Path(review.__file__).read_bytes()).hexdigest()==
            '9148213228805f0bb9b6274242e2a2d4442ec4c956c447c3dc34f167d81fadc3','role verifier')
    entries=json.loads(raw,object_pairs_hook=unique)
    require(type(entries)==list and 1<=len(entries)<=4,'slots')
    bundles=[]
    seen=set()
    routes=set()
    for m in entries:
        owner,area=m['owner'],m['area']
        require(m==slot(owner,area,m['route'],m['pane'],m['ref'],m['intro'],native='layout' in m) and
                (owner,area) not in seen and m['route'] not in routes,'duplicate or wrong slot')
        seen.add((owner,area))
        routes.add(m['route'])
        pair=export(area)
        action=pair['action']
        require((action['event'],action['date'],action['access'],pair['question'],pair['result'])==
                (m['id'],m['date'],'offline',m['question'],'Passed'),'wrong action')
        package='BILLS-'+m['measure']+m['version'].lower()
        proposal=f'https://www.govinfo.gov/content/pkg/{package}/html/{package}.htm'
        if area=='Immigration':
            require(pair['caveat']['url']==proposal,'wrong Senate print')
        bundles.append(dict(meta=m,role=role(owner,area,m['intro']),lines=action['excerpt'],
                     caveat=pair['caveat']['excerpt'] if m.get('layout')=='roll23' else None,
                     url=action['url'],proposal=proposal,clerk='https://clerk.house.gov/Votes/2025'+m['id'].split(':')[-1],
                     bill=pair['measure'],count=6 if area=='Health' else 7))
    return JS.replace('PAYLOAD',json.dumps(bundles).replace('<','\\u003c'))


JS=r"""function bindEvidenceQuestions(read){
 const slots=PAYLOAD;
 const same=(a,b)=>a&&Object.keys(a).length===Object.keys(b).length&&
   Object.keys(b).every(k=>Object.hasOwn(a,k)&&a[k]===b[k]);
 let start;
 try{start=read()}catch{return null}
 const s=slots.find(x=>same(start?.meta,x.meta));
 if(!s)return null;
 const {root,pane,host,record,list,row,clerk,proposal,action}=start;
 const refs={root,pane,host,record,list,row,clerk,proposal,action};
 const exact=(a,url)=>a?.matches('a[href]')&&a.href===url&&a.getAttribute('href')===url;
 const title=action?.querySelector(':scope > summary');
 const group=document.createElement('section');
 group.dataset.evidenceQuestions='';
 group.setAttribute('aria-label','Proposal and House evidence');
 const primary='a[data-amendment-anchor="Clerk"]';
 const avoid='[hidden],[inert],[aria-hidden=true]';
 const roll=s.meta.layout==='roll23',jump=s.meta.layout==='overview-ih';
 const single=(n,selector)=>{
   const found=n?.querySelectorAll(selector);return found?.length===1?found[0]:null;
 };
 const panel=single(root,'#pf-root-local-roll23-excerpts');
 const caveat=single(panel,'details[data-slot="caveat"]');
 const overview=single(root,'#overview-evidence');
 const ih=jump&&s.role.links[0][1];
 const original=jump&&single(overview,'a[href="'+ih+'"]');
 function quoted(d,url,lines){
   const q=single(d,'blockquote');
   if(!q||q.getAttribute('cite')!==url||q.closest(avoid)||!single(d,':scope > summary'))return false;
   const children=[...q.children];
   if(!children.length)return q.textContent===lines.join('\n');
   return children.length===lines.length&&children.every((p,i)=>p.matches('p')&&
     !p.children.length&&!p.closest(avoid)&&p.textContent===lines[i])&&
     [...q.childNodes].every(n=>n.nodeType===1||!n.textContent.trim());
 }
 function sources(){
   if(jump&&(!original||host.contains(original)||record.contains(original)||!exact(original,ih)||original.closest(avoid)||!original.isConnected||
      single(root,'#overview-evidence')!==overview||single(root,'a[href="'+ih+'"]')!==original||
      [...root.querySelectorAll('a')].filter(a=>a.href===ih).length!==1))return false;
   if(!quoted(action,s.url,s.lines))return false;
   if(!roll)return action.matches('details[data-local-dependency="action"]')&&
      row.querySelectorAll('[data-local-dependency="action"]').length===1&&
      action.querySelectorAll('a').length===1&&exact(action.querySelector(':scope > a.source-link'),s.url);
   const vote=single(root,'#vote-record');
   return vote&&vote.contains(row)&&(record.contains(vote)||vote.contains(record))&&single(vote,'li[data-amendment-model="202523"]')===row&&
     !clerk.closest('details[data-slot]')&&!proposal.closest('details[data-slot]')&&
     panel&&single(root,'#pf-root-local-roll23-excerpts')===panel&&panel.parentElement===row&&
     panel.dataset.owner===s.meta.owner&&!panel.querySelector('a')&&
     !row.querySelector('[data-local-dependency]')&&row.querySelectorAll('a').length===2&&
     single(row,'details[data-slot="action"]')===action&&single(row,'details[data-slot="caveat"]')===caveat&&
     panel.querySelectorAll('details').length===2&&[action,caveat].every(d=>d&&d.parentElement===panel&&
      d.dataset.event===s.meta.id&&d.dataset.date===s.meta.date&&!d.closest(avoid)&&
      (!d.hasAttribute('data-owner')||d.dataset.owner===s.meta.owner))&&
     quoted(caveat,s.proposal,s.caveat);
 }
 function valid(){
  try{
   const r=read();
   if(!same(r.meta,s.meta)||!Object.keys(refs).every(k=>refs[k] instanceof HTMLElement&&
      r[k]===refs[k]&&refs[k].isConnected&&root.contains(refs[k])&&!refs[k].closest(avoid)))return false;
   if(!sources())return false;
   return pane.contains(host)&&!record.contains(host)&&!host.closest('button,a,summary')&&
    record.matches('details')&&record.contains(list)&&list.contains(row)&&row.contains(clerk)&&
    row.contains(proposal)&&row.contains(action)&&
    title&&action.querySelector(':scope > summary')===title&&
    exact(clerk,s.clerk)&&clerk.matches(primary)&&exact(proposal,s.proposal)&&
    ![clerk,proposal].some(n=>n.closest('[data-local-dependency],[data-afteraction],[data-hr2494]'))&&
    row.querySelectorAll(primary).length===1&&list.querySelectorAll(primary).length===s.count&&
    [...list.querySelectorAll(primary)].filter(a=>a.href===s.clerk).length===1&&
    (!row.dataset.canonicalActionId||row.dataset.canonicalActionId===s.meta.id)&&

    [...root.querySelectorAll('[data-evidence-questions]')].every(n=>n===group)&&
    (jump||s.role.links.every(([,url])=>![...root.querySelectorAll('a')].some(a=>!group.contains(a)&&a.href===url)));
  }catch{return false}
 }
 if(!valid()||host.childNodes.length)return null;
 function add(parent,tag,text){
   const n=document.createElement(tag);n.textContent=text;parent.append(n);
   if(tag==='button')n.type='button';
   if(tag!=='p'&&tag!=='details')n.className='source-link py-3';
   return n;
 }
 const first=add(group,'details',''),second=add(group,'details','');
 add(first,'summary','What they proposed');
 const focusIH=jump&&add(first,'button','Go to the existing H.R. 7733 introduction source');
 if(!jump)add(first,'p',s.role.text);
 for(const [label,url] of jump?[]:s.role.links){
   const a=add(add(first,'p',''),'a',label);a.href=url;a.target='_blank';a.rel='noopener noreferrer';
 }
 add(second,'summary','What came before the House');
 add(second,'p',s.bill+' · '+s.meta.date+' · House passage. The chamber result cannot establish a member’s position or subsequent implementation.');
 const roleHTML=first.cloneNode(true);
 const open=add(second,'button','Open '+s.bill+' House result offline');
 const back=add(action,'button','Back to the two questions');
 back.hidden=true;
 const ihBack=jump&&add(original.parentElement,'button','Back to proposal question');
 if(jump){ihBack.hidden=true;original.after(ihBack)}
 let active=true,opened=null,trigger=null;
 function drop(){
   active=false;observer.disconnect();action.removeEventListener('keydown',esc);group.remove();back.remove();
   if(jump){original.removeEventListener('keydown',esc);ihBack.remove()}
 }
 function guard(){
   if(active&&valid()&&group.parentElement===host&&back.parentElement===action&&
      (!jump||original.nextElementSibling===ihBack)&&first.childNodes.length===roleHTML.childNodes.length&&
      [...first.childNodes].every((n,i)=>n.isEqualNode(roleHTML.childNodes[i])))return true;
   drop();return false;
 }
 function show(n){n.focus({preventScroll:true});n.scrollIntoView({block:'center',behavior:'instant'})}
 function restore(){
   if(!guard()||!opened)return;
   for(const d of opened)d.open=false;
   opened=null;back.hidden=true;if(jump)ihBack.hidden=true;
   for(let n=trigger.parentElement;n&&n!==root;n=n.parentElement)if(n.matches('details'))n.open=true;
   show(trigger);trigger=null;
 }
 function esc(e){if(opened&&e.key==='Escape'){e.preventDefault();restore()}}
 group.addEventListener('click',e=>{if(!guard()){e.preventDefault();e.stopImmediatePropagation()}},true);
 back.onclick=restore;
 action.addEventListener('keydown',esc);
 if(jump){
   ihBack.onclick=restore;ihBack.onkeydown=esc;
   original.addEventListener('keydown',esc);
   focusIH.onclick=()=>go(original,focusIH,ihBack);
 }
 open.onclick=()=>go(title,open,back);
 function go(target,button,returnButton){
   if(!guard())return;
   if(opened)restore();
   const chain=[];
   for(let n=target;n&&n!==root;n=n.parentElement)if(n.matches('details')&&!n.open)chain.push(n);
   if(chain.some(n=>n.name&&[...document.querySelectorAll('details[open]')].some(x=>x.name===n.name)))return;
   opened=opened||new Set();
   for(const d of chain.reverse()){opened.add(d);d.open=true}
   trigger=button;returnButton.hidden=false;show(target);
 };
 host.append(group);
 const observer=new MutationObserver(guard);
 observer.observe(document.documentElement,{subtree:true,childList:true,attributes:true,characterData:true});
 return drop;
}"""


def compiled(entries):
    raw=json.dumps(entries).encode()
    return compile_routes(BASE,sha256(raw).hexdigest(),raw)


def controls(native=False):
    for area in ('Immigration','Health'):
        for owner in (F,M):
            key=('119hr8683' if owner==F else '118hr4726') if area=='Immigration' else ('119hr7733' if owner==F else None)
            yield slot(owner,area,area+'-'+owner,'review','detail' if area=='Health' else 'r1',key,native=native)


class Test(unittest.TestCase):
    def test_contract(self):
        rows=list(controls())
        compiled(rows)
        m=rows[0]
        for edit in (dict(owner=M),dict(version='ENR'),dict(id='house:119:1:24'),dict(area='Health'),
                     dict(intro='118hr8683'),dict(edition='0'*64),dict(section='committee'),dict(extra=True)):
            with self.assertRaises(ValueError):
                compiled([dict(m,**edit)])
        with self.assertRaises(ValueError): compiled([m,m])
        with self.assertRaises(ValueError): compiled([dict(rows[-1],intro='119hr7733')])
        self.assertIn('Other activity is unknown',compiled([dict(m,intro=None)]))

        native=list(controls(True))
        for m in native:
            with self.assertRaises(ValueError):compiled([dict(m,layout='unknown')])
        with self.assertRaises(ValueError):compiled([dict(native[2],intro=None)])

    def test_native(self):
        self.exercise(False)

    def test_captured_modes(self):
        self.exercise(True)

    def exercise(self,native):
        import test_vote_finder as f
        import test_six_disclosures as old
        import test_health_jump as jump
        from playwright.sync_api import sync_playwright
        ui=Path(__file__).resolve().parents[2]/'frontend'
        require(sha256((ui/'components/ActionReceipt.js').read_bytes()).hexdigest()==
                'd6583ab953e2b758238fb7a9585aae00acd3cdffb8e5dae1d2c3af0d88468b23','native')
        render=f.PHONE.split('const hash=')[0].replace('source_url:r.clerk',
            "vote_date:r.id==='house:119:1:23'?'2025-01-22':undefined,source_url:r.clerk")+"console.log(rows.map(render).join(''));"
        bind=compiled(list(controls(native)))
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
            for meta in controls(native):
                area,owner=meta['area'],meta['owner']
                data,links,m,module=f.issue_sample(area,owner)
                data['edition']=links['edition']=m['edition']=BASE
                rows=data['rows']
                meta['ref']=rows[1]['ref']
                if area=='Health':
                    # The existing renewal jump requires its own independently pinned scope.
                    for obj in (data,links):obj['rows'][0]['id']=jump.origin()['earlier']
                    rows[0].update(measure='118hr4531',kind='passage',clerk='https://clerk.house.gov/Votes/2023715')
                if meta.get('layout')=='roll23':
                    links['rows'][1]['action']=None
                finder=f.compile_test(data,links)
                slots=[dict(ref=r['ref'],proposal=l['other'][0]) for r,l in zip(rows,links['rows']) if l['other']]
                args=dict(rows=rows,data=dict(slots=slots),oldRows=[])
                html=subprocess.check_output(['node','-e',render],cwd=ui,input=json.dumps(args).encode()).decode()
                raw=json.dumps(m).encode()
                attach=module.compile_slot(BASE,sha256(raw).hexdigest(),raw)
                jmeta=None
                renewal='()=>null'
                if area=='Health' and owner==F:
                    jmeta=dict(m,episode='renewal',summary='programs')
                    jmeta.update(jump.origin())
                    raw=json.dumps(jmeta).encode()
                    renewal=jump.compile_jump(BASE,sha256(raw).hexdigest(),raw)
                context=dict(candidate=meta['id'],area=area,owner=owner,route=m['route'])
                pair=export(area)
                docs=[]
                for k in ('action','caveat'):
                    d=pair[k]
                    lines=d['excerpt']
                    docs.append(dict(d,slot=k,label=d['stage'],lines=lines if isinstance(lines,list) else [lines]))
                legacy=dict(house=links['rows'][1]['other'][0],clerk=rows[1]['clerk'],docs=docs)
                archive=old.JS.replace('__ROUTES__',json.dumps([context])).replace('__SOURCES__',json.dumps({area:legacy}))
                for width in (360,390):
                    page=browser.new_page(viewport=dict(width=width,height=780),offline=True,has_touch=True)
                    page.set_default_timeout(3000)
                    requests=[]
                    page.on('request',lambda r:requests.append(r.url))
                    episode='<section><h3>'+jump.origin()['heading']+'</h3><div></div></section>' if jmeta else ''
                    overview=''
                    if native and jmeta:
                        ih=role(owner,area,meta['intro'])['links'][0][1]
                        overview='<details id="overview-evidence"><summary>Sources</summary><a href="'+ih+'">Original IH</a></details>'
                    page.set_content('<main><section id="pane"><div></div></section>'+episode+overview+
                        '<details id="vote-record"><summary>Vote record</summary><aside></aside><div>'+html+'</div></details></main>')
                    page.evaluate("""({meta,rows,m,jmeta,context,docs})=>{
                      const root=document.querySelector('main'),pane=root.firstElementChild,host=pane.firstElementChild,
                        record=root.lastElementChild,list=record.lastElementChild;
                      if(meta.layout==='roll23'){
                        const item=document.createElement('li'),n=list.children[1];
                        n.replaceWith(item);item.append(n);item.dataset.amendmentModel='202523';
                      }
                      const obs=rows.map((r,i)=>{
                        const node=list.children[i],clerkAnchor=node.querySelector('a');
                        clerkAnchor.dataset.amendmentAnchor='Clerk';
                        return {...r,node,clerkAnchor}
                      });
                      const parts=r=>({list,row:r.node,clerk:r.clerkAnchor,section:r.clerkAnchor.closest('section'),
                        proposal:r.clerkAnchor.closest('section').querySelectorAll('a')[1]});
                      const ext=parts(obs.find(r=>r.id===m.id)),r=obs.find(r=>r.id===meta.id);
                      const {row,clerk,proposal,section}=parts(r);
                      let action;
                      if(meta.layout==='roll23'){
                        const panel=document.createElement('section');
                        panel.id='pf-root-local-roll23-excerpts';panel.dataset.owner=meta.owner;row.append(panel);
                        for(const d of docs){
                          const el=document.createElement('details'),q=document.createElement('blockquote');
                          Object.assign(el.dataset,{slot:d.slot,event:d.event,date:d.date});
                          el.append(document.createElement('summary'),q);
                          el.firstChild.textContent=d.stage;q.cite=d.url;
                          for(const line of d.lines){const p=document.createElement('p');p.textContent=line;q.append(p)}
                          panel.append(el);if(d.slot==='action')action=el;
                        }
                      }else{
                        if(!("""+archive+""")(section,context))throw Error('archive');
                        action=section.querySelector('[data-local-dependency="action"]');
                        Object.assign(r,{archiveBox:section,archivePanel:action,archiveAnchor:action.querySelector('a')});
                      }
                      if(!("""+attach+""")(()=>({...ext,meta:m})))throw Error('attachment');
                      obs.forEach(t=>t.otherAnchors=[...t.node.querySelectorAll('a')].filter(a=>a!==t.clerkAnchor&&a!==t.archiveAnchor));
                    """+finder+"""
                      if(!mountVoteFinder(record.querySelector('aside'),list,()=>meta,obs))throw Error('finder');
                      if(jmeta){
                        const source=pane.nextElementSibling,heading=source.firstElementChild,panel=row.querySelector('[data-afteraction]');
                        if(!("""+renewal+""")(()=>({meta:jmeta,root,source,heading,host:source.lastElementChild,record,
                          list,row,clerk,proposal,panel,matches:[source]})))throw Error('jump');
                      }
                      window.c={meta,root,pane,host,record,list,row,clerk,proposal,action};
                      window.mount=()=>("""+bind+""")(()=>c)
                    }""",dict(meta=meta,rows=rows,m=m,jmeta=jmeta,context=context,docs=docs))
                    before=page.evaluate('[history.length,location.href,[...document.links].map(a=>a.href)]')
                    self.assertTrue(page.evaluate("""()=>{
                      for(const k of ['area','owner','pane','route','edition','ref','version','intro']){
                        const v=c.meta[k];c.meta[k]='other';if(mount())return false;c.meta[k]=v
                      }
                      const v=c.proposal;c.proposal=c.clerk;if(mount())return false;c.proposal=v;
                      if(c.meta.layout==='roll23'){
                        const b=c.action.parentElement,d=b.lastElementChild,q=d.querySelector('blockquote');
                        const fail=(e,k,v)=>{const old=e[k];e[k]=v;const bad=mount();e[k]=old;return !bad};
                        if(!fail(b.dataset,'owner','peer')||!fail(d.dataset,'date','2025-01-23')||
                          !fail(c.action.dataset,'event','house:119:1:24')||!fail(q,'cite',q.cite.replaceAll('s5es','s5enr'))||
                          !fail(q.firstChild,'textContent','changed'))return false;
                        const dup=b.cloneNode(true);b.after(dup);if(mount())return false;dup.remove();
                        b.remove();if(mount())return false;c.row.append(b);
                      }
                      if(c.meta.layout==='overview-ih'){
                        const a=document.querySelector('#overview-evidence a'),p=a.parentElement;
                        const dup=a.cloneNode();a.after(dup);if(mount())return false;dup.remove();
                        a.remove();if(mount())return false;p.append(a);
                        const url=a.href;a.href=url.replaceAll('7733ih','7733eh');if(mount())return false;a.href=url;
                      }
                      window.dispose=mount();return !!dispose&&!mount()
                    }"""))
                    first=page.get_by_text('What they proposed',exact=True)
                    first.tap()
                    if native and jmeta:
                        ihGo=page.get_by_role('button',name='Go to the existing H.R. 7733 introduction source')
                        ihGo.press('Enter')
                        self.assertTrue(page.evaluate("document.activeElement===document.querySelector('#overview-evidence a')"))
                        page.keyboard.press('Escape')
                        self.assertTrue(ihGo.evaluate("e=>document.activeElement===e"))
                        ihGo.tap()
                        page.get_by_text('Back to proposal question',exact=True).tap()
                        self.assertFalse(page.evaluate("document.querySelector('#overview-evidence').open"))
                        self.assertEqual(page.locator('#pane a').count(),0)
                    else:
                        self.assertTrue(page.get_by_text(role(owner,area,meta['intro'])['text'],exact=True).is_visible())
                        self.assertEqual(page.locator('#pane a').count(),len(role(owner,area,meta['intro'])['links']))
                    page.get_by_text('What came before the House',exact=True).press('Enter')
                    go=page.get_by_role('button',name='Open '+pair['measure']+' House result offline')
                    go.tap()
                    self.assertTrue(page.evaluate('c.record.open&&c.action.open&&document.activeElement===c.action.firstElementChild'))
                    page.get_by_text('Back to the two questions',exact=True).tap()
                    self.assertTrue(page.evaluate('!c.record.open&&!c.action.open&&document.activeElement.closest("#pane")!==null'))
                    page.get_by_text('Vote record',exact=True).tap()
                    field=page.get_by_role('searchbox')
                    field.fill(pair['measure'])
                    field.press('Enter')
                    go.press('Enter')
                    page.keyboard.press('Escape')
                    self.assertTrue(page.evaluate('c.record.open&&!c.action.open&&document.documentElement.scrollWidth<=innerWidth'))
                    self.assertEqual(field.input_value(),pair['measure'])
                    self.assertTrue(page.get_by_text('1 match in this list.',exact=True).is_visible())
                    if jmeta:
                        page.get_by_text('Open H.R. 2483 · After the House vote (offline)',exact=True).tap()
                        page.get_by_text('Back to the renewal question',exact=True).tap()
                    page.evaluate('dispose()')
                    self.assertTrue(page.evaluate('''()=>{
                      if(!mount())return false;
                      const v=c.meta.route;c.meta.route='stale';
                      c.host.querySelector('summary').click();c.meta.route=v;
                      return !c.host.childNodes.length;
                    }'''))
                    self.assertEqual(before,page.evaluate('[history.length,location.href,[...document.links].map(a=>a.href)]'))
                    self.assertTrue(page.evaluate("""()=>{if(!mount())return false;
                      c.action.querySelector('blockquote p').textContent='altered';return true}"""))
                    self.assertEqual(first.count(),0)
                    self.assertFalse(requests)
                    page.close()
            browser.close()


if __name__=='__main__':
    print(compile_routes(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes()))
