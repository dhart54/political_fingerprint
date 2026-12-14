"""Private integration, no candidate or member records here.
python -B test_immigration_receipt.py BASE_SHA CAPTURE_SHA slot.json
Pin the raw JSON bytes separately per observed route. Supply the exact fields
of identity() plus edition (input candidate SHA), owner, route, ref (stable
neutral row token). Require both original source anchors in that same row.
An unobserved slot stays unbound. No DOM text or list-offset identities.
Use emitted bind2494(current) in the existing approved script only. current()
returns {meta,list,row,section,clerk,proposal} from actual active navigation
and renderer data, independently of capture. section is the existing source
container, clerk and proposal are original anchors. Return cleanup is called
before navigation/unmount. No CSP changes, preserve old links. Do not count
the embedded chamber context as member actions.
"""
import json, re, sys, unittest
from hashlib import sha256
from pathlib import Path
import test_immigration_trail as trail
from test_reader_dependencies import unique, require


def identity():
    return dict(area='Immigration',sectionRole='vote-record-sources',id='house:118:1:225',
                measure='118hr2494',date='2023-05-17',question='On Passage',stage='House passage',
                clerk='https://clerk.house.gov/Votes/2023225',
                proposal='https://www.govinfo.gov/content/pkg/BILLS-118hr2494eh/html/BILLS-118hr2494eh.htm')


def sources():
    require(sha256(Path(trail.__file__).read_bytes()).hexdigest()==
            '16509a78edd47e390e71b7df73d06f8b707e45e2a008408c78b50d81623981eb','trail')
    s=trail.snapshot()
    p=trail.source.packet()
    a,b,c=s['selected_questions']
    require(c['id']==identity()['id'] and c['clerk']==identity()['clerk']
            and p['eh']['url']==identity()['proposal'],'passage')
    def extract(label,record):
        return [label+' · Record PDF p. '+record['url'].split('#page=')[1],record['text'],record['url']]
    def section(n):
        return [f'House-engrossed print · §{n}',p['eh']['section'+str(n)],p['eh']['url']]
    def decision(row):
        number=int(row['id'][-3:])
        record=p if number==225 else p['edits'][number-223]
        wording=record['question']['text']
        if number==225:
            phrase='The question is on passage of the bill.'
        else:
            phrase=f'vote on amendment No. {number-222}, printed in part A of House Report 118–59'
        require(phrase in wording and wording.endswith(f'[Roll No. {number}]'),'recorded identity')
        start=row['recorded_question'].split('#page=')[1]
        stop=row['decision']['url'].split('#page=')[1]
        pages='p. '+start if start==stop else 'pp. '+start+'–'+stop
        return [f'Roll {number} · Recorded result · Record PDF {pages}',
                phrase+f' … [Roll No. {number}] … '+row['decision']['text'],row['recorded_question']]
    return [
        ['Roll 223 · Reporting amendment',
         'Amendment 1 was adopted. The annual public report would count prior-year deportations under this provision only.',
         [extract('Amendment 1 as offered',a['offer']),decision(a),section(3)]],
        ['Roll 224 · Proposed wording change',
         'Amendment 2 was rejected. Section 2 retained specified admissions alongside convictions. Numbered base lines 12–14 are unavailable here.',
         [extract('Amendment 2 as offered',b['offer']),decision(b),extract('Starting substitute §2',p['start']),section(2)]],
        ['Roll 225 · House passage',
         'The House passed the amended bill. Section 2 covers deportability. Section 3 adds reporting.',
         [extract('Return of the amended substitute',p['reported']),decision(c),section(2),section(3)]]]


def compile_slot(base,pin,raw):
    require(sha256(raw).hexdigest()==pin and re.fullmatch('[a-f0-9]{64}',base)
            and base not in ('0'*64,'4629a217df45ceef41074a6a007058fad14a6efcc07fc2e3f44716d0281bdcc5'),'pins')
    m=json.loads(raw,object_pairs_hook=unique)
    require(set(m)==set(identity())|{'edition','owner','route','ref'} and m['edition']==base
            and m['owner'] in ('F000477','M001184') and all(m[k]==v for k,v in identity().items())
            and all(re.fullmatch(r'[A-Za-z0-9_:/.-]{1,160}',m[k]) for k in ('route','ref')),'slot')
    return JS.replace('PAYLOAD',json.dumps([m,sources()]).replace('<','\\u003c'))


JS=r"""function bind2494(current){
 const [expected,items]=PAYLOAD;
 const {list,row,section,clerk,proposal}=current();
 const box=document.createElement('details');
 box.dataset.hr2494='local';
 function valid(){
   const c=current(),m=c.meta;
   return m&&Object.keys(m).length===Object.keys(expected).length&&
     Object.keys(expected).every(k=>Object.hasOwn(m,k)&&m[k]===expected[k])&&
     c.list===list&&c.row===row&&c.section===section&&c.clerk===clerk&&c.proposal===proposal&&
     list.isConnected&&list.contains(row)&&row.contains(section)&&
     (!row.hasAttribute('data-canonical-action-id')||row.dataset.canonicalActionId===expected.id)&&
     !section.closest('[hidden],[inert],[aria-hidden=true],a,button,summary')&&
     [clerk,proposal].every((a,i)=>a?.matches('a[href]')&&section.contains(a)&&
       a.getAttribute('href')===(i?expected.proposal:expected.clerk))&&
     [...list.querySelectorAll('a[href]')].filter(a=>!a.closest('[data-hr2494]')&&
       a.getAttribute('href')===expected.clerk).length===1&&
     [...section.querySelectorAll('a[href]')].filter(a=>!a.closest('[data-hr2494]')&&
       a.getAttribute('href')===expected.proposal).length===1&&
     [...list.querySelectorAll('[data-hr2494]')].every(n=>n===box)&&
     (!box.isConnected||box.parentElement===section);
 }
 if(!valid())return null;
 function add(host,tag,text,cls=''){
   const el=document.createElement(tag);el.textContent=text;el.className=cls;host.append(el);return el;
 }
 const control='py-3 cursor-pointer font-semibold';
 box.className='mt-3 min-w-0 text-sm leading-6 text-stone-700';
 add(box,'summary','Trace H.R. 2494 offline',control);
 add(box,'p','May 17, 2023 · Chamber decisions only. These sources establish no individual vote, enactment, removal or delivery of a report.');
 for(const [title,scope,docs] of items){
   const step=add(box,'details','');
   step.name='hr2494-stage';
   add(step,'summary',title,control);add(step,'p',scope);
   for(const [label,text,url] of docs){
     const source=add(step,'details','');
     add(source,'summary','Read offline · '+label,control);
     add(source,'blockquote',text,'mx-0 my-2');
     const a=add(source,'a','Open original online','source-link');
     a.href=url;a.target='_blank';a.rel='noopener noreferrer';
   }
 }
 const clean=()=>{observer.disconnect();box.remove()};
 function guard(){try{if(valid())return true}catch{}clean();return false}
 const observer=new MutationObserver(guard);
 section.append(box);
 observer.observe(document.documentElement,{attributes:true,childList:true,subtree:true});
 box.addEventListener('click',e=>{if(!guard())e.preventDefault()},true);
 return clean;
}"""


def fixture():
    m=dict(identity(),owner='F000477',edition=sha256(b'native test').hexdigest(),route='test/immigration',ref='row225')
    raw=json.dumps(m).encode()
    return m,compile_slot(m['edition'],sha256(raw).hexdigest(),raw)


class Test(unittest.TestCase):
    def test_identity(self):
        m,_=fixture()
        for patch in (dict(id='house:118:1:224'),dict(area='Health'),dict(stage='amendment'),
                      dict(sectionRole='member-actions'),dict(proposal=m['proposal'].replace('eh','ih'))):
            raw=json.dumps(dict(m,**patch)).encode()
            with self.assertRaises(ValueError): compile_slot(m['edition'],sha256(raw).hexdigest(),raw)

    def test_phone(self):
        import subprocess, shutil
        from playwright.sync_api import sync_playwright
        from test_education_slots import PHONE
        m,js=fixture()
        ui=Path(__file__).resolve().parents[2]/'frontend'
        require(sha256((ui/'components/ActionReceipt.js').read_bytes()).hexdigest()==
                'd6583ab953e2b758238fb7a9585aae00acd3cdffb8e5dae1d2c3af0d88468b23','native')
        render=PHONE.split('const proposal=')[0]+"""
const s=JSON.parse(fs.readFileSync(0,'utf8'));
const row={canonical_action_id:s.id,chamber:'house',session:1,congress:118,rollcall_number:225,
 vote_date:s.date,question:s.question,measure_reference:{congress:118,type:'hr',number:2494},
 source_url:s.clerk,source_basis:[{label:'Read proposal text',url:s.proposal}],action_label:'H.R. 2494 · Roll 225'};
console.log(renderToStaticMarkup(React.createElement(Old,{row,expanded:true})));
"""
        html=subprocess.check_output(['node','-e',render],cwd=ui,input=json.dumps(m).encode()).decode()
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
            for width in (360,390):
                page=browser.new_page(viewport=dict(width=width,height=780),has_touch=True,offline=True)
                requests=[]
                page.on('request',lambda r:requests.append(r.url))
                page.set_content('<main>'+html+'</main>')
                before=page.locator('main').inner_html()
                page.evaluate("""m=>{
                  window.meta=m;
                  window.live=()=>{
                    const list=document.querySelector('main'),row=list.querySelector('article'),
                      section=row.querySelector('section:has(a)'),[clerk,proposal]=section.querySelectorAll('a');
                    return {meta,list,row,section,clerk,proposal}
                  };
                  window.mount=()=>("""+js+""")(live)
                }""",m)
                for key in ('route','owner','ref','edition','sectionRole'):
                    self.assertTrue(page.evaluate("k=>{const v=meta[k];meta[k]='other';const ok=!mount();meta[k]=v;return ok}",key))
                self.assertTrue(page.evaluate("""()=>{
                    let a=live().proposal,v=a.href;
                    a.href=v.replaceAll('2494eh','2494ih');const held=!mount();a.href=v;
                    return held;
                }"""))
                self.assertTrue(page.evaluate("()=>{window.drop=mount();return !!drop&&!mount()}"))
                page.get_by_text('Trace H.R. 2494 offline',exact=True).tap()
                for title,scope,docs in sources():
                    page.get_by_text(title,exact=True).tap()
                    self.assertTrue(page.get_by_text(scope,exact=True).is_visible())
                    active=page.locator('[data-hr2494] > details[open]')
                    for label,excerpt,url in docs:
                        button=active.get_by_text('Read offline · '+label,exact=True)
                        button.tap()
                        self.assertEqual(button.locator('../blockquote').text_content(),excerpt)
                        self.assertEqual(button.locator('../a').get_attribute('href'),url)
                        self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                        button.tap()
                page.evaluate("()=>live().clerk.href='https://clerk.house.gov/Votes/2023224'")
                self.assertEqual(page.locator('[data-hr2494]').count(),0)
                page.evaluate("()=>live().clerk.href=meta.clerk")
                self.assertEqual(before,page.locator('main').inner_html())
                self.assertFalse(requests)
                page.close()
            browser.close()


if __name__=='__main__':
    require(len(sys.argv)==4,'candidate digest, capture digest, slot JSON')
    print(compile_slot(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes()))
