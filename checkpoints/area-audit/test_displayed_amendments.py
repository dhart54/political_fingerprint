"""Read-only shadow audit. From checkpoints/area-audit, Python 3.11+:
python -B test_displayed_amendments.py
python -B test_displayed_amendments.py EDITION_SHA TRUST_SHA trusted.json OBS_SHA observed.json
Use separately recorded SHA256 of original HTML bytes and both stripped UTF8
files. Verify original locally before capture. Never pass HTML, marks, names,
text, approval or member data. Duplicate keys or unexpected fields fail.

Each file: {"edition":EDITION_SHA,"findings":[...]}. Freeze the selected
amendment scope independently of source availability. A trusted row has
route, ref (opaque SHA256 of route and stable slot), visible (SHA256 of the
visible finding), id (house:Congress:session:roll), measure (118hr277 style),
date (ISO decision date), question (exact Clerk question), version (exact
catalog designation or null), caveat (null or object below). No title matching.
Supply caveat only after independent review of that exact limitation. Supported
object: {"kind":"voice_then_recorded","visible":SHA256 of distinct caveat,
"review":SHA256 of a separate route/ref/edition-bound review receipt}.
Use kind="one_year_and_report" only for the two cumulative proposed
effective-date conditions on 2023 Roll 259. This uses the offered clause,
printed clause and recorded decision, without implying implementation.
Other qualifications remain unreviewed. An empty reviewed scope is allowed.

Observed rows repeat route,ref,visible,id and add sources (object keyed by
print,offer,decision,voice,question). Slots: {"access":"unknown"} or
{"access":"absent"} or {"access":"link_only","url":original HTTPS URL}
or {"access":"offline","url":original HTTPS URL,"locator":exact locator,
"excerpt_sha256":canonical JSON excerpt hash as in test_reader_dependencies}.
Missing observations are unknown. Add caveat (visible caveat SHA256 or null).
Only capture sources actually associated with the selected statement. Do not
fill gaps from the local catalog. Neither file proves its own authenticity.
"""
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

import test_reader_dependencies as dep
import test_amendment_eligibility as eligibility
from test_amendment_eligibility import check, shared

PINS={dep:'c42162af3ecd36be222ee413516d72521118728af50a726fe827f5bc37191d3b',
      eligibility:'e246478d26ea2a34eb2216e131eb15bfaf6d1cb7c11290445ae50630da0fd84f'}
COMMON={'route','ref','visible','id','caveat'}
BASE=('print','offer','decision')
LIMIT=('voice','question','decision')


def fingerprint(value):
    return dep.valid_hash(value) and value!='0'*64


def load(raw,pin,edition,observed):
    check(fingerprint(edition) and sha256(raw).hexdigest()==pin,'input pin')
    data=json.loads(raw.decode('utf8'),object_pairs_hook=dep.unique)
    check(type(data) is dict and set(data)=={'edition','findings'} and data['edition']==edition
          and type(data['findings']) is list,'wrong edition or envelope')
    rows={}
    reviews=set()
    for r in data['findings']:
        check(type(r) is dict and set(r)==COMMON|({'sources'} if observed else
              {'measure','date','question','version'}) and all(fingerprint(r[f]) for f in
              ('route','ref','visible')) and type(r['id']) is str and
              re.fullmatch(r'house:[0-9]{3}:[12]:[1-9][0-9]{0,2}',r['id']),'row fields')
        key=r['route'],r['ref']
        check(key not in rows,'duplicate slot')
        rows[key]=r
        c=r['caveat']
        if observed:
            check((c is None or fingerprint(c)) and type(r['sources']) is dict
                  and set(r['sources'])<=set(shared.ORDER),'observation')
            for s in r['sources'].values():
                check(type(s) is dict and type(s.get('access')) is str,'source')
                mode=s['access']
                if mode in ('unknown','absent'):
                    check(set(s)=={'access'},'ambiguous absence')
                    continue
                fields={'access','url'}
                if mode=='offline':
                    fields.update(('locator','excerpt_sha256'))
                    check(fingerprint(s.get('excerpt_sha256')) and type(s.get('locator')) is str
                          and s['locator'].strip(),'excerpt')
                check(mode in ('link_only','offline') and set(s)==fields and type(s['url']) is str
                      and s['url'].startswith('https://'),'source fields')
        else:
            check(all(type(r[k]) is str and r[k] for k in ('measure','date','question'))
                  and (r['version'] is None or type(r['version']) is str),'identity fields')
            if c is not None:
                check(type(c) is dict and set(c)=={'kind','visible','review'} and
                      c['kind'] in ('voice_then_recorded','one_year_and_report') and fingerprint(c['visible']) and
                      c['visible']!=r['visible'] and fingerprint(c['review']) and
                      c['review'] not in reviews,'caveat review')
                reviews.add(c['review'])
    return rows


def source_state(slot,doc):
    if not slot or slot['access']=='unknown':
        return 'unknown'
    if slot['access']=='absent':
        return 'absent'
    if slot['access']=='link_only':
        return 'link_only'
    if not doc:
        return 'no_local_verifier'
    if (slot['url'],slot['locator'],slot['excerpt_sha256'])!=(
            doc['original_link_only'],doc['locator'],dep.excerpt_pin(doc['excerpt'])):
        return 'conflict'
    return 'exact'


def evaluate(g,r,seen):
    uid=r['id']
    constraints={k:r[k] for k in ('measure','date','question','version') if r[k] is not None}
    v=g.lookup(uid,**constraints)
    docs={s:g.inspect(uid,s,**constraints)['document'] for s in shared.ORDER}
    same=seen is not None and all(seen[k]==r[k] for k in ('id','visible','route','ref'))
    states={s:source_state(seen['sources'].get(s),docs[s]) if same else
            ('identity_conflict' if seen is not None else 'unknown') for s in shared.ORDER}
    sequence=all(docs[k] for k in LIMIT)
    c=r['caveat']
    terms=bool(uid=='house:118:1:259' and all(docs[f] for f in BASE) and
               docs['print']['excerpt']==docs['offer']['excerpt'] and
               '1 year after the date of enactment of this Act, and only on the submission of a report by the Comptroller General' in docs['offer']['excerpt'])
    caveat='unreviewed'
    if c:
        required=BASE if c['kind']=='one_year_and_report' else LIMIT
        if c['kind']=='one_year_and_report' and not terms:
            caveat='unsupported_conditions'
        elif c['kind']=='voice_then_recorded' and not sequence:
            caveat='missing_sequence'
        elif seen is None:
            caveat='unobserved'
        elif not same or c['visible']!=seen['caveat']:
            caveat='visible_conflict'
        elif all(states[k]=='exact' for k in required):
            caveat='source_bound'
        else:
            caveat='unverified_access'
    status='withheld'
    if seen is None or (same and v['state']=='unmatched'):
        status='unknown'
    elif same and v['state']=='local' and all(states[k]=='exact' for k in BASE):
        status='source_bound' if caveat=='source_bound' else ('unknown' if not c else 'withheld')
    return dict(route=r['route'],ref=r['ref'],id=uid,identity=v['state'],
                observed_identity=same if seen is not None else None,
                verified_outcome=v['chamber_outcome_eligible'],local=v['local'],
                local_voice_sequence=sequence,local_one_year_and_report=terms,observed_sources=states,caveat=caveat,status=status)


def audit(edition=None,trust_pin=None,trust=None,obs_pin=None,obs=None):
    for mod,pin in PINS.items():
        check(sha256(Path(mod.__file__).read_bytes()).hexdigest()==pin,'module edition')
    g=eligibility.Guard()
    out=dict(displayed=None,selected=None,counts=None,profile_eligible=False,
             required=['independent_same_edition_owner_proof','operative_scope_review','editorial_permission'])
    if edition is None:
        out.update(state='blocked_missing_edition_manifests',
                   controls_only={k:g.summary()[k] for k in ('local','all_five')})
        return out
    expected=load(trust,trust_pin,edition,False)
    actual=load(obs,obs_pin,edition,True)
    check(actual.keys()<=expected.keys(),'unlisted route or slot')
    rows=[evaluate(g,expected[k],actual.get(k)) for k in sorted(expected)]
    out.update(state='supplied_scope_only',edition=edition,trust=trust_pin,observations=obs_pin,
               selected=len(rows),displayed=sum(x['observed_identity'] is True for x in rows),
               counts={s:sum(x['status']==s for x in rows) for s in ('source_bound','withheld','unknown')},
               findings=rows)
    return out


class ImportTests(unittest.TestCase):
    # Isolated unit probes. No synthetic viewer edition or selected set.
    @classmethod
    def setUpClass(cls):
        cls.g=eligibility.Guard()

    def test_no_capture(self):
        report=audit()
        self.assertIsNone(report['displayed'])
        self.assertIsNone(report['counts'])
        self.assertEqual(report['controls_only']['all_five'],5)

    def test_real_source_collision(self):
        a='house:118:1:259'
        def doc(stage):
            return self.g.inspect(a,stage)['document']
        printed,offer=doc('print'),doc('offer')
        self.assertEqual(printed['excerpt_sha256'],offer['excerpt_sha256'])
        probe=dict(access='offline',locator=printed['locator'],url=printed['original_link_only'],
                   excerpt_sha256=printed['excerpt_sha256'])
        self.assertEqual(source_state(probe,printed),'exact')
        self.assertEqual(source_state(probe,offer),'conflict')
        self.assertEqual(source_state(probe,self.g.inspect('house:118:1:260','print')['document']),'conflict')
        self.assertEqual(source_state(probe,None),'no_local_verifier')
        self.assertEqual(source_state(dict(access='link_only',url=probe['url']),printed),'link_only')
        self.assertEqual(source_state(None,printed),'unknown')

    def test_slot_only(self):
        # Opaque sentinels exercise one slot in memory, never submitted to audit.
        r=dict(route='A',ref='slot',visible='action',id='house:118:1:259',measure='118hr277',
               date='2023-06-14',question=shared.join.six.QUESTION,version='118-108 A10',caveat=dict(visible='limit',kind='voice_then_recorded'))
        obs=dict(route='A',ref='slot',visible='action',id=r['id'],caveat='limit',sources={})
        for f in shared.ORDER:
            d=self.g.inspect(r['id'],f)['document']
            obs['sources'][f]=dict(access='offline',url=d['original_link_only'],
                locator=d['locator'],excerpt_sha256=d['excerpt_sha256'])
        self.assertEqual(evaluate(self.g,r,obs)['status'],'source_bound')
        terms=dict(r,caveat=dict(visible='terms',kind='one_year_and_report'))
        facts=dict(obs,caveat='terms',sources={f:obs['sources'][f] for f in BASE})
        self.assertEqual(evaluate(self.g,terms,facts)['status'],'source_bound')
        self.assertEqual(evaluate(self.g,terms,obs)['status'],'withheld')
        self.assertEqual(evaluate(self.g,dict(terms,id='house:118:1:260',version='118-108 A11'),
                                  dict(facts,id='house:118:1:260'))['caveat'],'unsupported_conditions')
        for delta in (dict(route='B'),dict(id='house:118:1:260'),dict(caveat=None),
                      dict(sources=dict(obs['sources'],voice={'access':'absent'}))):
            self.assertEqual(evaluate(self.g,r,dict(obs,**delta))['status'],'withheld')
        self.assertEqual(evaluate(self.g,dict(r,caveat=None),obs)['status'],'unknown')
        self.assertEqual(evaluate(self.g,dict(r,question='On Passage'),obs)['identity'],'wrong_stage')
        self.assertFalse(evaluate(self.g,dict(r,version='118-108 A11'),obs)['verified_outcome'])
        self.assertEqual(evaluate(self.g,r,None)['status'],'unknown')

    def test_reject_bad_input(self):
        for raw in (b'{}',b'{"edition":"A","edition":"B"}',b'{"edition":"wrong","findings":[]}'):
            with self.assertRaises(ValueError):
                load(raw,sha256(raw).hexdigest(),'a'*64,False)
            with self.assertRaises(ValueError):
                load(raw,'b'*64,'a'*64,True)


if __name__=='__main__':
    args=sys.argv[1:]
    check(len(args) in (0,5),'expected independent edition, trust pin/file and observation pin/file')
    result=audit() if not args else audit(args[0],args[1],Path(args[2]).read_bytes(),
                                         args[3],Path(args[4]).read_bytes())
    print(json.dumps(result,sort_keys=True))
