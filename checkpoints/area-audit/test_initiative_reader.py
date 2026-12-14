"""Isolated, offline native disclosures. From checkpoints/area-audit:
python -B test_initiative_reader.py F000477    # or M001184, HTML on stdout
python -B -m unittest test_initiative_reader  # Playwright with Chromium
No viewer, profile, ballot or network inputs. The shared docket is separate.
"""
from html import escape
import json
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch

import test_review_boundary as gate

inv = gate.b.inv
F, M = gate.pair.health.F, gate.pair.health.M
NAMES = {F: 'Valerie Foushee', M: 'Thomas Massie'}
RES = '119hconres38'
PIN = '70c6796d0ceacfaa60b62461ccc0ddca840653f262a6e458ff0f7441962e7346'


def sponsor(owner, key):
    inv.check((owner,key) in ((F,gate.INTRO),(M,RES)), 'different actor or action')
    if key == gate.INTRO:
        gate.inspect(key)
        r = gate.view.gate.role.introduction()
        inv.check((r['owner'],r['key'],r['stage'],r['role'],r['review']) ==
                  (owner,key,'IH','primary_sponsor','introduction_only')
                  and r['receipt']=='e7a70b37616134d1ad3d7334c27e6e2899b490153e50f1a3882e5d5520ab0308',
                  'wrong introduction')
        return ('H.R. 7733', 'February 26, 2026',
                'The bill went to the Judiciary Committee. The opening paragraph does not give its policy terms.',
                'GovInfo · 119th Congress · House introduction · opening paragraph',
                r['excerpt'], 'The sponsor index identifies the member. The introduced print records the referral.',
                r['url'])
    p = json.loads(inv.pinned(inv.HERE/'prints.json',inv.PRINTS))[key]
    inv.check(p['sha256']==PIN and p['url']=='https://www.congress.gov/119/bills/hconres38/BILLS-119hconres38ih.xml',
              'wrong print')
    r = inv.introduced(key,p)
    inv.check((r['key'],r['sponsor'],r['stage'],r['day'])==(key,owner,'IH','2025-06-17')
              and owner not in (r['cosponsors'] or []), 'wrong sponsor')
    root = inv.ET.fromstring(inv.pinned(inv.HERE.parent.parent/p['path'],PIN))
    form = root.find('form')
    lead = form.find('action/action-desc/sponsor')
    inv.check(lead.get('name-id')==owner and lead.text=='Mr. Massie','identity')
    return ('H.Con.Res. 38',form.findtext('action/action-date'),
            'The resolution addressed congressional authorization for hostilities in Iran.',
            'Congress.gov · 119th Congress · House introduction · XML sponsor and official title',
            lead.text+' · '+lead.get('name-id')+'\n'+form.findtext('official-title'),
            'The sponsor field in the introduced resolution gives the member ID.',
            p['url'])


def archive(label, locator, excerpt, note, url):
    return (f'<details><summary>{escape(label)}</summary><p>{escape(locator)}</p>'
            f'<blockquote>{escape(excerpt)}</blockquote><p>{escape(note)}</p>'
            f'<a target="_blank" rel="noopener noreferrer" href="{escape(url)}">Open original online</a></details>')


def personal(owner, key):
    title,day,scope,locator,excerpt,note,url = sponsor(owner,key)
    return (f'<p><strong>{escape(NAMES[owner])}</strong> was the primary sponsor of '
            f'<strong>{escape(title)}</strong> at House introduction on {escape(day)}.</p>'
            f'<p>{escape(scope)}</p><p>This establishes sponsorship only. It cannot establish a vote, '
            'passage, enactment or implementation.</p>' +
            archive('Read introduction evidence offline',locator,excerpt,note,url))


def committee():
    gate.inspect(gate.DOCKET)
    pair = gate.pair
    d = pair.inspect_case('B',M,'Evidence',pair.ITEM,pair.READ)
    inv.check(d['scope']==pair.Scope.CONTEXT and d['member_id'] is None and not d['personal_actions']
              and d['amendment_text'] is None and d['individual_vote'] is None, 'context only')
    return ('<p>April 19, 2023 · House Judiciary · H.R. 2640 · Amendment 6 to the substitute</p>'
            '<p>The committee adopted the amendment by voice. No individual vote is shown. '
            'The docket names an offerer, but the member ID is unverified. The amendment wording is unavailable here.</p>' +
            archive('Read committee docket offline',d['locator'],d['excerpt'],
                    'This entry is committee history only. It adds no personal credit.',d['original']))


def render(owner):
    inv.check(owner in NAMES,'unknown route')
    inv.pinned(Path(gate.__file__),'51ed7610ec2fee50f520d558982456921fcfd32b158153dc3f4502de9ce400e2')
    def checked(fn,*args):
        try:
            return fn(*args)
        except (ValueError, KeyError, OSError, AssertionError):
            return '<p>Source verification unavailable for this entry. No conclusion follows from this gap.</p>'
    role = checked(personal, owner, gate.INTRO if owner==F else RES)
    context = checked(committee)
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'">
<title>Source review · {NAMES[owner]}</title>
<style>body{{font:1rem/1.5 system-ui;color:#162d40;margin:auto;max-width:38rem;padding:1rem;overflow-wrap:anywhere}}
summary,a{{font-weight:650;color:#085770;cursor:pointer;padding:.75rem 0}}
main>details{{border-top:1px solid #abc}}blockquote{{white-space:pre-line;margin:0;border-left:3px solid #367383;padding-left:.8rem}}
a{{display:block}}:focus-visible{{outline:3px solid #aa5400}}</style>
<main><h1>{NAMES[owner]}</h1><p>Selected public records only. Other activity may be missing.</p>
<details id="initiative"><summary>What they led</summary>{role}</details>
<details id="history"><summary>Committee history · separate context</summary>{context}</details></main></html>"""


class Reader(unittest.TestCase):
    def test_identity(self):
        for args in ((M,gate.INTRO),(F,RES)):
            with self.assertRaises(ValueError):
                sponsor(*args)
        for field,value in [('sponsor',F),('stage','EH'),('cosponsors',[M])]:
            actual = inv.introduced
            with patch.object(inv,'introduced',side_effect=lambda *a:dict(actual(*a),**{field:value})):
                body=render(M)
                self.assertNotIn('primary sponsor',body)
                self.assertIn('Read committee docket offline',body)
        with patch.object(gate.view.gate.role,'introduction',side_effect=ValueError):
            self.assertNotIn('primary sponsor',render(F))
        with patch.object(gate.pair,'inspect_case',side_effect=ValueError):
            body=render(F)
            self.assertNotIn('adopted',body)
            self.assertIn('primary sponsor',body)

    def test_phone(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
            for width in (320,360,390):
                page=browser.new_page(viewport={'width':width,'height':720},offline=True,has_touch=True)
                calls=[]
                page.on('request',lambda req:calls.append(req.url))
                for owner,key in ((F,gate.INTRO),(M,RES)):
                    page.set_content(render(owner))
                    title,_,_,_,span,_,url=sponsor(owner,key)
                    self.assertFalse(page.locator('details[open]').count())
                    for section,expected,link in [('initiative',span,url),('history',gate.pair.docket.BULLET,gate.pair.docket.URL)]:
                        node=page.locator('#'+section)
                        outer=node.locator('summary').first
                        outer.tap()
                        inner=node.locator('details summary')
                        inner.focus()
                        page.keyboard.press('Enter')
                        self.assertEqual(node.locator('blockquote').text_content(),expected)
                        self.assertEqual(node.locator('a').get_attribute('href'),link)
                        self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                        if section=='initiative':
                            self.assertIn(title,node.inner_text())
                            self.assertIn('cannot establish a vote, passage, enactment or implementation',node.inner_text())
                            self.assertNotIn('2640',node.inner_text())
                        else:
                            self.assertIn('member ID is unverified',node.inner_text())
                            self.assertNotIn('primary sponsor',node.inner_text())
                        outer.tap()
                self.assertEqual(calls,[])
                page.close()
            browser.close()


if __name__=='__main__':
    inv.check(len(sys.argv)==2,'supply one member ID')
    print(render(sys.argv[1]))
