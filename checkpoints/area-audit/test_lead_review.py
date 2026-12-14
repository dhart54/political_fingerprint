"""Bounded Justice review, no reranking. Run in checkpoints/area-audit:
python -B test_lead_review.py                # real source readiness only
python -B test_lead_review.py --contract     # synthetic interface example
python -B test_lead_review.py ROOT_SHA private-directory

ROOT_SHA independently pins exact bytes of root.json with reader, edition,
scope (digest of frozen inclusion/window specification), and owners mapping
each owner to {trust,receipts,order} raw file hashes. Under each owner ID
use trust.json, displayed.json and inventory.json from test_baseline_freeze
(issue Justice). order.json = upstream ranked IDs before display, including
every eligible row exactly once. receipts.json = independent reviewer records,
one per admitted row. See --contract for exact shape. Use opaque IDs only.
proof is the independently attested actor receipt digest for this precise
dated interaction, never a direction. Finding binds statement and limitation
to that proof via the canonical row hash. The reviewer must independently
verify semantic scope and actor before sealing, including no component-level
attribution on whole-bill passage. Never generate trust from test outputs.
Use null order/receipts hashes for unavailable files. Missing trust/display
blocks. No other files opened. A narrow full roster does not certify any
wider population. Review readiness is not a decision or permission to edit.
"""
from pathlib import Path
import json
import sys
import unittest
import test_amendment_slots as slots
import test_release_catalog as catalog
import test_question_admission as questions

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'role-inventory'
sys.path.insert(0,str(BASE))
try:
    import test_baseline_freeze as f
finally:
    sys.path.pop(0)

OWNERS=slots.OWNERS
LAW='house:118:2:220'
EDIT=slots.J
RULE='house:119:1:188'
SCOPE=('reader','edition','scope')
FILES=('trust','receipts','order')
require=f.require


def sources():
    for module,pin in [(f,'4c3b7f2f4f2931875c766c97be3ffbe52a18f5462ee8fd3902001994622449a5'),
            (catalog,'bee4f44f5a46534e485a75ec52fd2420984e29d12b416f4dfe72f22f5b555cd6'),
            (slots,'8068ce235bee6080e29202b2f53d07b3d8ad00f3d4c6ede4bcf4c314d383cd85'),
            (questions,'3729fed9043f7c9289bc1368a34244bbca6ea4b41de1e7fee77c1ad7a8616173')]:
        require(f.digest(Path(module.__file__).read_bytes())==pin,'wrong controls')
    p=catalog.catalog()['candidates'][LAW]
    require(p['area']=='Justice' and p['caveat']['event']=='PL118-71' and
            p['action']['kind']=='clerk_header' and p['result']=='Passed','wrong oversight scope')
    docs={d['stage']:d for d in slots.evidence()[EDIT]['docs']}
    require(questions.CONTROL[RULE][3]=='rule_amendment','wrong negative')
    return {
        LAW:dict(stage='passage',date=p['action']['date'],family='oversight',
            source=f.pin(p['action']),limit_source=f.pin(p['caveat']),operation=p['packet_sha256'],
            limit=p['limit']),
        EDIT:dict(stage='amendment',date=slots.justice.DATE,family='applicability',
            source=f.pin([docs[k] for k in ('header','resume','decision')]),
            limit_source=f.pin([docs[k] for k in ('print','offer','base')]),operation=f.pin(docs),
            limit='Proposed joint certification condition rejected. Passage was separate.')}


def unavailable():
    return dict(source_controls=sources(),procedural_negative=RULE,
        owners={o:dict(preselection_count=None,assessed_leads=None,blocks=[
            'no_pinned_display_lead','no_same_edition_preselection_roster',
            'no_independent_actor_and_scope_receipts','no_frozen_order']) for o in OWNERS},
        pair_ready=False,ranking_change=None)


def receipt(row,scope,meta):
    dep=row['dependencies'][0]
    return dict(finding=f.pin(row),scope=scope,owner=row['owner'],edition=row['edition'],
                action=dep['action'],date=meta['date'],role='recorded',proof=dep['actor_proof'])


def reason(row,issuer,scope,known):
    deps=row['dependencies']
    if len(deps)!=1:
        return 'outside_single_action_scope'
    d=deps[0]
    if questions.CONTROL.get(d['action'],[None]*4)[3] in ('rule','rule_amendment','recommit'):
        return 'procedure_only'
    k=known.get(d['action'])
    if not k:
        return 'unreviewed_instrument'
    if any(k[x]!=d[x] for x in ('stage','source','limit_source')) or any(
            row[x]!=k[x] for x in ('family','operation')):
        return 'source_or_scope_conflict'
    if d['role']=='shared':
        return 'context_only'
    if d['role']!='recorded' or d['actor']!=row['owner'] or not f.valid(d['actor_proof']):
        return 'unverified_actor'
    if not f.valid(row['caveat']) or not f.valid(row['review']):
        return 'missing_review'
    if issuer!=receipt(row,scope,k):
        return 'missing_or_conflicting_attestation'
    return 'reviewable'


def one(o,root,files,known):
    pins=root['owners'][o]
    require(type(pins)==dict and set(pins)==set(FILES) and
            all(v is None or f.valid(v) for v in pins.values()),'file contract')
    if not pins['trust'] or not {'trust','displayed'}<=files.keys():
        return dict(ready=False,blocks=['missing_baseline'],preselection_count=None),None,set()
    z=f.freeze(pins['trust'],files['trust'],files['displayed'],files.get('inventory'))
    require(z['scope']==dict(owner=o,issue='Justice',edition=root['edition'])
            and z['reader']==root['reader'],'owner or edition')
    blocks=z['blocks'][:]
    out=dict(ready=False,blocks=blocks,preselection_count=None,counts=z['counts'])
    if z['counts'] is None:
        return out,z,set()
    def verified(name):
        if pins[name] is None or name not in files:
            blocks.append('missing_'+name)
            return None
        require(f.digest(files[name])==pins[name],'wrong independent pin')
        return f.decode(files[name])
    rows=f.decode(files['inventory'])['rows']
    eligible={r['id']:r for r in rows if r['state']=='eligible'}
    out['preselection_count']=len(rows)
    order=verified('order')
    signed=verified('receipts')
    if order is not None:
        require(type(order)==list and all(f.token(i) for i in order)
                and sorted(order)==sorted(eligible),'rank roster')
        if not order or order[0]!=z['baseline']['id']:
            blocks.append('display_order_disagreement')
    if signed is not None:
        require(type(signed)==dict and signed.keys()<=eligible.keys(),'unknown receipt')
    if order is None or signed is None:
        return out,z,set()
    reasons={i:reason(eligible[i],signed.get(i),root['scope'],known) for i in order}
    out['ordered_review']=list(reasons.items())
    if any(v!='reviewable' for v in reasons.values()):
        blocks.append('unsupported_eligible_row')
    proofs=[signed[i]['proof'] for i,v in reasons.items() if v=='reviewable']
    if len(set(proofs))!=len(proofs):
        blocks.append('reused_actor_proof')
    out['ready']=not blocks
    return out,z,set(proofs)


def audit(pin,blob,pack):
    require(f.digest(blob)==pin,'wrong root pin')
    root=f.decode(blob)
    require(type(root)==dict and set(root)==set(SCOPE)|{'owners'} and all(f.valid(root[k]) for k in SCOPE)
            and type(root['owners'])==dict and set(root['owners'])==set(OWNERS),'pair scope')
    known=sources()
    a,b=(one(o,root,pack.get(o,{}),known) for o in OWNERS)
    overlap=bool(a[2]&b[2])
    return dict(owners=dict(zip(OWNERS,(a[0],b[0]))),reused_actor_proof=overlap,
                pair_ready=a[0]['ready'] and b[0]['ready'] and not overlap and f.pair_ready(a[1],b[1]),
                ranking_change=None)


def run(pin,path):
    path=Path(path)
    def read(p):
        require(p.is_file() and not p.is_symlink(),'expected stripped file')
        return p.read_bytes()
    blob=read(path/'root.json')
    require(f.digest(blob)==pin,'wrong root pin')
    root=f.decode(blob)
    def load(o):
        files={}
        pins=root['owners'][o]
        for name in ('trust','displayed','inventory','order','receipts'):
            if name!='trust' and 'trust' not in files:
                return files
            if name=='inventory' and not f.decode(files.get('trust',b'{}')).get('inventory'):
                continue
            if name in FILES and not pins.get(name):
                continue
            p=path/o/(name+'.json')
            if p.is_file():
                expected=pins[name] if name in FILES else f.decode(files['trust'])[
                    'display' if name=='displayed' else 'inventory']
                files[name]=read(p)
                require(f.digest(files[name])==expected,'wrong stripped file')
        return files
    return audit(pin,blob,{o:load(o) for o in OWNERS})


def example():
    known=sources()
    root=dict(reader=f.pin('synthetic reader'),edition=f.pin('synthetic evidence'),
              scope=f.pin('synthetic two-episode scope'),owners={})
    pack={}
    for o in OWNERS:
        scope=dict(owner=o,issue='Justice',edition=root['edition'])
        rows=[]
        for action,k in known.items():
            dep=dict(action=action,role='recorded',stage=k['stage'],actor=o,
                     actor_proof=f.pin(['synthetic',o,action]),source=k['source'],limit_source=k['limit_source'])
            rows.append(dict(scope,id=k['family'],family=k['family'],lead=f.pin(['same theme',action]),
                operation=k['operation'],dependencies=[dep],caveat=f.pin(k['limit']),state='eligible',
                reason='fixture',review=f.pin(['synthetic',o,k])))
        display=dict(scope,reader=root['reader'],route='test-'+o,
                     baseline={k:rows[0][k] for k in f.ROW})
        inv=dict(scope,rows=rows)
        trust=dict(scope,reader=root['reader'],display=f.pin(display),inventory=f.pin(inv),
                   roster=f.pin(sorted(r['id'] for r in rows)),complete=True)
        pack[o]=dict(trust=trust,displayed=display,inventory=inv,order=[r['id'] for r in rows],
                     receipts={r['id']:receipt(r,root['scope'],known[r['dependencies'][0]['action']]) for r in rows})
        root['owners'][o]={k:f.pin(pack[o][k]) for k in FILES}
    return root,pack


def trial(root,pack):
    return audit(f.pin(root),f.raw(root),{o:{k:f.raw(v) for k,v in d.items()} for o,d in pack.items()})


class Review(unittest.TestCase):
    def test_shared(self):
        root,pack=example()
        r=trial(root,pack)
        self.assertTrue(r['pair_ready'])
        self.assertIsNone(r['ranking_change'])
        del pack[OWNERS[1]]
        self.assertEqual(trial(root,pack)['owners'][OWNERS[0]],r['owners'][OWNERS[0]])
        self.assertFalse(trial(root,pack)['pair_ready'])
        self.assertIsNone(unavailable()['owners'][OWNERS[0]]['preselection_count'])

    def test_rank_and_ownership(self):
        a,b=OWNERS
        for mode in ('procedure','unknown','peer','stage','reorder','missing','partial','context','edition','held'):
            root,pack=example()
            d=pack[a]
            r=d['inventory']['rows'][1]
            dep=r['dependencies'][0]
            if mode=='procedure': dep['action']=RULE
            if mode=='unknown': dep.update(role='unknown',actor=None,actor_proof=None)
            if mode=='context': dep.update(role='shared',actor=None,actor_proof=None)
            if mode=='peer': d['receipts'][r['id']]=pack[b]['receipts'][r['id']]
            if mode=='stage': dep['stage']='passage'
            if mode=='reorder': d['order'].reverse()
            if mode=='missing': del d['receipts'][r['id']]
            if mode=='partial': d['trust']['complete']=False
            if mode=='edition': root['edition']=f.pin('different edition')
            if mode=='held': dep['action']='house:119:1:79'
            d['trust']['inventory']=f.pin(d['inventory'])
            root['owners'][a]={k:f.pin(d[k]) for k in FILES}
            if mode=='edition':
                with self.assertRaises(ValueError): trial(root,pack)
                continue
            result=trial(root,pack)
            self.assertFalse(result['pair_ready'],mode)
            self.assertTrue(result['owners'][b]['ready'])

            expected={'procedure':'procedure_only','unknown':'unverified_actor','peer':'missing_or_conflicting_attestation',
                      'stage':'source_or_scope_conflict','context':'context_only','held':'unreviewed_instrument'}
            if mode in expected:
                self.assertEqual(dict(result['owners'][a]['ordered_review'])[r['id']],expected[mode])

    def test_residuals(self):
        a,b=OWNERS
        for state in ('unknown','excluded'):
            root,pack=example()
            d=pack[a]
            row=dict(d['inventory']['rows'][0],id='residual',state=state,reason='unresolved' if state=='unknown' else 'duplicate',
                     review=None if state=='unknown' else f.pin('duplicate review'))
            d['inventory']['rows'].append(row)
            d['trust'].update(inventory=f.pin(d['inventory']),roster=f.pin(sorted(d['order']+['residual'])))
            root['owners'][a]['trust']=f.pin(d['trust'])
            result=trial(root,pack)
            self.assertEqual(result['pair_ready'],state=='excluded')
            self.assertEqual(result['owners'][a]['counts'][state],1)
            self.assertEqual(result['owners'][b]['preselection_count'],2)

    def test_replay_files(self):
        import tempfile
        root,pack=example()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)
            (path/'root.json').write_bytes(f.raw(root))
            for o,d in pack.items():
                (path/o).mkdir()
                for k,v in d.items():
                    (path/o/(k+'.json')).write_bytes(f.raw(v))
            self.assertEqual(run(f.pin(root),path),trial(root,pack))
            (path/OWNERS[0]/'inventory.json').unlink()
            self.assertFalse(run(f.pin(root),path)['pair_ready'])


if __name__=='__main__':
    if len(sys.argv)==1:
        out=unavailable()
    elif sys.argv[1:]==['--contract']:
        root,pack=example()
        out=dict(synthetic_only=True,root=root,files=pack,example_result=trial(root,pack))
    elif len(sys.argv)==3:
        out=run(sys.argv[1],sys.argv[2])
    else:
        sys.exit(__doc__)
    print(json.dumps(out,sort_keys=True,indent=2))
