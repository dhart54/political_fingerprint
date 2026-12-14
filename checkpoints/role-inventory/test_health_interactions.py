"""Read-only Health candidate join. From checkpoints/role-inventory run
python -B test_health_interactions.py [--manifest]
Unit: exact question, underlying episode, or bill-role opportunity as labelled.
The two independent checks outside the frozen mapping never increase its count.
No owner roll ledger, viewer, party fields or mark input. No status inference.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import unittest
import test_health_coverage as h
import test_health_questions as q
import test_health_role_shadow as s

inv=h.inv
need=inv.check
OWNERS=(s.F,s.M)
OFFER=('2026243','2026244')
PINS={
    h:'82e7b6cf3845a7f35658c9679993c8aeb29a9a434e52a1748971d5ee29216651',
    q:'1fa1fa6b7bba043ab408fca99a2fcdfde6747d777d7fc9bfe386aacf47541cca',
    s:'899acac2237653f6d798879ac1e07213d138da9796a4aa4e40fd4dee293d4da1',
}
PROC='75ce5b7da599fba947abdd5c2612eed7cc570fbc4f593aea4ed57490fccbd8e3'


def sponsor(owner,entry):
    # Strict positive allowlist only. An introduction cannot yield any vote.
    if owner not in OWNERS or type(entry)!=tuple or entry!=s.INDEX:
        return None
    state,detail=s.evidence(owner,entry)
    if state!='matched':
        return None
    doc=s.source(owner,detail,s.INTRO)
    need(doc['access']=='Offline excerpt' and doc['excerpt_sha256']==
         'c14d36ce3bfd23f1331fcec73268446e13b39da1e4adae0b7c682b8789280a04','introduction')
    return dict(owner=owner,key=s.KEY,role='primary_sponsor',stage='IH',day=detail['date'],
                url=doc['original'],locator=doc['locator'],span=doc['excerpt_sha256'],
                receipt=s.PIN,review='introduction_only')


def record(owner,proof):
    # Do not silently promote any other evidence type to a new owner match.
    fact=sponsor(owner,proof)
    return dict(formal=fact,recorded_participation=None,no_recorded_participation=None,
                leadership=None,position=None)


def tally(counts):
    return dict(sorted(Counter(counts).items()))


def build():
    for mod,pin in PINS.items():
        inv.pinned(Path(mod.__file__),pin)
    bills=set(h.scope())
    root=q.ROOT.parent/'docs/editorial/shared_candidates/house_119_health_20260916/generated'
    mapping=json.loads(inv.pinned(root/'shared_issue_mapping.json',h.MAP))
    episodes={r['action_id']:r['episode_id'] for r in mapping['action_mappings']}
    actions=json.loads(inv.pinned(root/'shared_action_core.json',h.CORE))['actions']
    amendments=q.audit()
    questions={}
    for a in actions:
        uid=a['action_id']
        day=a['action_date']
        session,roll=a['session'],a['roll']
        key=day[:4]+str(roll)
        src,=a['action_outcome_source_identities']
        need(uid==a['exact_action_identity']==f'house:119:{session}:{roll}' and uid not in questions
             and day<=h.DAY and int(day[:4])==2024+int(session) and
             src['source_id']==f'clerk:119:{session}:{roll}' and
             src['source_type']=='house_clerk_roll_call','question')
        row=dict(episode=episodes[uid],day=day,question=a['exact_question'],
                 stage=a['legislative_stage'],source=src['source_id'],fingerprint=src['raw_sha256'])
        if row['stage']=='amendment':
            item=amendments[key]
            row.update(offer_context=item['floor'],capture=item['capture'])
        questions[uid]=row
    need(len(questions)==115 and len(set(episodes.values()))==84 and len(bills)==83 and
         s.KEY not in bills and len(amendments)==25,'coverage drift')
    # Verify an adjacent procedural question without silently extending the frame.
    p=json.loads(inv.pinned(q.ROOT/'area-audit/hr6703.json',PROC))
    a=p['recommit']
    need(a['clerk']['url'].endswith('/2025348') and a['question']['text'].endswith('[Roll No. 348]')
         and a['result']['text']=='So the motion to recommit was rejected.'
         and 'with instructions' not in p['ordered']['text'].split('The Clerk read as follows: ')[1]
         and 'with instructions' in p['material']['text'] and 'house:119:1:348' not in questions
         and episodes['house:119:1:349']=='house:119:hr6703'
         and questions['house:119:1:349']['question']=='On Passage','wrong procedure')
    offers={}
    for c in inv.controls():
        k=c.get('roll')
        if k not in OFFER:
            continue
        uid='house:119:2:'+k[4:]
        item=amendments[k]
        need(k not in offers and c['member_id'] is None and item['capture']=='same hash'
             and questions[uid]['day']==c['day'] and c['measure']==item['parent']=='119hr8595'
             and item['floor']=='desk declaration, ID held','offer identity')
        offers[k]=dict(id=uid,day=c['day'],designation=[c['report'],c['part'],c['printed']],
                       desk=c['evidence'][0],report_text_equal=item['text_match'],
                       owner_match=None,review='text_comparison_only' if item['text_match'] else 'hold_wording')
    need(set(offers)==set(OFFER),'offer coverage')
    roles=list(h.ledger())
    owners={}
    for owner in OWNERS:
        own={r['bill']:{k:r[k] for k in ('sponsor','cosponsor')} for r in roles if r['owner']==owner}
        need(set(own)==bills and all(status in ('no_authoritative_file','post_cutoff_only')
             for pair in own.values() for status in pair.values()),'reassess role evidence')
        owners[owner]=dict(
            roll_status=dict(opportunities=len(questions),unmatched=len(questions),
                             verified_participation=None,verified_nonparticipation=None,
                             reason='owner participation ledger unavailable'),
            formal={k:tally(x[k] for x in own.values()) for k in ('sponsor','cosponsor')},
            offer_status=dict(opportunities=len(amendments),unmatched=len(amendments),
                              unit='amendment questions, not individual proposals'),
            outside_frame=record(owner,s.INDEX),bills=own)
    return dict(issue='Health candidate scope',cutoff=h.DAY,pins=dict(core=h.CORE,mapping=h.MAP,
                roles=h.INDEX,procedure=PROC,offer=inv.CONTROLS),questions=questions,
                stages=tally(x['stage'] for x in questions.values()),episodes=len(set(episodes.values())),
                bills=len(bills),offer_checks=offers,
                floor_context=tally('unavailable' if x['floor']=='unknown' else
                    'unresolved_identity' if k in OFFER else 'other_named_context'
                    for k,x in amendments.items()),owners=owners,
                outside_procedure=dict(id='house:119:1:348',measure='119hr6703',
                    result='recommitment rejected',locator=a['result']['url'],passage='house:119:1:349'),
                comparable_preselection=None)


def summary(report):
    return {**{k:v for k,v in report.items() if k not in ('questions','owners')},
            'owners':{o:{k:v for k,v in x.items() if k!='bills'} for o,x in report['owners'].items()}}


class Join(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=build()

    def test_scope(self):
        d=self.data
        self.assertEqual(sum(d['stages'].values()),115)
        self.assertEqual(d['stages']['amendment'],25)
        self.assertEqual(d['outside_procedure']['passage'],'house:119:1:349')
        self.assertNotIn(d['outside_procedure']['id'],d['questions'])
        self.assertEqual(d['floor_context'],dict(unavailable=16,unresolved_identity=2,other_named_context=7))
        for owner in OWNERS:
            r=d['owners'][owner]
            self.assertEqual(r['roll_status']['unmatched'],115)
            self.assertIsNone(r['roll_status']['verified_nonparticipation'])
            for lane in r['formal'].values():
                self.assertEqual(lane,dict(no_authoritative_file=82,post_cutoff_only=1))
            self.assertNotIn(s.KEY,r['bills'])

    def test_no_inheritance(self):
        x,y=self.data['offer_checks'].values()
        self.assertNotEqual(x['designation'],y['designation'])
        self.assertEqual(x['desk']['url'],y['desk']['url'])
        self.assertFalse(self.data['offer_checks'][OFFER[0]]['report_text_equal'])
        self.assertTrue(self.data['offer_checks'][OFFER[1]]['report_text_equal'])
        self.assertTrue(all(a['owner_match'] is None for a in (x,y)))
        self.assertEqual(record(s.F,s.INDEX)['formal']['review'],'introduction_only')
        self.assertIsNone(record(s.M,s.INDEX)['formal'])
        for owner in OWNERS:
            for wrong in ('enrollment','party_alignment','committee_voice','shared_question',
                          'cosponsor','presenter','no_recorded_participation',None,x,y):
                bad=record(owner,wrong)
                self.assertTrue(all(v is None for v in bad.values()))
            for i,value in ((0,s.M),(1,'119hr7567'),(3,'ENR'),(4,'cosponsor')):
                self.assertIsNone(sponsor(owner,s.INDEX[:i]+(value,)+s.INDEX[i+1:]))


if __name__=='__main__':
    if sys.argv[1:] not in ([],['--manifest']):
        raise SystemExit(__doc__)
    d=build()
    print(json.dumps(d if sys.argv[1:] else summary(d),sort_keys=True))
