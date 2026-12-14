"""Private candidate only. No HTML input, file modification, network or UI activation.
Use alongside test_release_catalog.py and test_reader_dependencies.py.
python -B test_six_disclosures.py BASE_SHA256 SELECTION_SHA256 six.json
Stdout is JS source for inclusion INSIDE an existing approved script in a separate
candidate. Never eval it or relax CSP. Verify the actual base bytes externally.
Recompute only the changed script's existing CSP digest and separately pin the
candidate. Use opaque handles only. Do not publish generated output.

six.json is the independently frozen test_release_catalog selection schema, one
finding per route for two opaque owners x three areas. Use only selections
independently reviewed against these exact subclaims. Each finding has ref,
candidate (canonical House ID), action_ref, caveat_ref. No ballot or owner data
beyond opaque keys. Derive runtime identifiers separately from the active route
and exact current record. Call bindOfflineSources(sourceContainer, context)
after each render, including route changes. Pass only the unique dedicated
source container for ONE receipt. For a stale or unbound route call with null
context to remove additions. Never bind a page-wide list or select by position.
Context keys: edition (pinned input), owner, route, area, ref, candidate,
action_ref, caveat_ref, date, measure, question, result, version ("EH").
Question excludes "Vote Question: ". No default for absent values.
Select only existing official Clerk and House-engrossed controls. If unable to
authenticate the actual renderer, stop. Reobserve each opened control in the
new edition independently. No authority, member action or availability inferred.

python -B test_six_disclosures.py --fixture emits synthetic inputs only.
python -B -m unittest test_six_disclosures also checks original archive bytes.
"""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import sys
import unittest
import test_release_catalog as catalog
from test_reader_dependencies import require, valid_hash, excerpt_pin

KEYS = {'Education':'house:119:1:83','Health':'house:119:1:151','Justice':'house:118:2:220'}
LABELS = {
    'Education':['Read offline · Clerk Roll 83 result','Read offline · House text §2(a)'],
    'Health':['Read offline · House floor result, Roll 151','Read offline · Public Law 119-44 §103(c)'],
    'Justice':['Read offline · Clerk Roll 220 result','Read offline · Public Law 118-71 §2'],
}
DATA = {
  "Education": {
    "clerk": "https://clerk.house.gov/Votes/202583",
    "house": "https://www.govinfo.gov/content/pkg/BILLS-119hr1048eh/html/BILLS-119hr1048eh.htm",
    "action": [
      "# Roll Call 83 | Bill Number: H. R. 1048",
      "Mar 27, 2025, 10:52 AM | 119th Congress, 1st Session",
      "Vote Question: On Passage",
      "Status: Passed"
    ],
    "caveat": "SEC. 2. DISCLOSURES OF FOREIGN GIFTS. (a) In General.--Section 117 of the Higher Education Act of 1965 (20 U.S.C. 1011f) is amended to read as follows: ``SEC. 117. DISCLOSURES OF FOREIGN GIFTS. ``(a) Disclosure Reports.-- ``(1) Aggregate gifts and contract disclosures.--An institution shall file with the Secretary, in accordance with subsection (b)(1), a disclosure report on July 31 of the calendar year immediately following any calendar year in which-- ``(A) the institution receives a gift from, or enters into a contract with, a foreign source (other than a foreign country of concern or foreign entity of concern)-- ``(i) the value of which is $50,000 or more, considered alone or in combination with all other gifts from, or contracts with, that foreign source within the calendar year; or ``(ii) the value of which is indeterminate; or ``(B) the institution-- ``(i) receives a gift from a foreign country of concern or foreign entity of concern, without regard to the value of such gift; or ``(ii) upon receiving a waiver under section 117A to enter into a contract with such a country or entity, enters into such contract, without regard to the value of such contract."
  },
  "Health": {
    "clerk": "https://clerk.house.gov/Votes/2025151",
    "house": "https://www.govinfo.gov/content/pkg/BILLS-119hr2483eh/html/BILLS-119hr2483eh.htm",
    "action": [
      "H R 2483 – SUPPORT for Patients and Communities Reauthorization Act",
      "On passage Passed by the Yeas and Nays: 366 – 57 (Roll no. 151)."
    ],
    "caveat": "(c) <<NOTE: Time periods.>>  Authorization of Appropriations.-- Section 392A(e) of the Public Health Service Act (42 U.S.C. 280b-1(e)) is amended by striking ``$496,000,000 for each of fiscal years 2019 through 2023'' and inserting ``$505,579,000 for each of fiscal years 2026 through 2030''."
  },
  "Justice": {
    "clerk": "https://clerk.house.gov/Votes/2024220",
    "house": "https://www.govinfo.gov/content/pkg/BILLS-118hr3019eh/html/BILLS-118hr3019eh.htm",
    "action": [
      "# Roll Call 220 | Bill Number: H. R. 3019",
      "May 21, 2024, 07:05 PM | 118th Congress, 2nd Session",
      "Vote Question: On Motion to Suspend the Rules and Pass, as Amended",
      "Federal Prison Oversight Act",
      "Status: Passed"
    ],
    "caveat": [
      "``(C) Covered facility.--The term `covered facility'-- ``(i) means a correctional facility operated by the Bureau; and ``(ii) does not include a post-incarceration residential re-entry center.",
      "``(2) Inspections of covered facilities by the inspector general.-- ``(A) Establishment of inspections regime.-- ``(i) In general.--The Inspector General shall conduct periodic inspections of covered facilities pursuant to the requirements of this subsection.",
      "``(iii) Notice of inspections.--An inspection of a covered facility under this subsection may be announced or unannounced.",
      "``(C) Inspection schedule.--An inspection of a covered facility under this subsection shall be conducted on a schedule based on the combined risk score of the covered facility as described in subparagraph (E) and the following considerations: ``(i) Higher risk facilities shall receive more frequent inspections.",
      "``(D) Report.-- ``(i) <<NOTE: Public information. Recommenda- tions.>> In general.--Not later than 6 months after the completion of an inspection of a covered facility under this subsection, or a group of inspections that assess the same or similar issues at more than 1 facility, the Inspector General shall submit a final [[Page 138 STAT. 1495]] copy of the report to the Attorney General, the appropriate congressional committees, employee representative organizations, and the public, that addresses 1 or more of the following topics:",
      "``(F) Bureau response to report.-- [[Page 138 STAT. 1496]] ``(i) <<NOTE: Deadline. Action plan.>> In general.--Not later than 60 days after the date on which the Inspector General issues a report under subparagraph (D), the Bureau shall respond in writing to the inspection report, which shall include a corrective action plan.",
      "(b) <<NOTE: 5 USC 413 note.>> Effective Date.--This Act, and the amendments made by this Act, shall take effect on the date that is 90 days after the date on which appropriations are made available to the Inspector General of the Department of Justice and the Department of Justice for the specific purpose of carrying out the provisions of this Act and the amendments made by this Act."
    ]
  }
}
DATA_PIN = 'a4b29d48df77ba9e9dc891a579d097d1ed928ca9949055c07ef335ef030eeb98'


def sources():
    index = catalog.catalog()['candidates']
    require(excerpt_pin(DATA)==DATA_PIN, 'archive mismatch')
    out = {}
    for area,key in KEYS.items():
        item = index[key]
        info = DATA[area]
        require(item['area']==area and item['action']['event']==key, 'wrong question')
        row = dict(clerk=info['clerk'],house=info['house'],docs=[])
        for n,slot in enumerate(('action','caveat')):
            doc = item[slot]
            body = info[slot]
            require(excerpt_pin(body)==doc['excerpt_sha256'], 'wrong excerpt')
            row['docs'].append(dict(doc, slot=slot, label=LABELS[area][n],
                                    lines=body if isinstance(body,list) else [body]))
        out[area] = row
    return out


def contexts(edition, selection_pin, raw):
    require(valid_hash(edition) and sha256(raw).hexdigest()==selection_pin,'unverified selection')
    routes = catalog.parse(raw,edition,True)
    result = []
    for route,((owner,area),rows) in sorted(routes.items()):
        require(area in KEYS and len(rows)==1,'wrong scope')
        f = next(iter(rows.values()))
        require(f['candidate']==KEYS[area], 'unverified finding')
        e = catalog.CATALOG[f['candidate']]
        result.append(dict(f,owner=owner,route=route,area=area,edition=edition,
                           date=e['action']['date'],measure=e['measure'],question=e['question'],
                           result=e['result'],version='EH'))
    require(len(result)==6 and len({r['owner'] for r in result})==2,'incomplete route set')
    return result


def fixture():
    return dict(edition='a'*64,routes=[
        dict(owner=owner,area=area,route=owner+'/'+area,findings=[
            dict(ref='sample',candidate=key,action_ref='decision',caveat_ref='scope')])
        for owner in ('sample-A','sample-B') for area,key in KEYS.items()])


JS = r"""
function bindOfflineSources(box, current) {
  if (!box) return false;
  for (const node of box.querySelectorAll(':scope > [data-local-dependency]')) node.remove();
  if (!current) return false;
  const allowed = __ROUTES__;
  const matches = allowed.filter(r => Object.keys(r).length === Object.keys(current).length &&
    Object.keys(r).every(k => Object.hasOwn(current,k) && current[k] === r[k]));
  if (matches.length !== 1) return false;
  const source = (__SOURCES__)[matches[0].area];
  const links = Array.from(box.querySelectorAll('a[href]'));
  const hasOne = url => links.filter(a => a.getAttribute('href') === url).length === 1;
  if (!hasOne(source.house) || !hasOne(source.clerk)) return false;
  const old = Array.from(box.querySelectorAll('details[data-passage]'));
  if (old.length > 1 || old.some(el => el.dataset.passage !== current.candidate)) return false;
  const addition = document.createDocumentFragment();
  for (const doc of source.docs) {
    if (doc.url === source.house && old.length) {
      const lines = Array.from(old[0].querySelectorAll('blockquote p'), p => p.textContent);
      if (JSON.stringify(lines) !== JSON.stringify(doc.lines)) return false;
      continue;
    }
    const panel = document.createElement('details');
    panel.dataset.localDependency = doc.slot;
    panel.className = 'mt-1 text-sm leading-5';
    const summary = document.createElement('summary');
    summary.className = 'cursor-pointer py-2 font-medium';
    summary.textContent = doc.label;
    const stamp = document.createElement('p');
    stamp.textContent = doc.stage + ' · ' + doc.date;
    const link = document.createElement('a');
    link.className = 'source-link';
    link.href = doc.url;
    link.rel = 'noreferrer';
    link.target = '_blank';
    link.textContent = doc.locator;
    const quote = document.createElement('blockquote');
    quote.cite = doc.url;
    quote.className = 'space-y-2 border-l-2 border-stone-300 pl-2';
    for (const text of doc.lines) {
      const p = document.createElement('p');
      p.textContent = text;
      quote.append(p);
    }
    panel.append(summary,stamp,link,quote);
    addition.append(panel);
  }
  box.append(addition);
  return true;
}
"""


def generate(edition, selection_pin, raw):
    rows = contexts(edition,selection_pin,raw)
    def literal(obj):
        return json.dumps(obj,ensure_ascii=True,separators=(',',':')).replace('<',r'\u003c')
    return JS.replace('__SOURCES__',literal(sources())).replace('__ROUTES__',literal(rows))


class Batch(unittest.TestCase):
    def test_archive(self):
        import test_four_area_query as q
        for area,record in sources().items():
            event = next(e for e in q.packet(area) if e['id']==KEYS[area])
            self.assertEqual((record['clerk'],record['house']),(event['clerk'],event['url']))
            for doc in record['docs']:
                opened = q.screen(area,'Evidence',doc['event'],'Read offline excerpt · '+doc['stage'])
                self.assertEqual(opened['excerpt'],DATA[area][doc['slot']])
                self.assertEqual(opened['original_link_only'],doc['url'])

    def test_bindings(self):
        f = fixture()
        raw = json.dumps(f).encode()
        pin = sha256(raw).hexdigest()
        self.assertEqual(len(contexts(f['edition'],pin,raw)),6)
        with self.assertRaises(ValueError):
            generate('b'*64,pin,raw)
        with self.assertRaises(ValueError):
            generate(f['edition'],pin,raw+b' ')
        for i in range(5):
            d = deepcopy(f)
            r = d['routes'][0]
            if i==0:
                r['owner']='third'
            elif i==1:
                r['findings'][0]['candidate']='house:119:1:80'
            elif i==2:
                r['findings'][0]['action_ref']='scope'
            elif i==3:
                d['routes'].pop()
            else:
                d['routes'].append(r)
            raw = json.dumps(d).encode()
            with self.assertRaises(ValueError):
                generate(f['edition'],sha256(raw).hexdigest(),raw)


if __name__=='__main__':
    if sys.argv[1:]==['--fixture']:
        print(json.dumps(fixture(),indent=2))
    elif len(sys.argv)==4:
        print(generate(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes()))
    else:
        sys.exit(__doc__)
