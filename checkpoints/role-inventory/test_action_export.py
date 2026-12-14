"""Private offline. python -B test_action_export.py OWNER [trusted.json stripped.json]
No files means unavailable. Never pass raw ledgers. Run once per owner.
Trusted file (independent root manifest) has owner, edition (scope/cutoff SHA256),
and pins mapping each supplied lane to its canonical document SHA256.
Stripped file maps lanes to {owner,edition,coverage,rows}. coverage is bounded or
complete within that manifest. No lane means unavailable. See sample() for shape.
Rows are independently owner-attested actions, not name hits or docket context.
receipt hashes the exact owner/action proof, source the stage-specific artifact.
Optional issues lane has the same envelope. Each issue row repeats its exact action
and adds issue, state and proof (hash of that issue disposition). Missing reviews
never imply unjoined. No totals across issues or editions. Output stays local.
"""
from collections import Counter
import hashlib
import json
import re
import sys
import unittest

F, M = 'F000477', 'M001184'
LANES = {'numbered': ('house_question',), 'formal': ('sponsor','cosponsor'),
         'committee': ('offer',)}
STATES = ('certified','unjoined','held','unavailable')
FIELDS = {'action','role','stage','source','receipt','day'}


def check(ok):
    if not ok:
        raise ValueError('unbound edition, identity, source or disposition')


def pin(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def digest(x):
    return isinstance(x,str) and re.fullmatch('[0-9a-f]{64}',x) and x!='0'*64


def token(x):
    return isinstance(x,str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._:/-]*',x)


def key(owner, row):
    return (owner,row['action'],row['role'])


def export(owner, trusted=None, docs=None):
    from datetime import date
    check(owner in (F,M))
    empty = dict(coverage='unavailable', observed=None, denominator=None)
    out = dict(owner=owner, edition=None, lanes={k:empty.copy() for k in (*LANES,'issues')},
               actions=[], next_batch=None)
    if trusted is None and docs is None:
        return out
    check(set(trusted)=={'owner','edition','pins'} and trusted['owner']==owner
          and digest(trusted['edition']) and set(docs)==set(trusted['pins'])<=set(out['lanes']))
    out['edition'] = trusted['edition']
    ledger = {}
    reviews = {}
    for lane in (*LANES,'issues'):
        if lane not in docs:
            continue
        doc = docs[lane]
        check(set(doc)=={'owner','edition','coverage','rows'} and doc['owner']==owner
              and doc['edition']==out['edition'] and doc['coverage'] in ('bounded','complete')
              and isinstance(doc['rows'],list) and pin(doc)==trusted['pins'][lane])
        seen = set()
        for r in doc['rows']:
            check(set(r)==(FIELDS if lane!='issues' else FIELDS|{'issue','state','proof'}))
            k = key(owner,r)
            if lane=='issues':
                check(k in ledger and all(r[f]==ledger[k][f] for f in FIELDS)
                      and token(r['issue']) and r['state'] in STATES and digest(r['proof']))
                pair = (k,r['issue'])
                decision = (r['state'],r['proof'])
                check(reviews.setdefault(pair,decision)==decision)
                seen.add(pair)
                continue
            check(r['role'] in LANES[lane] and token(r['action']) and token(r['stage'])
                  and digest(r['receipt']) and digest(r['source'])
                  and date.fromisoformat(r['day']).isoformat()==r['day'])
            pattern = {'numbered':r'house:(118|119):[12]:[1-9][0-9]*',
                       'formal':r'(118|119)(hr|s|hres|sres|hjres|sjres|hconres|sconres)[1-9][0-9]*',
                       'committee':r'committee:(118|119):[A-Z0-9]+:[0-9]+:[a-z0-9]+:[A-Za-z0-9_-]+:[0-9]+'}
            check(re.fullmatch(pattern[lane],r['action']))
            check(ledger.setdefault(k,r)==r)
            seen.add(k)
        out['lanes'][lane] = dict(coverage=doc['coverage'],observed=len(seen),
            denominator=len(seen) if doc['coverage']=='complete' else None, sha256=pin(doc))
    linked = {k:{} for k in ledger}
    gaps = {}
    for (k,issue),(state,proof) in sorted(reviews.items()):
        linked[k][issue] = dict(state=state,proof=proof)
        if state=='unjoined':
            gaps.setdefault(k,[]).append(issue)
    out['actions'] = [dict(ledger[k],key=k,issues=linked[k] if linked[k] else None)
                      for k in sorted(ledger)]
    if 'issues' in docs:
        out['next_batch'] = [dict(key=k,issues=v) for k,v in gaps.items()]
        counts = Counter(s for s,_ in reviews.values())
        out['lanes']['issues']['observed_by_state'] = {s:counts[s] for s in STATES}
        out['lanes']['issues']['actions_without_review'] = sum(not v for v in linked.values())
    return out


def sample(owner, **lanes):
    # SYNTHETIC envelopes only. Never derive production trust from a file being tested.
    edition = pin('synthetic scope')
    docs = {k:dict(owner=owner,edition=edition,coverage='bounded',rows=v) for k,v in lanes.items()}
    return dict(owner=owner,edition=edition,pins={k:pin(v) for k,v in docs.items()}), docs


class Projection(unittest.TestCase):
    def test_public_controls(self):
        import test_transport_episode as t
        import test_role_source_pair as pair
        offers = t.query(F,t.BILL,t.retained(),[t.docket.PERSON])['offers']
        rows = [dict(action='committee:'+':'.join(x['key'][:5]+[x['key'][6]]),role='offer',
                day=x['meeting_date'],stage='ANS',source=x['extract_sha256'],receipt=pin(x))
                for x in offers]
        a = pair.inspect_case('A',F,'Evidence',pair.health.KEY,pair.health.READ)
        b = pair.inspect_case('B',M,'Evidence',pair.ITEM,pair.READ)
        self.assertEqual(b['personal_actions'],[])
        role, = a['personal_actions']
        sponsor = dict(action=role['measure'],role=role['role'],stage='IH',day=role['date'],
                       source=a['excerpt_sha256'],receipt=pin(role))
        out = export(F,*sample(F,committee=rows+rows,formal=[sponsor]))
        self.assertEqual(len(out['actions']),6)
        self.assertEqual(out['lanes']['committee']['observed'],5)
        self.assertIsNone(out['lanes']['numbered']['observed'])
        self.assertIsNone(out['next_batch'])
        self.assertEqual(sum(x['disposition']=='voice_not_agreed' for x in offers),3)

    def test_join(self):
        r = dict(action='house:119:1:232',stage='amendment',day='2025-09-03',
                 role='house_question',source=pin('fixture'),receipt=pin('synthetic owner'))
        i = dict(r,issue='one',state='unjoined',proof=pin('gap'))
        j = dict(i,issue='two',state='held',proof=pin('hold'))
        out = export(F,*sample(F,numbered=[r,r],issues=[i,j,i]))
        self.assertEqual(len(out['actions']),1)
        self.assertEqual(out['next_batch'],[dict(key=key(F,r),issues=['one'])])
        self.assertNotEqual(key(M,r),key(F,r))
        self.assertEqual(out['lanes']['issues']['observed_by_state'],
                         dict(certified=0,unjoined=1,held=1,unavailable=0))
        absent = dict(i,state='unavailable',proof=pin('missing archive'))
        done = dict(j,state='certified',proof=pin('joined'))
        alt = export(F,*sample(F,numbered=[r],issues=[absent,done]))
        self.assertEqual(alt['next_batch'],[])
        self.assertEqual(alt['lanes']['issues']['observed_by_state']['unavailable'],1)
        self.assertEqual(alt['actions'][0]['key'],out['actions'][0]['key'])
        for bad in [dict(j,stage='passage'),dict(j,receipt=pin('peer')),dict(j,source=pin('later')),
                    dict(i,state='certified'),dict(i,extra=True)]:
            with self.assertRaises(ValueError):
                export(F,*sample(F,numbered=[r],issues=[i,bad]))
        with self.assertRaises(ValueError):
            export(F,*sample(F,committee=[r]))
        self.assertEqual(export(F,*sample(F,numbered=[r],issues=[]))['next_batch'],[])

    def test_absence_and_pins(self):
        self.assertIsNone(export(M)['lanes']['formal']['observed'])
        t,d = sample(F,formal=[])
        self.assertIsNone(export(F,t,d)['lanes']['formal']['denominator'])
        d['formal']['coverage']='complete'
        with self.assertRaises(ValueError):
            export(F,t,d)
        t['pins']['formal']=pin(d['formal'])
        self.assertEqual(export(F,t,d)['lanes']['formal']['denominator'],0)
        with self.assertRaises(ValueError):
            export(M,t,d)
        d['formal']['edition']=pin('later')
        t['pins']['formal']=pin(d['formal'])
        with self.assertRaises(ValueError):
            export(F,t,d)


if __name__=='__main__':
    from pathlib import Path
    owner,*files=sys.argv[1:]
    check(len(files) in (0,2))
    print(json.dumps(export(owner,*(json.loads(Path(p).read_bytes()) for p in files)),sort_keys=True))
