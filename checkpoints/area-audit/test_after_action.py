"""Private ActionReceipt extension. python -B -m unittest -v test_after_action

Compile only against an independently pinned, neutral slot JSON and candidate
digest. Use identity(area) plus edition, owner, route and stable ref. Pass the
resulting function a fresh observation callback as in test_immigration_receipt.
Call the returned cleanup on unmount. Never derive observed metadata from pins.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

import renewal
import test_immigration_receipt as passage
from test_offline_pairs import export
from test_reader_dependencies import require, unique


def identity(area):
    if area == 'Immigration':
        return passage.identity()
    require(area == 'Health', 'scope')
    return dict(area=area, sectionRole='vote-record-sources', id='house:119:1:151',
                measure='119hr2483', date='2025-06-04', question='On Passage', stage='House passage',
                clerk='https://clerk.house.gov/Votes/2025151',
                proposal='https://www.govinfo.gov/content/pkg/BILLS-119hr2483eh/html/BILLS-119hr2483eh.htm')


def evidence(area):
    m = identity(area)
    if area == 'Immigration':
        _, _, docs = passage.sources()[2]
        require(docs[3][2] == m['proposal'] and 'Roll 225 ' in docs[1][0], 'passage')
        return [
            ('House action · May 17, 2023',
             'The House passed H.R. 2494. Section 3 would require DHS to report publicly each year on prior-year deportations under this provision.',
             [docs[1], docs[3]]),
            ('Enacted duty · unverified',
             'Needed here — an enacted counterpart to §3 with its effective date. House passage alone cannot establish a reporting deadline.', []),
            ('Report and results · unverified',
             'A dated DHS report covering that provision and year would document reporting. No deportation count or policy impact is established here.', [])]
    pair = export(area)
    a, law = pair['action'], pair['caveat']
    p = renewal.packet()
    v = renewal.compare(p)
    require(a['event'] == m['id'] and a['date'] == m['date'] and pair['result'] == 'Passed'
            and p['later']['url'] == m['proposal'] and law['event'] == 'PL119-44'
            and law['date'] == '2025-12-01' and law['url'] == p['law']['url']
            and law['excerpt'] == p['law']['authorization']
            and v['annual_authorization_usd'] == 505579000
            and v['fiscal_years_inclusive']['119publ44'] == [2026, 2030], 'program')
    return [
        ('House passage · June 4, 2025',
         'The House passed H.R. 2483. The House print shows the proposed authorization.',
         [(a['locator'], '\n'.join(a['excerpt']), a['url']),
          ('House-engrossed §103(c)', p['later']['authorization'], m['proposal'])]),
        ('Enacted authorization · December 1, 2025',
         'Public Law 119-44 changed the overdose prevention authorization to $505,579,000 for each fiscal year 2026–2030. This section does not require payment.',
         [(law['event']+' · '+law['locator'], law['excerpt'], law['url'])]),
        ('FY2026 appropriation · unverified',
         'Needed here — an enacted FY2026 appropriation tied to PHSA §392A or an official allocation tracing that appropriation to the program. A broader account total cannot supply this figure.', []),
        ('Payments and services · unverified',
         'A dated outlay tied to a recipient would verify payment. Service delivery needs its own provider record for that program and period.', []),
        ('Outcomes · unverified',
         'A measured result needs a defined population, period and outcome. A payment alone cannot show an effect on overdoses.', [])]


def compile_slot(base, pin, raw):
    require(sha256(raw).hexdigest() == pin and re.fullmatch('[a-f0-9]{64}', base)
            and base not in ('0'*64, '4629a217df45ceef41074a6a007058fad14a6efcc07fc2e3f44716d0281bdcc5'), 'pins')
    m = json.loads(raw, object_pairs_hook=unique)
    fixed = identity(m['area'])
    require(set(m) == set(fixed)|{'edition','owner','route','ref'} and m['edition'] == base
            and m['owner'] in ('F000477','M001184') and all(m[k] == v for k,v in fixed.items())
            and all(re.fullmatch(r'[A-Za-z0-9_:/.-]{1,160}', m[k]) for k in ('route','ref')), 'slot')
    # Specialize the pinned native disclosure, retaining its DOM and navigation guards.
    require(sha256(Path(passage.__file__).read_bytes()).hexdigest() ==
            '690aa652082d25698b5c3729e4ba939b8f4fbf18c2abdec54acd838c8c8aca30', 'renderer')
    js = passage.JS.replace('bind2494','bindAfterAction').replace('hr2494','afteraction')
    start = js.index(" add(box,'summary'")
    end = js.index(' for(const [title,scope,docs]',start)
    js = js[:start]+""" add(box,'summary','What happened after the House vote?',control);
 add(box,'p','Shared sources only. These records do not establish an individual vote. Unverified means evidence is missing here.');
"""+js[end:]
    return js.replace('PAYLOAD',json.dumps([m,evidence(m['area'])]).replace('<','\\u003c'))


class Test(unittest.TestCase):
    def test_sources(self):
        from unittest.mock import patch
        for key,value in [('event','PL119-43'),('date','2025-06-04'),
                          ('url',identity('Health')['proposal']),
                          ('excerpt',renewal.packet()['later']['authorization'])]:
            pair = export('Health')
            pair['caveat'][key] = value
            with patch(__name__+'.export',return_value=pair), self.assertRaises(ValueError):
                evidence('Health')
        for area,n in [('Health',3),('Immigration',2)]:
            rows = evidence(area)
            self.assertEqual(sum(len(d) for _,_,d in rows),n)
            self.assertTrue(all(d or 'unverified' in title for title,_,d in rows))

    def test_phone(self):
        import subprocess, shutil
        from playwright.sync_api import sync_playwright
        from test_education_slots import PHONE
        ui = Path(__file__).resolve().parents[2]/'frontend'
        require(sha256((ui/'components/ActionReceipt.js').read_bytes()).hexdigest() ==
                'd6583ab953e2b758238fb7a9585aae00acd3cdffb8e5dae1d2c3af0d88468b23','native')
        render = PHONE.split('const proposal=')[0]+"""
const s=JSON.parse(fs.readFileSync(0,'utf8'));
const [congress,session,rollcall_number]=s.id.split(':').slice(1).map(Number);
const number=Number(s.measure.split('hr')[1]);
const row={canonical_action_id:s.id,chamber:'house',session,congress,rollcall_number,
 vote_date:s.date,question:s.question,measure_reference:{congress,type:'hr',number},
 source_url:s.clerk,source_basis:[{label:'Read proposal text',url:s.proposal}],action_label:'H.R. '+number};
console.log(renderToStaticMarkup(React.createElement(Old,{row,expanded:true})));
"""
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
            for area,width in [('Health',360),('Immigration',390),('Health',390),('Immigration',360)]:
                m = dict(identity(area),owner='F000477',edition=sha256(b'test').hexdigest(),
                         route='test/'+area,ref='row')
                raw = json.dumps(m).encode()
                js = compile_slot(m['edition'],sha256(raw).hexdigest(),raw)
                html = subprocess.check_output(['node','-e',render],cwd=ui,input=raw).decode()
                page = browser.new_page(viewport=dict(width=width,height=780),has_touch=True,offline=True)
                requests = []
                page.set_default_timeout(3000)
                page.on('request',lambda r:requests.append(r.url))
                page.set_content('<main>'+html+'</main>')
                before = page.locator('main').inner_html()
                page.evaluate("""m=>{
                  window.meta=m;
                  window.live=()=>{
                    const list=document.querySelector('main'),row=list.querySelector('article'),
                      section=row.querySelector('section:has(a)'),[clerk,proposal]=section.querySelectorAll('a');
                    return {meta,list,row,section,clerk,proposal}
                  };
                  window.mount=()=>("""+js+""")(live)
                }""",m)
                for key,val in dict(owner='M001184',stage='amendment',id='house:118:1:224',
                                    measure='118hr2493',route='other',ref='neighbor').items():
                    self.assertTrue(page.evaluate("""([k,v])=>{
                      const old=meta[k];meta[k]=v;const held=!mount();meta[k]=old;return held
                    }""",[key,val]))
                self.assertTrue(page.evaluate("()=>!!mount()&&!mount()"))
                page.get_by_text('What happened after the House vote?',exact=True).press('Enter')
                for title,scope,docs in evidence(area):
                    page.get_by_text(title,exact=True).tap()
                    self.assertTrue(page.get_by_text(scope,exact=True).is_visible())
                    for label,excerpt,url in docs:
                        button = page.get_by_text('Read offline · '+label,exact=True)
                        button.tap()
                        self.assertEqual(button.locator('../blockquote').text_content(),excerpt)
                        self.assertEqual(button.locator('../a').get_attribute('href'),url)
                    self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                page.evaluate("()=>live().proposal.href=meta.proposal.replaceAll('eh','ih')")
                self.assertEqual(page.locator('[data-afteraction]').count(),0)
                page.evaluate('()=>live().proposal.href=meta.proposal')
                self.assertEqual(before,page.locator('main').inner_html())
                self.assertFalse(requests)
                page.close()
            browser.close()
