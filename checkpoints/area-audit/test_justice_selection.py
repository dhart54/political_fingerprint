"""Private Justice review from area-audit. No direction or member source files.
python -B test_justice_selection.py OWNER [--capture stripped.json SHA]
 [--census ledger.json SHA --justice ids.json SHA] [--roles introductions.json SHA]
Use independently authenticated neutral pins. Census uses test_recommit_gate.
ids.json is a separately certified JSON array of 76 unique exact House IDs
from the Justice screen on that ledger. Retain even nonbill rows. Capture
uses only test_health_participation stripped envelope. --roles is the
authorized neutral test_intro_candidates input. Never publish the outputs.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import unittest

import test_issue_review_card as review
import test_question_admission as audit
import test_justice_slot as amendment
import test_release_catalog as catalog
from test_reader_dependencies import require, unique

F,M=review.F,review.M
EARLY,AMEND,HOUSE,SENATE,INSPECT,RULE=(
 'house:118:1:237','house:119:1:32','house:119:1:33','house:119:1:166',
 'house:118:2:220','house:119:1:189')
# Frozen by stage, never title as a join key. S.331 is a separate vehicle.
PLAN={
 EARLY:('118hr467','2023-05-25','passage'),
 AMEND:('119hr27','2025-02-06','amendment'),
 HOUSE:('119hr27','2025-02-06','passage'),
 SENATE:('119s331','2025-06-12','passage'),
 INSPECT:('118hr3019','2024-05-21','passage'),
 RULE:('119hres566','2025-07-03','rule')}
# Supplement with one unscreened ID per calendar year where available.
def draw(ids):
    require(type(ids)==list and len(ids)==len(set(ids))==76,'Justice denominator')
    left=set(ids)-PLAN.keys()
    return [min(pool,key=lambda k:sha256(('justice-independent-v1|'+k).encode()).digest())
            for p in ('118:1','118:2','119:1','119:2')
            if (pool:=[k for k in left if k.startswith('house:'+p+':')])]


def load(pair):
    path,pin=pair
    raw=Path(path).read_bytes()
    require(sha256(raw).hexdigest()==pin,'input edition')
    return json.loads(raw,object_pairs_hook=unique)


def scope(ledger=None,justice=None):
    require(bool(ledger)==bool(justice),'paired source pins required')
    out=dict(census=sum(audit.gate.WIDTH),justice_reference=76,justice_matched=None,
             outside_plan=None,unreviewed=None,other_strata={},ledger_verified=False)
    if ledger:
        ids=load(justice)
        extra=draw(ids)
        raw=Path(ledger[0]).read_bytes()
        audit.gate.census(raw,ledger[1])
        ref={x['id']:x for x in json.loads(raw)}
        require(set(ids)<=ref.keys(),'foreign Justice row')
        for k,(key,day,kind) in PLAN.items():
            r=ref[k]
            require((key,day)==(r['measure'],r['date']),'wrong action')
            if k in (AMEND,HOUSE,INSPECT,RULE):
                require(r['question']=={AMEND:amendment.identity()['question'],HOUSE:'On Passage',
                    INSPECT:catalog.catalog()['candidates'][INSPECT]['question'],
                    RULE:audit.CONTROL[RULE][2]}[k],'question conflict')
            if kind=='passage':
                require(audit.classify(r)[0]=='passage','wrong stage')
            if k in (AMEND,HOUSE,INSPECT):
                require(r['outcome'] in ((None,'Failed','Rejected') if k==AMEND else (None,'Passed')),
                        'contradictory outcome')
        hit=sorted(set(ids)&PLAN.keys())
        groups={}
        for k in sorted(ids):
            key=ref[k]['measure']
            if key:groups.setdefault(key,[]).append(k)
        out.update(justice_matched=hit,distinct_bound_measures=len(groups),
                   multiple_questions={key:v for key,v in groups.items() if len(v)>1},
                   missing_measure=sorted(k for k in ids if not ref[k]['measure']),outside_plan=76-len(hit),
                   unreviewed=76-len(set(hit)&context().keys()),
                   by_type={k:audit.classify(ref[k])[0] for k in sorted(ids)},
                   ledger_verified=True,pins=[ledger[1],justice[1]],
                   other_strata={k:dict(measure=ref[k]['measure'],stage=audit.classify(ref[k])[0],
                                        state='discovery only, scope unreviewed') for k in extra})
    return out


def context():
    a=amendment.lookup(AMEND)
    h=amendment.sources()[1]
    i=catalog.catalog()['candidates'][INSPECT]
    require(a['result']=='rejected' and h['clerk']['header'][2:]==
        ['Vote Question: On Passage','Status: Passed'] and i['result']=='Passed','source conflict')
    facts={
        AMEND:('Joint certification condition rejected. Do not carry it into passage.',amendment.REPORT),
        HOUSE:('House passed H.R. 27. The resulting print cannot establish enactment.',h['eh']['url']),
        INSPECT:(i['limit'],i['caveat']['url'])}
    return {k:dict(episode=b,date=d,stage=t,fact=facts[k][0],source=facts[k][1])
            for k,(b,d,t) in PLAN.items() if k in facts}


def decision(owner,frame,core,packet=None,strict=False):
    h=review.health.review(owner,frame,core,packet)['rows'][AMEND]
    rows=context()
    states={k:'unknown' for k in rows}
    states[AMEND]='ambiguous' if h['conflict'] else h['xml'] if strict else (
        h['xml'] if h['xml']!='unknown' else h['capture'])
    result=review.card(owner,'Justice',rows,states)
    return dict(result,receipt_basis=h['participation_review'],
        title_check=dict(label='HALT Fentanyl Act',vehicles=[EARLY,HOUSE,SENATE],
                         linked_amendment=AMEND,identical_scope=None,independent_recurrence=None,
                         reason='Separate measures and one amendment. Neither the title nor later law proves the same operative scope.'),
        eligible_for_question_review=sorted(k for k,v in states.items() if v=='substantive'),
        held={EARLY:'Separate Congress. No verified section comparison in this selection.',
              SENATE:'Separate Senate vehicle. Later law cannot attest the operative House text.',
              RULE:'House rule only. Exclude from substantive passage.'},
        limit='Participation alone establishes neither preference nor sponsorship. No recurrence inference.')


def initiative(owner,manifest):
    if owner!=M or not manifest:
        return None
    d=review.roles.run(Path(manifest[0]),manifest[1],owner)
    row,=[x for x in d['slots'] if x['stratum']=='Justice']
    r=row.get('fact')
    if not r:return None
    require(d['owner']==owner==r['owner'] and row['key']==r['key'] and
        r['key'] in ('118hr8470','119hr8470') and r['day']==row['index_date'] and
        (r['stage'],r['role'])==('House introduction','primary sponsor'),'wrong role')
    return dict(r,scope='Nomination only. Operative Justice clause unverified here.')


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f,cls.c=review.health.inputs()

    def test_count(self):
        self.assertIsNone(scope()['justice_matched'])
        self.assertEqual(scope()['census'],1949)
        ids=list(PLAN)+['house:119:2:'+str(n) for n in range(1,71)]
        self.assertEqual(draw(ids),draw(ids[::-1]))
        self.assertEqual(len(draw(ids)),1)
        with self.assertRaises(ValueError):draw(ids[:-1]+ids[:1])
        with self.assertRaises(ValueError):scope(('a','b'))
        self.assertEqual(len(set(r[0] for r in PLAN.values())),5)

    def test_external_synthetic_only(self):
        from tempfile import TemporaryDirectory
        fixture=audit.Check()
        fixture.setUp()
        rows=fixture.rows
        for k,(key,day,kind) in PLAN.items():
            if rows[k]['question']==audit.gate.QUESTION:
                rows['house:119:1:300']['question']=audit.gate.QUESTION
            rows[k].update(measure=key,date=day,question={
                RULE:audit.CONTROL[RULE][2],AMEND:amendment.identity()['question'],
                INSPECT:catalog.catalog()['candidates'][INSPECT]['question']
                }.get(k,'On Passage'),outcome=None)
        ids=[EARLY,HOUSE,INSPECT,SENATE]+[
            'house:'+prefix+':'+str(n) for prefix in ('118:1','118:2','119:1','119:2')
            for n in range(100,118)]
        with TemporaryDirectory() as parent:
            def pin(name,obj):
                f=Path(parent)/name
                raw=audit.encoded(obj)
                f.write_bytes(raw)
                return f,audit.sha(raw)
            def run():
                return scope(pin('fake',list(rows.values())),pin('slice',ids))
            report=run()
            self.assertEqual((report['outside_plan'],report['unreviewed'],len(report['other_strata'])),(72,74,4))
            rows[HOUSE]['measure']='118hr467'
            with self.assertRaises(ValueError):run()
            rows[HOUSE]['measure']='119hr27'
            rows[AMEND]['outcome']='Passed'
            with self.assertRaises(ValueError):run()

    def test_owner_and_counterfactual(self):
        for o,peer in ((F,M),(M,F)):
            def run(p=None,strict=False):return decision(o,self.f,self.c,p,strict)
            self.assertFalse(run()['participation_review'])
            self.assertIsNone(run()['title_check']['independent_recurrence'])
            q=review.health.requests(o,self.f,self.c)[AMEND]
            r=dict(q,basis='capture',state='substantive')
            p=dict(owner=o,frame=review.health.b.SCOPE_PIN,rows=[r])
            self.assertEqual(run(p)['participation_review'],{'119hr27':[AMEND]})
            self.assertEqual(run(p)['shared_question_baseline']['119hr27'],[AMEND,HOUSE])
            self.assertFalse(run(p,True)['participation_review'])
            self.assertIsNone(run(p)['rank'])
            self.assertFalse(run(dict(p,rows=[r,r]))['participation_review'])
            self.assertFalse(run(dict(p,rows=[r,dict(r,basis='xml',state='nonvoting')]))['participation_review'])
            for change in (dict(id=HOUSE),dict(owner=peer),dict(stage='passage')):
                with self.assertRaises(ValueError):run(dict(p,rows=[dict(r,**change)]))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('owner',choices=[F,M])
    for key in ('capture','census','justice','roles'):
        parser.add_argument('--'+key,nargs=2)
    args=parser.parse_args()
    boundary=scope(args.census,args.justice)
    frame,core=review.health.inputs()
    packet=load(args.capture) if args.capture else None
    def run(strict):return decision(args.owner,frame,core,packet,strict)
    print(json.dumps(dict(scope=boundary,plan=PLAN,review=run(False),
        require_xml=run(True)['eligible_for_question_review'],
        initiative_only=initiative(args.owner,args.roles)),indent=2))
