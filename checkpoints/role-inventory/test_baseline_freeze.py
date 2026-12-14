"""Offline per-owner, per-issue freeze. Python 3.11+, stdlib only at runtime.
python -B test_baseline_freeze.py --example trust|displayed|inventory
python -B test_baseline_freeze.py --sources  # separate public control replay
python -B test_baseline_freeze.py TRUST_SHA256 trust.json displayed.json [inventory.json]
python -B -m unittest test_baseline_freeze   # with archived repository controls

Run separately for each owner and issue. Only opaque identifiers and hashes.
The example is synthetic. Never mint trust from the observations under test.
The custodian pins trust.json out of band. Its reader is the SHA256 of original
reader bytes, display and inventory are raw SHA256 of independent stripped files.
edition is the separately authenticated evidence manifest digest (or null).
roster is the canonical digest of sorted expected finding IDs from the upstream
review queue, not from exported candidates. complete means externally attested
coverage of this bounded scope only. Null inventory/roster means unavailable.
Do not mix reader editions or promote a later capture by copying an edition ID.

Both envelopes bind owner, issue, edition. Each row repeats this binding, plus
stable ID, exact statement and caveat digests (hash the visible UTF-8 strings),
mechanism family, material scope proof digest, and a list of all dependencies.
Each dependency carries action, stage, role, exact action-source receipt and
limitation-source receipt hashes, actor and actor-specific proof. The source
receipts pin original URLs, versions, locators and extracts. Actor proof binds
the exact owner, action, date, stage and role. Shared context has no actor.
Unverified roles use 'unknown'. Use null for missing proofs. Keep the visible
raw role label in the lead digest. Inventory rows add explicit state, reason
code and review digest. A verified role alone never fills a missing operation.
All membership and semantic attestations remain the independent issuer's job.

Blind comparison: only for ready scopes. A separate facilitator resolves frozen
digests to reviewed, anonymized material, strips incumbent status and IDs,
shuffles within each owner, groups families, and seals each answer before
comparing. Retain ties and abstentions. No score or display permission here.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest


def require(value, why):
    if not value:
        raise ValueError(why)


def raw(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def digest(data):
    return sha256(data).hexdigest()


def pin(value):
    return digest(raw(value))


def valid(x):
    return type(x) is str and x!='0'*64 and bool(re.fullmatch('[a-f0-9]{64}',x))


def token(x):
    return type(x) is str and bool(re.fullmatch('[a-zA-Z0-9][A-Za-z0-9_.:/-]*',x))


def decode(blob):
    def unique(pairs):
        obj={}
        for k,v in pairs:
            require(k not in obj,'duplicate JSON key')
            obj[k]=v
        return obj
    return json.loads(blob,object_pairs_hook=unique)


SCOPE={'edition','owner','issue'}
ROW=SCOPE|{'id','lead','caveat','family','operation','dependencies'}
DEP={'action','stage','role','source','limit_source','actor','actor_proof'}
STATES=('eligible','excluded','unknown')


def validate(row, scope, review=False):
    extra={'state','reason','review'} if review else set()
    require(type(row) is dict and set(row)==ROW|extra and
            all(row[k]==scope[k] for k in SCOPE),'row scope or schema conflict')
    require(token(row['id']) and token(row['family']) and valid(row['lead'])
            and all(row[k] is None or valid(row[k]) for k in ('operation','caveat')),
            'invalid lead or proof')
    deps=row['dependencies']
    require(type(deps) is list,'missing dependency list')
    seen=set()
    missing=set()
    for d in deps:
        require(type(d) is dict and set(d)==DEP and
                all(token(d[k]) for k in ('action','stage','role')), 'dependency schema')
        key=d['action'],d['stage'],d['role']
        require(key not in seen,'duplicate dependency')
        seen.add(key)
        for k in ('source','limit_source','actor_proof'):
            require(d[k] is None or valid(d[k]),'bad source proof')
        if d['role'] in ('shared','unknown'):
            require(d['actor'] is None and d['actor_proof'] is None,'borrowed attribution')
            if d['role']=='unknown':
                missing.add('identity')
        else:
            require(d['role'] in ('recorded','offered','presented','sponsor','cosponsor','original_cosponsor')
                    and d['actor']==scope['owner'],'foreign or unsupported role')
            if not d['actor_proof']:
                missing.add('identity')
        for k in ('source','limit_source'):
            if not d[k]:
                missing.add(k)
    if not deps:
        missing.add('dependencies')
    for k in ('operation','caveat'):
        if not row[k]:
            missing.add(k)
    if review:
        require(row['state'] in STATES and token(row['reason']) and
                (valid(row['review']) or (row['state']=='unknown' and row['review'] is None)),
                'unreviewed decision')
    return sorted(missing)


def freeze(trust_pin, trust_bytes, displayed, inventory=None):
    require(digest(trust_bytes)==trust_pin,'wrong trust manifest')
    t=decode(trust_bytes)
    require(type(t) is dict and set(t)==SCOPE|{'reader','display','inventory','roster','complete'}
            and token(t['owner']) and token(t['issue']) and valid(t['reader'])
            and type(t['complete']) is bool and t['display']==digest(displayed)
            and all(t[k] is None or valid(t[k]) for k in ('inventory','edition','roster')),
            'untrusted baseline')
    scope={k:t[k] for k in SCOPE}
    d=decode(displayed)
    require(type(d) is dict and set(d)==SCOPE|{'reader','route','baseline'}
            and all(d[k]==t[k] for k in SCOPE|{'reader'}) and token(d['route']),
            'wrong display owner, route binding or edition')
    lead=d['baseline']
    missing=validate(lead,scope)
    out=dict(scope=scope,reader=t['reader'],route=d['route'],baseline=lead,
             baseline_missing=missing,trust_sha256=trust_pin,counts=None,
             dispositions=None,roster_verified=False,blind_ready=False,
             displacement=None,blocks=[])
    blocks=out['blocks']
    if not t['edition']:
        blocks.append('unattested_evidence_edition')
    if missing:
        blocks.append('incomplete_baseline')
    if inventory is None or not t['inventory'] or not t['edition']:
        blocks.append('inventory_missing_or_unbound')
        return out
    require(digest(inventory)==t['inventory'],'wrong inventory digest')
    c=decode(inventory)
    require(type(c) is dict and set(c)==SCOPE|{'rows'} and all(c[k]==v for k,v in scope.items())
            and type(c['rows']) is list,'wrong inventory scope')
    rows={}
    for row in c['rows']:
        gaps=validate(row,scope,True)
        key=row['id']
        require(key not in rows,'duplicate candidate')
        if key==lead['id']:
            require({k:row[k] for k in ROW}==lead,'baseline changed')
        rows[key]=dict(state=row['state'],reason=row['reason'],missing=gaps,
                       family=row['family'],record_pin=pin(row))
    out['roster_verified']=t['roster']==pin(sorted(rows))
    if not out['roster_verified'] or not t['complete']:
        blocks.append('partial_scope')
    if lead['id'] not in rows or rows[lead['id']]['state']!='eligible':
        blocks.append('baseline_not_reconciled')
    if any(r['state']=='eligible' and r['missing'] for r in rows.values()):
        blocks.append('unsupported_eligibility')
    if any(r['state']=='unknown' for r in rows.values()):
        blocks.append('unresolved_candidates')
    out['dispositions']=dict(sorted(rows.items()))
    out['counts']={s:sum(r['state']==s for r in rows.values()) for s in STATES}
    groups={}
    seen={}
    for row in c['rows']:
        record=rows[row['id']]
        if record['state']!='eligible' or record['missing']:
            continue
        evidence=pin(sorted({d['action'] for d in row['dependencies']}))
        require(evidence not in seen,'duplicate evidence under another ID')
        seen[evidence]=row['id']
        groups.setdefault(row['family'],[]).append(row['id'])
    if len(seen)<2:
        blocks.append('no_independent_alternative')
    out['blind_ready']=not blocks
    if not blocks:
        out['groups']={k:sorted(v) for k,v in sorted(groups.items())}
    return out


def example(owner='sampleA'):
    """Synthetic interfaces only. No relationship to a real selected lead."""
    scope=dict(owner=owner,issue='sample',edition=pin('fixture-manifest'))
    def item(i,role,state,reason):
        proof=role not in ('shared','unknown')
        dep=dict(action='event'+i,stage='sample-stage',role=role,source=pin(['source',i]),
                 limit_source=pin(['limit',i]),actor=owner if proof else None,
                 actor_proof=pin([owner,i,role]) if proof else None)
        return dict(scope,id=i,lead=pin(['lead',i]),caveat=pin(['caveat',i]),
                    family='group'+i,operation=pin(['operation',i]) if state=='eligible' else None,
                    dependencies=[dep],state=state,reason=reason,review=pin([owner,i,state]))
    rows=[item('a','shared','eligible','verified_law'),
          item('b','offered','eligible','exact_offer_and_withdrawal'),
          item('c','sponsor','excluded','introduction_only'),
          item('d','unknown','unknown','missing_identity')]
    d=dict(scope,reader=pin('fixture-reader'),route=owner+'/sample',
           baseline={k:deepcopy(rows[0][k]) for k in ROW})
    c=dict(scope,rows=rows)
    t=dict(scope,reader=d['reader'],display=pin(d),inventory=pin(c),
           roster=pin(['a','b','c','d']),complete=False)
    return t,d,c


def pair_ready(left,right):
    """Only for two results just returned by freeze. Never combine inventories."""
    a,b=left['scope'],right['scope']
    return (left['blind_ready'] and right['blind_ready'] and
            a['owner']!=b['owner'] and a['issue']==b['issue'] and
            a['edition']==b['edition'] and left['reader']==right['reader'] and
            left['route']!=right['route'])


def sources():
    """Reconcile prior reviewed controls to native records. No viewer or queue."""
    import test_relevance_counter as prior
    base=prior.base
    base.inv.pinned(Path(prior.__file__),
                    '6d5c97b3a557a60e90dab842d22556e64f99aec7c8e6efab4379947d89702d3c')
    registry=prior.development()
    a,weak,shared,b,c,docket=registry.values()
    held=base.held
    hit=held.retrieve(held.F,held.transport.archive(),[held.transport.PERSON])['fact']
    _,_,meeting,bill,stage,actor,number,_=hit['key']
    require((f'{bill}:{meeting}:{number}',stage,actor,hit['role'],hit['disposition'])==
            (a.key,a.stage,held.F,a.role,a.limit) and hit['date']=='2026-05-21','offer')
    health=base.health
    _,detail=health.evidence(health.F,health.INDEX)
    intro=health.source(health.F,detail,health.INTRO)
    require(health.INDEX==(held.F,weak.key,'2026-02-26',weak.stage,weak.role,intro['original'])
            and weak.operation is None,'role only')
    prints=json.loads(base.inv.pinned(base.inv.HERE/'prints.json',base.inv.PRINTS))
    records={}
    for item in (b,c):
        x=base.inv.introduced(item.key,prints[item.key])
        require(x['key']==item.key and x['stage']==item.stage and
                ((item.role=='sponsor' and x['sponsor']==held.M) or
                 (item.role=='original cosponsor' and held.M in (x['cosponsors'] or []))),
                'introduced role')
        records[item.key]=[x['day'],item.stage,item.role,x['sha256'],item.family,item.limit]
    require(shared.owner is None and shared.role is None and docket.owner is None,'context')
    return dict(display=None,edition=None,inventory_counts=None,blind_ready=False,
                controls={held.F:{a.key:[hit['date'],stage,a.role,hit['text_sha256'],a.limit],
                                  weak.key:[health.INDEX[2],weak.stage,weak.role,
                                            intro['excerpt_sha256'],'role history only']},
                          held.M:records},
                shared={shared.key:[base.LAW,base.TRIGGER,shared.limit]},
                identity_held=docket.key)


class FreezeTest(unittest.TestCase):
    @staticmethod
    def run_fixture(t,d,c):
        # Synthetic issuer only. Re-pin intentional adversarial inputs to test
        # semantic guards even when outer digests pass.
        t=dict(t,display=pin(d),inventory=pin(c))
        return freeze(pin(t),raw(t),raw(d),raw(c))

    def bounded(self,owner):
        t,d,c=example(owner)
        c['rows'].pop()
        t.update(complete=True,roster=pin(['a','b','c']))
        return t,d,c

    def test_absent_partial_and_unknown(self):
        t,d,c=example()
        result=freeze(pin(t),raw(t),raw(d))
        self.assertIsNone(result['counts'])
        self.assertEqual(result['baseline'],d['baseline'])
        self.assertFalse(result['blind_ready'])
        result=self.run_fixture(t,d,c)
        self.assertEqual(result['counts'],dict(eligible=2,excluded=1,unknown=1))
        self.assertIn('unresolved_candidates',result['blocks'])
        self.assertNotIn('groups',result)
        c['rows'].pop()
        t['complete']=True
        self.assertIn('partial_scope',self.run_fixture(t,d,c)['blocks'])
        t['edition']=d['edition']=d['baseline']['edition']=None
        self.assertIsNone(self.run_fixture(t,d,c)['counts'])

    def test_scope_and_provenance(self):
        for k,v in [('edition',pin('other')),('owner','other'),('issue','other')]:
            t,d,c=example()
            c['rows'][1][k]=v
            with self.assertRaises(ValueError):
                self.run_fixture(t,d,c)
        for k,v in [('stage','later'),('actor','peer'),('source',pin('later')),
                    ('limit_source',pin('wrong')),('role','unknown')]:
            t,d,c=example()
            c['rows'][0]['dependencies'][0][k]=v
            with self.assertRaises(ValueError):
                self.run_fixture(t,d,c)
        t,d,c=example()
        c['rows'][0]['caveat']=pin('changed')
        with self.assertRaises(ValueError):
            self.run_fixture(t,d,c)
        with self.assertRaises(ValueError):
            freeze(pin(t),raw(t),raw(d),raw(c))
        with self.assertRaises(ValueError):
            freeze(pin(t),raw(t),raw(d)+b' ')

    def test_weak_or_borrowed(self):
        t,d,c=self.bounded('sampleA')
        c['rows'][2]['state']='eligible'
        self.assertIn('unsupported_eligibility',self.run_fixture(t,d,c)['blocks'])
        for k,v in [('actor_proof',None),('limit_source',None),('source',None)]:
            t,d,c=self.bounded('sampleA')
            c['rows'][1]['dependencies'][0][k]=v
            self.assertFalse(self.run_fixture(t,d,c)['blind_ready'])
        c['rows'][1]['dependencies'][0]['actor']='sampleB'
        with self.assertRaises(ValueError):
            self.run_fixture(t,d,c)

    def test_shared_and_independent(self):
        left=self.run_fixture(*self.bounded('sampleA'))
        right=self.run_fixture(*self.bounded('sampleB'))
        self.assertTrue(pair_ready(left,right))
        self.assertFalse(pair_ready(left,left))
        self.assertEqual(left['baseline']['dependencies'],right['baseline']['dependencies'])
        self.assertIsNone(left['displacement'])
        self.assertEqual(left['groups'],{'groupa':['a'],'groupb':['b']})
        self.assertFalse(pair_ready(left,self.run_fixture(*example('sampleB'))))
        t,d,c=self.bounded('sampleB')
        t['reader']=d['reader']=pin('other')
        self.assertFalse(pair_ready(left,self.run_fixture(t,d,c)))
        c['rows'][1].update(state='excluded',reason='out_of_scope')
        self.assertIn('no_independent_alternative',self.run_fixture(t,d,c)['blocks'])

    def test_repeated_action(self):
        t,d,c=self.bounded('sampleA')
        copy=deepcopy(c['rows'][1])
        c['rows'].append(copy)
        with self.assertRaises(ValueError):
            self.run_fixture(t,d,c)
        copy['id']='alias'
        copy['dependencies'][0]['source']=pin('copy')
        with self.assertRaises(ValueError):
            self.run_fixture(t,d,c)

    def test_archived_dependencies_without_display_or_edition(self):
        import test_relevance_counter as prior
        known=prior.development()
        actual=sources()
        for actor,controls in actual['controls'].items():
            for key,record in controls.items():
                item=known[key]
                # Validate reference shape against replayed evidence, without
                # minting a reviewed inventory, baseline or editorial permission.
                scope=dict(owner=actor,issue='reference',edition=None)
                dep=dict(action=key,stage=record[1],role=record[2].replace(' ','_'),actor=actor,
                         actor_proof=pin([actor,key,record]),source=record[3],
                         limit_source=pin([key,record[3],item.limit]))
                ref=dict(scope,id=key,lead=pin([key,item.role]),family=pin(item.family),
                         caveat=pin(item.limit),dependencies=[dep],
                         operation=pin(item.operation) if item.operation else None)
                self.assertEqual(validate(ref,scope),['operation'] if key=='119hr7733' else [])
                with self.assertRaises(ValueError):
                    validate(dict(ref,owner='peer'),dict(scope,owner='peer'))

    def test_native_controls(self):
        s=sources()
        self.assertEqual(s['identity_held'],'118hr2640:115787:6')
        self.assertIsNone(s['inventory_counts'])
        self.assertFalse(s['blind_ready'])


if __name__=='__main__':
    args=sys.argv[1:]
    if args==['--sources']:
        print(json.dumps(sources(),indent=2))
    elif len(args)==2 and args[0]=='--example':
        sys.stdout.buffer.write(raw(dict(zip(('trust','displayed','inventory'),example()))[args[1]]))
    elif len(args) in (3,4):
        print(json.dumps(freeze(args[0],*(Path(p).read_bytes() for p in args[1:])),
                         sort_keys=True,indent=2))
    else:
        raise SystemExit(__doc__)
