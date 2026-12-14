"""Public legislative dependencies, never an inventory of a reader or a person.
From checkpoints/area-audit with Python 3.11+:
  python -B test_release_catalog.py
  python -B test_release_catalog.py EDITION_SHA256 SELECTION_SHA256 selection.json observed.json
Only test_reader_dependencies.py is needed alongside this file for those commands.
No network, viewer, identity file or ballot input. Keep both input files private.

Custodian independently verifies the exact edition bytes. Freeze selection.json
before source comparison, pin its raw SHA-256 separately. Both inputs share:
{"edition":hex,"routes":[{"route":opaque,"owner":opaque,"area":"Health",
 "findings":[...]}]}. Use unique route keys, one per owner/area. No names or marks.
Selected finding: {"ref":stable,"candidate":actionID,"action_ref":visibleAnchor,
 "caveat_ref":differentVisibleAnchor}. Use a candidate only after verifying that
the existing finding has exactly this bounded dependency. For unmatched findings
use null for candidate and both anchors. No inferred selection from a URL or title.
Each ref denotes one finding. For multi-action findings, leave unmatched unless
checking a single explicit subclaim under its own ref. No whole-claim inference.
Observed finding: {"ref":stable,"action":slot,"caveat":slot}. See
test_reader_dependencies for slot schema. Use independently captured stage, event
date, URL, locator, kind, visible_ref and hash of opened excerpt. Preserve lists
and strings exactly. Dates are event dates, not publication timestamps. Use
{"access":"absent"} for checked absence, {"access":"unknown"} if unobserved.
Never copy expected pins into observations. Missing routes/findings stay unknown.
An empty selected array is only an empty supplied scope, never proof of absence.
"""
import json
import sys
import unittest
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import test_reader_dependencies as gate

BASE = '3bfb79bde1c1fdc8b8128af1b82949bdbd400dd7'
SCOPE = 'Shared legislative context only. No owner, selection, approval or implementation attested.'


def rebuild():
    """Offline cross-check against the reviewed, hash-bound archive."""
    import test_four_area_query as q
    import test_offline_pairs as pairs
    import test_justice_local as justice
    cases = {}
    for area in q.CASES:
        for row in q.packet(area):
            if row['stage'] != 'House':
                continue
            key = row['id']
            roll = key.split(':')[-1]
            def source(event, kind, label):
                opened = q.screen(area, 'Evidence', event, 'Read offline excerpt · '+label)
                date = next(e['date'] for e in q.packet(area) if e['id'] == event)
                return dict(event=event, date=date, stage=label, kind=kind,
                            url=opened['original_link_only'], locator=opened['locator'],
                            excerpt_sha256=opened['excerpt_sha256'])
            if roll in ('23', '151', '220'):
                pair = (justice.sources() if roll == '220' else pairs.export(area))
                slots = ('decision','law') if roll == '220' else ('action','caveat')
                action, caveat = [source(pair[s]['event'],pair[s]['kind'],pair[s]['stage']) for s in slots]
                for slot, doc in zip(slots, (action, caveat)):
                    gate.require(gate.excerpt_pin(pair[slot]['excerpt']) == doc['excerpt_sha256'],
                                 'cross-archive conflict')
            else:
                action = source(key, 'clerk_header', 'House Clerk roll '+roll+' · header metadata only')
                kind, label = {
                    '80': ('floor_record','House Record · amendment offered 2025-03-25'),
                    '83': ('engrossed_text','House-engrossed text (EH) after passage'),
                    '715': ('floor_print','House suspension print · amendment in the nature of a substitute')
                }[roll]
                caveat = source(key, kind, label)
            cases[key] = dict(area=area, measure=q.choice(row)['measure'],
                              question=row['question'].removeprefix('Vote Question: '),
                              result=row['result'], action=action, caveat=caveat,
                              limit=LIMITS[key], packet_sha256=q.PINS[area])
    return cases


LIMITS = {
    'house:119:1:80': 'Amendment 4 offered March 25 to replace $50,000 with $1 failed March 27. Not passage.',
    'house:119:1:83': 'House text aggregates by foreign source and calendar year. Indeterminate value also qualifies. Concern-source gifts and waived contracts have no value threshold. Enactment unverified here.',
    'house:118:1:715': 'Proposed annual authorization for FY2024–28. Do not treat the later renewal law as enactment of this bill.',
    'house:119:1:151': 'Later law authorizes $505,579,000 annually for FY2026–30. Appropriation, continuity and delivery unverified.',
    'house:118:2:220': 'Law requires periodic inspections of covered facilities. Effective date depends on specific appropriations. No deadline compliance or facility closure established.',
    'house:119:1:23': 'Senate-engrossed text before House. Both conditions apply. Custody depends on existing detention. No individual detention or removal proved.'
}

# Frozen metadata, no viewer or member rows.
CATALOG = {
  "house:118:1:715": {
    "area": "Health",
    "measure": "H.R. 4531",
    "question": "On Motion to Suspend the Rules and Pass, as Amended",
    "result": "Passed",
    "action": {
      "event": "house:118:1:715",
      "date": "2023-12-12",
      "stage": "House Clerk roll 715 · header metadata only",
      "kind": "clerk_header",
      "url": "https://clerk.house.gov/Votes/2023715",
      "locator": "Roll 715",
      "excerpt_sha256": "2b710007b683cb3e557f54a3cde81db19be57a422df6155b37ed481ed49f1024"
    },
    "caveat": {
      "event": "house:118:1:715",
      "date": "2023-12-12",
      "stage": "House suspension print · amendment in the nature of a substitute",
      "kind": "floor_print",
      "url": "https://docs.house.gov/billsthisweek/20231211/HR%204531%20-%20Guthrie.pdf",
      "locator": "p4 lines 18-23",
      "excerpt_sha256": "e28d59cfaa1f2a18e1af119f5212659ce55abd304c696df79ecd5d2d0bcf855c"
    },
    "limit": "Proposed annual authorization for FY2024–28. Do not treat the later renewal law as enactment of this bill.",
    "packet_sha256": "6d22c1293083d473d9753453f069a78cb1e77071829e3ec2505afc9337ac523f"
  },
  "house:119:1:151": {
    "area": "Health",
    "measure": "H.R. 2483",
    "question": "On Passage",
    "result": "Passed",
    "action": {
      "event": "house:119:1:151",
      "date": "2025-06-04",
      "stage": "House Republican Cloakroom · floor result 2025-06-04",
      "kind": "floor_record",
      "url": "https://repcloakroom.house.gov/floor/wednesday-june-4th-2025/",
      "locator": "H R 2483 · On passage · Roll no. 151",
      "excerpt_sha256": "e606b5f5a58ce3c08fa8c6a004bf86494ba269887b0b6cdd5d7ee2c6adc5ddb2"
    },
    "caveat": {
      "event": "PL119-44",
      "date": "2025-12-01",
      "stage": "Enacted law · Public Law 119-44",
      "kind": "public_law",
      "url": "https://www.govinfo.gov/content/pkg/PLAW-119publ44/html/PLAW-119publ44.htm",
      "locator": "§103(c), PHSA §392A(e) · 139 Stat. 671",
      "excerpt_sha256": "0352e6fa5d1d53ff1735a6cf8162b798e7eb0243441fc9ee6af3a95ce8ed25b3"
    },
    "limit": "Later law authorizes $505,579,000 annually for FY2026–30. Appropriation, continuity and delivery unverified.",
    "packet_sha256": "6d22c1293083d473d9753453f069a78cb1e77071829e3ec2505afc9337ac523f"
  },
  "house:118:2:220": {
    "area": "Justice",
    "measure": "H.R. 3019",
    "question": "On Motion to Suspend the Rules and Pass, as Amended",
    "result": "Passed",
    "action": {
      "event": "house:118:2:220",
      "date": "2024-05-21",
      "stage": "House Clerk roll 220 · header metadata only",
      "kind": "clerk_header",
      "url": "https://clerk.house.gov/Votes/2024220",
      "locator": "Roll 220",
      "excerpt_sha256": "b82ef25c800b45cb1196c1a925018d56c1191cfbf8458f8aaa77b671e30b5afd"
    },
    "caveat": {
      "event": "PL118-71",
      "date": "2024-07-25",
      "stage": "Enacted law · Public Law 118-71",
      "kind": "public_law",
      "url": "https://www.govinfo.gov/content/pkg/PLAW-118publ71/html/PLAW-118publ71.htm",
      "locator": "§2(a), 5 USC 413(e), §2(b) effective date",
      "excerpt_sha256": "e78e2a1b9c1e49c6a91313d08f96b7ea847e4a7d0c384dca15fa4e63fe4b7b11"
    },
    "limit": "Law requires periodic inspections of covered facilities. Effective date depends on specific appropriations. No deadline compliance or facility closure established.",
    "packet_sha256": "774332b2cb8c4f75e64af4146c52ca3e8837779441954bcdcf16d14b8a8347e9"
  },
  "house:119:1:80": {
    "area": "Education",
    "measure": "H.R. 1048",
    "question": "On Agreeing to the Amendment",
    "result": "Failed",
    "action": {
      "event": "house:119:1:80",
      "date": "2025-03-27",
      "stage": "House Clerk roll 80 · header metadata only",
      "kind": "clerk_header",
      "url": "https://clerk.house.gov/Votes/202580",
      "locator": "Roll 80",
      "excerpt_sha256": "1f76727972d5c811149c7c94d3bb52462f334a37f701c1bbec3d0c1455e0ff2e"
    },
    "caveat": {
      "event": "house:119:1:80",
      "date": "2025-03-27",
      "stage": "House Record · amendment offered 2025-03-25",
      "kind": "floor_record",
      "url": "https://www.govinfo.gov/content/pkg/CREC-2025-03-25/pdf/CREC-2025-03-25-house.pdf#page=35",
      "locator": "Amendment 4, page 2 line 5",
      "excerpt_sha256": "5d6729cf024be1be4fecd7d5c46f78a6a2b4bf023857cb72ee44cd6e8f40b5a1"
    },
    "limit": "Amendment 4 offered March 25 to replace $50,000 with $1 failed March 27. Not passage.",
    "packet_sha256": "917abb2c58e1d7451c721fae636c205437d4a256f860a256fd29636d30fbfdd3"
  },
  "house:119:1:83": {
    "area": "Education",
    "measure": "H.R. 1048",
    "question": "On Passage",
    "result": "Passed",
    "action": {
      "event": "house:119:1:83",
      "date": "2025-03-27",
      "stage": "House Clerk roll 83 · header metadata only",
      "kind": "clerk_header",
      "url": "https://clerk.house.gov/Votes/202583",
      "locator": "Roll 83",
      "excerpt_sha256": "5a940d994b7633f2ba436a6275eaf5410bbce8f49378243c7584972f9e53bc8f"
    },
    "caveat": {
      "event": "house:119:1:83",
      "date": "2025-03-27",
      "stage": "House-engrossed text (EH) after passage",
      "kind": "engrossed_text",
      "url": "https://www.govinfo.gov/content/pkg/BILLS-119hr1048eh/html/BILLS-119hr1048eh.htm",
      "locator": "§2(a), proposed §117(a)(1)",
      "excerpt_sha256": "485c3063a686b177a8b4ab10e011bf7a9200c6324672239502e0ed028c3620aa"
    },
    "limit": "House text aggregates by foreign source and calendar year. Indeterminate value also qualifies. Concern-source gifts and waived contracts have no value threshold. Enactment unverified here.",
    "packet_sha256": "917abb2c58e1d7451c721fae636c205437d4a256f860a256fd29636d30fbfdd3"
  },
  "house:119:1:23": {
    "area": "Immigration",
    "measure": "S. 5",
    "question": "On Passage",
    "result": "Passed",
    "action": {
      "event": "house:119:1:23",
      "date": "2025-01-22",
      "stage": "House Clerk roll 23 · header metadata only",
      "kind": "clerk_header",
      "url": "https://clerk.house.gov/Votes/202523",
      "locator": "Roll 23",
      "excerpt_sha256": "a9633e529acb09b74ee9313aa76f7be0266471acdecec57fe2f704ddcc642e08"
    },
    "caveat": {
      "event": "house:119:1:23",
      "date": "2025-01-22",
      "stage": "Senate-engrossed text (ES) before the House",
      "kind": "engrossed_text",
      "url": "https://www.govinfo.gov/content/pkg/BILLS-119s5es/html/BILLS-119s5es.htm",
      "locator": "§2, (1)(E) and (3)",
      "excerpt_sha256": "8a2e8e8221fcdb493fad38545583f0166b3f68f6254b0c150dd463949de168d8"
    },
    "limit": "Senate-engrossed text before House. Both conditions apply. Custody depends on existing detention. No individual detention or removal proved.",
    "packet_sha256": "d211f49deb0a6ee61a4b795f8d8838745ea769ea5d19a68f5dd963ad31141034"
  }
}
PIN = '8d66cec42b1f7ccd1a80e4763f5e74ed2741a51ac30b56b677f29cb62ce3590f'


def catalog():
    gate.require(gate.excerpt_pin(CATALOG) == PIN, 'catalog drift')
    return dict(base=BASE, scope=SCOPE, catalog_sha256=PIN, candidates=deepcopy(CATALOG))


def token(x):
    return type(x) is str and x and x == x.strip()


def parse(raw, edition, selection):
    doc = json.loads(raw, object_pairs_hook=gate.unique)
    gate.require(type(doc) is dict and set(doc)=={'edition','routes'} and doc['edition']==edition
                 and type(doc['routes']) is list, 'wrong edition or envelope')
    routes, seen = {}, set()
    for route in doc['routes']:
        gate.require(type(route) is dict and set(route)=={'route','owner','area','findings'}
                     and all(token(route[k]) for k in ('route','owner','area'))
                     and type(route['findings']) is list, 'invalid route')
        key = route['route']
        identity = route['owner'], route['area']
        gate.require(key not in routes and identity not in seen
                     and route['area'] in {r['area'] for r in CATALOG.values()}, 'ambiguous route')
        seen.add(identity)
        findings = {}
        anchors = set()
        for f in route['findings']:
            fields = {'ref','candidate','action_ref','caveat_ref'} if selection else {'ref','action','caveat'}
            gate.require(type(f) is dict and set(f)==fields and token(f['ref'])
                         and f['ref'] not in findings, 'invalid or duplicate finding')
            if selection:
                if f['candidate'] is None:
                    gate.require(f['action_ref'] is None and f['caveat_ref'] is None, 'unbound anchors')
                else:
                    gate.require(token(f['candidate']) and f['candidate'] in CATALOG
                                 and CATALOG[f['candidate']]['area']==route['area'], 'wrong candidate')
                    a,b = f['action_ref'],f['caveat_ref']
                    gate.require(token(a) and token(b) and a!=b and (a,b) not in anchors, 'reused controls')
                    anchors.add((a,b))
            else:
                for slot in gate.SLOTS:
                    gate.validate(f[slot], False)
            findings[f['ref']] = f
        routes[key] = identity, findings
    return routes


def join(edition, pin, selection, observation):
    catalog()
    gate.require(gate.valid_hash(edition) and sha256(selection).hexdigest()==pin, 'wrong input pin')
    selected = parse(selection, edition, True)
    seen = parse(observation, edition, False)
    gate.require(selected and seen.keys() <= selected.keys(), 'scope mismatch')
    result = []
    for route, ((owner, area), rows) in sorted(selected.items()):
        identity, found = seen.get(route, ((owner, area), {}))
        gate.require(identity==(owner, area) and found.keys() <= rows.keys(), 'cross-route observation')
        counts = dict(eligible=0, withheld=0, unknown=0)
        details = []
        for ref, row in sorted(rows.items()):
            candidate = CATALOG.get(row['candidate'])
            checks = {}
            if candidate is None:
                state, reason = 'unknown', 'no reviewed dependency mapping'
            else:
                for slot in gate.SLOTS:
                    need = dict(candidate[slot], visible_ref=row[slot+'_ref'])
                    actual = found.get(ref, {}).get(slot, dict(access='unknown'))
                    checks[slot] = gate.compare(need, actual)
                states = {c['state'] for c in checks.values()}
                state = next(k for k in ('withheld','unknown','eligible') if k in states)
                reason = 'dependency check' if ref in found else 'not observed'
            counts[state] += 1
            details.append(dict(ref=ref, candidate=row['candidate'], state=state, reason=reason, **checks))
        result.append(dict(route=route, area=area, observed_route=route in seen,
                           selected=len(rows), counts=counts, findings=details))
    return dict(edition=edition, selection_sha256=pin, observed_sha256=sha256(observation).hexdigest(),
                catalog_sha256=PIN, scope=SCOPE, routes=result)


class CatalogTest(unittest.TestCase):
    def test_sources(self):
        self.assertEqual(rebuild(), catalog()['candidates'])

    def setUp(self):
        self.selection = dict(edition='a'*64, routes=[])
        self.obs = deepcopy(self.selection)
        for key, c in sorted(CATALOG.items()):
            area = c['area']
            if area in {r['area'] for r in self.selection['routes']}:
                continue
            route = dict(route='sample/'+area, owner='sample', area=area)
            self.selection['routes'].append(dict(route, findings=[
                dict(ref='f',candidate=key,action_ref='a',caveat_ref='b')]))
            self.obs['routes'].append(dict(route, findings=[dict(ref='f',
                action=dict(c['action'],visible_ref='a',access='offline'),
                caveat=dict(c['caveat'],visible_ref='b',access='offline'))]))

    def replay(self):
        raw = json.dumps(self.selection).encode()
        return join('a'*64,sha256(raw).hexdigest(),raw,json.dumps(self.obs).encode())['routes']

    def test_actual_negative_controls(self):
        import test_four_area_query as q
        wrong = {'Education':q.education()[1]['url'], 'Immigration':q.immigration.load()[1]['enrolled']['url'],
                 'Justice':q.packet('Justice')[2]['url'],'Health':q.packet('Health')[2]['url']}
        for r in self.obs['routes']:
            slot=r['findings'][0]['caveat']
            self.assertNotEqual(slot['url'],wrong[r['area']])
            slot['url']=wrong[r['area']]
        for r in self.replay():
            self.assertEqual(r['counts']['withheld'],1)
            self.assertEqual(r['findings'][0]['caveat']['reasons'],['conflict.url'])

    def test_denominator(self):
        self.assertEqual([r['counts']['eligible'] for r in self.replay()], [1]*4)
        self.obs['routes'].pop()
        self.selection['routes'][0]['findings'].append(dict(ref='other',candidate=None,
                                                            action_ref=None,caveat_ref=None))
        self.obs['routes'][1]['findings'][0]['action'] = dict(access='absent')
        link = self.obs['routes'][2]['findings'][0]['caveat']
        link['access']='link_only'
        del link['excerpt_sha256']
        self.selection['routes'].append(dict(route='other', owner='other', area='Health', findings=[]))
        result = self.replay()
        self.assertEqual(sum(r['selected'] for r in result),5)
        self.assertEqual([sum(r['counts'][s] for r in result) for s in ('eligible','withheld','unknown')],[1,2,2])
        self.assertEqual(result[0]['selected'],0)

    def test_shared_context_never_fills_another_route(self):
        for route in deepcopy(self.selection['routes']):
            route.update(owner='second',route='second/'+route['area'])
            self.selection['routes'].append(route)
        result = self.replay()
        self.assertEqual(len(result),8)
        for r in result:
            self.assertEqual(r['counts']['eligible'],int(r['route'].startswith('sample/')))
            self.assertEqual(r['counts']['unknown'],int(r['route'].startswith('second/')))

    def test_isolation(self):
        for key in ('owner','route','area'):
            old=deepcopy(self.obs)
            self.obs['routes'][0][key]='other'
            with self.assertRaises(ValueError):
                self.replay()
            self.obs=old
        self.obs['edition']='b'*64
        with self.assertRaises(ValueError):
            self.replay()
        self.obs['edition']='a'*64
        f=self.selection['routes'][0]['findings']
        f.append(dict(f[0],ref='alias'))
        with self.assertRaises(ValueError):
            self.replay()


if __name__=='__main__':
    if len(sys.argv)==1:
        value=catalog()
    elif len(sys.argv)==5:
        value=join(sys.argv[1],sys.argv[2],Path(sys.argv[3]).read_bytes(),Path(sys.argv[4]).read_bytes())
    else:
        sys.exit(__doc__)
    print(json.dumps(value, ensure_ascii=False, indent=2))
