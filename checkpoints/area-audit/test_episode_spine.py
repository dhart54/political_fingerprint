"""Bounded neutral event export and native review fragment.
From checkpoints/area-audit run python -B test_episode_spine.py 119hr8870
(add --fragment F000477 for a disclosure within the private initiative reader).
No title matching, implied stages or member-wide history. No viewer inputs.
"""
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import shutil
import sys
import unittest

import test_after_action as after
import test_initiative_reader as reader
sys.path.append(str(Path(__file__).resolve().parents[1]/'role-inventory'))
import test_transport_offers as offers

check = reader.inv.check
OFFER, PASSAGE, INTRO = '119hr8870', '119hr2483', '119hr7733'
LANES = ('role','committee','house','senate','law','delivery')


def event(key, lane, version, day, kind, fact, docs, actor=None):
    return dict(measure=key, lane=lane, version=version, date=day, kind=kind,
                actor=actor, fact=fact, sources=[
                    dict(locator=l, excerpt=t, url=u, excerpt_sha256=sha256(t.encode()).hexdigest())
                    for l,t,u in docs])


def verified(key):
    if key == OFFER:
        reader.inv.pinned(Path(offers.__file__),'ff6bbbd105ee717a7f190a1a6aaf6ba5f84652ea97f252bc9b440c67661301b6')
        row, = [x for x in offers.archive() if x['n']=='061']
        r = offers.join(row,[offers.PERSON])
        check(r and r['key']==['119','PW00','119211',key,'ANS',reader.F,'061','offer']
              and r['disposition']=='recorded_not_agreed' and 'RC#101' in row['bullet'],'committee')
        stage = 'PW00/119211/ANS/F000477-061'
        day = r['meeting_date']
        docket = ('Meeting 119211 · Foushee 061 · committee docket',row['bullet'],r['event'])
        return [
            event(key,'role',stage,day,'offered',
                  'Valerie Foushee offered amendment 061 to the committee substitute. This identifies the offerer only.',
                  [('Linked amendment PDF · opening excerpt',row['excerpt'],r['document']),
                   ('Clerk directory · ID and district',' · '.join(offers.PERSON[:-1]),r['identity_source']),docket],reader.F),
            event(key,'committee',stage,day,'committee-RC101',
                  'The committee rejected this amendment, 28–36. RC 101 was a committee decision. May 27 is the posting date.',
                  [docket])]
    if key == INTRO:
        _,_,limit,loc,text,note,url = reader.sponsor(reader.F,key)
        return [event(key,'role','IH','2026-02-26','primary_sponsor',
                      'Valerie Foushee was the primary sponsor at introduction. '+note+' '+limit,
                      [(loc,text,url)],reader.F)]
    check(key==PASSAGE,'outside reviewed set')
    reader.inv.pinned(Path(after.__file__),'9a0837d8413c2f728f9e5e71f48062de19f48110f19f00d84993dc82cd84ee9b')
    house,law,*_ = after.evidence('Health')
    pair = after.export('Health')
    return [event(key,'house','EH',pair['action']['date'],pair['action']['event'],house[1],house[2]),
            event(key,'law','PL119-44',pair['caveat']['date'],'authorization',law[1],law[2])]


def trace(key, supplied=None):
    # Only independently replayed event tuples can participate. Each edge
    # below is explicit. Adjacent timestamps alone confer no relationship.
    expected = verified(key)
    accepted = {}
    for row in expected if supplied is None else supplied:
        check(row in expected,'unverified event or conflicting source')
        accepted[row['lane']] = row
    links = []
    if {'role','committee'} <= accepted.keys():
        check(accepted['role']['version']==accepted['committee']['version'],'different amendment')
        links.append('role → committee · same substitute amendment, meeting and docket entry')
    if {'house','law'} <= accepted.keys():
        check(accepted['house']['date']<accepted['law']['date'],'dates')
        links.append('house → law · H.R. 2483 §103(c) only, PHSA §392A(e)')
    gaps = dict(role='Exact sponsor or offerer ID and stage needed for this measure.',
                committee='No committee disposition verified here.',
                house='A separate House floor decision is needed.',
                senate='No Senate action verified here.',
                law='No enacted counterpart established here.',
                delivery='No dated implementation or measured outcome verified here.')
    if key==PASSAGE:
        gaps['delivery']='FY2026 appropriation, payments, service delivery and results each require separate evidence.'
    return dict(key=key,scope='Selected records only. No individual vote is established.',
                events=[e for e in expected if e['lane'] in accepted],links=links,
                unknown={l:gaps[l] for l in LANES if l not in accepted})


def fragment(key, owner):
    p = trace(key)
    check(owner in reader.NAMES and all(e['actor'] in (None,owner) for e in p['events']),'owner')
    out = [f'<details><summary>Trace H.R. {key[5:]} offline</summary><p>{p["scope"]}</p>']
    for e in p['events']:
        label = dict(role='Documented role',committee='Committee decision',house='House passage',
                     law='Enacted provision')[e['lane']]
        out.append(f'<details><summary>{label} · {e["date"]}</summary><p>{escape(e["fact"])}</p>')
        for doc in e['sources']:
            out.append(reader.archive('Read offline · '+doc['locator'],doc['locator'],
                                      doc['excerpt'],e['version'],doc['url']))
        out.append('</details>')
    out.extend('<p>'+escape(line)+'</p>' for line in p['links'])
    out.append('<details><summary>What remains unverified?</summary>')
    out.extend('<p>'+escape(line)+'</p>' for line in p['unknown'].values())
    return ''.join(out)+'</details></details>'


class Spine(unittest.TestCase):
    def test_edges(self):
        for key,n in [(OFFER,2),(PASSAGE,2),(INTRO,1)]:
            rows = verified(key)
            self.assertEqual(trace(key,rows+rows[::-1]),trace(key))
            self.assertEqual(len(trace(key)['events']),n)
            self.assertEqual(len(trace(key)['links']),n-1)
            self.assertEqual(trace(key,rows[1:])['links'],[])
            self.assertEqual(list(trace(key,[])['unknown']),list(LANES))
        self.assertIn('role',trace(PASSAGE)['unknown'])
        self.assertIn('house',trace(OFFER)['unknown'])
        self.assertIn('law',trace(INTRO)['unknown'])

    def test_denials(self):
        for key,patches in [(INTRO,[dict(kind='cosponsor'),dict(actor=reader.M),dict(version='EH')]),
                            (OFFER,[dict(version='PW00/119211/ANS/F000477-066'),dict(kind='primary_sponsor')]),
                            (PASSAGE,[dict(lane='senate'),dict(version='ENR'),dict(kind='house:119:1:150'),
                                      dict(sources=verified(PASSAGE)[1]['sources']),dict(title='H.R. 2483')])]:
            row = verified(key)[0]
            for patch in patches:
                with self.assertRaises(ValueError):
                    trace(key,[row,dict(row,**patch)])
            with self.assertRaises(ValueError):
                trace(key,[dict(verified(INTRO if key!=INTRO else OFFER)[0],measure=key)])
        with self.assertRaises(ValueError):
            fragment(OFFER,reader.M)

    def test_native(self):
        from playwright.sync_api import sync_playwright
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
            for width,key in [(360,OFFER),(390,PASSAGE)]:
                page = browser.new_page(viewport=dict(width=width,height=780),offline=True,has_touch=True)
                requests = []
                page.on('request',lambda r:requests.append(r.url))
                page.set_content(reader.render(reader.F))
                main = page.locator('main')
                before = main.inner_html()
                main.evaluate("(m,s)=>m.insertAdjacentHTML('beforeend',s)",fragment(key,reader.F))
                page.get_by_text('Trace H.R. '+key[5:]+' offline',exact=True).press('Enter')
                panel = main.locator(':scope > details:last-child')
                for i,e in enumerate(trace(key)['events']):
                    step = panel.locator(':scope > details').nth(i)
                    step.locator(':scope > summary').tap()
                    for j,doc in enumerate(e['sources']):
                        source = step.locator(':scope > details').nth(j)
                        source.locator('summary').tap()
                        self.assertEqual(source.locator('blockquote').text_content(),doc['excerpt'])
                        self.assertEqual(source.locator('a').get_attribute('href'),doc['url'])
                        self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth'))
                panel.get_by_text('What remains unverified?',exact=True).tap()
                for gap in trace(key)['unknown'].values():
                    self.assertTrue(panel.get_by_text(gap,exact=True).is_visible())
                panel.evaluate('n=>n.remove()')
                self.assertEqual(main.inner_html(),before)
                self.assertFalse(requests)
                page.close()
            browser.close()


if __name__=='__main__':
    key = sys.argv[1]
    check(len(sys.argv)==2 or (len(sys.argv)==4 and sys.argv[2]=="--fragment"),"arguments")
    print(fragment(key,sys.argv[3]) if len(sys.argv)==4 else json.dumps(trace(key),indent=2))
