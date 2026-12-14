"""Prospective recorder, never a reconstruction of the old selector.
From checkpoints/area-audit, Python 3.11+:
 python -B test_prospective_health.py
 python -B test_prospective_health.py record OWNER RUN_ID PRIVATE_NEW_FILE
 python -B test_prospective_health.py check OWNER RUN_ID EXTERNAL_SHA FILE

Use a fresh opaque run ID per private owner run. Seal printed SHA256 outside
the working directory before any eligibility work. Never overwrite or backfill.
A replay validates bytes and scope, not wall-clock ordering or human approval.
No comparison, score, direction, or owner ledger input. Real runs only capture
prerequisites. The action roster is candidate discovery, not approved leads.
Only two material alternatives are predeclared. Evidence outside this limited
catalog remains unassessed. All bill and offer checks are linked opportunities,
not extra House questions. Array order is identity order only.
"""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import os
import re
import sys
import unittest

import test_justice_slot as justice
import test_release_catalog as catalog

sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'role-inventory'))
try:
    import test_health_coverage as health
    import test_health_questions as questions
finally:
    sys.path.pop(0)

inv=health.inv
need=inv.check
AUTH='house:119:1:151'
CONDITION='house:119:1:32'
PINS={
    health:'82e7b6cf3845a7f35658c9679993c8aeb29a9a434e52a1748971d5ee29216651',
    questions:'1fa1fa6b7bba043ab408fca99a2fcdfde6747d777d7fc9bfe386aacf47541cca',
    catalog:'bee4f44f5a46534e485a75ec52fd2420984e29d12b416f4dfe72f22f5b555cd6',
    justice:'2b354491be944ee650189bffeea3b6a7e6334954afdbb3f1f41c7e7c1daea2f6',
}
SCOPE_PIN='33f7c0ee68e90933011ec68417a70b7ec3660ad1182703844bc5225b635d63d7'


def encode(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def digest(obj):
    return sha256(encode(obj)).hexdigest()


def alternatives():
    a=catalog.catalog()['candidates'][AUTH]
    j=justice.lookup(CONDITION,'bundle')
    need(a['question']=='On Passage' and a['measure']=='H.R. 2483' and
         a['caveat']['event']=='PL119-44' and j['summary']['result']=='rejected','scope')
    return {
      AUTH:dict(episode='house:119:hr2483',day='2025-06-04',stage='final_passage',
        question=a['question'],mechanism='authorization_window',
        review='Distinguish House passage from the later fiscal authorization.',
        limit=a['limit'],sources=[a['action'],a['caveat']],source_pin=a['packet_sha256']),
      CONDITION:dict(episode='episode:hr27:119',day=justice.DATE,stage='amendment',
        question=j['summary']['question'],mechanism='effective_date_condition',
        review='Distinguish the proposed joint certification condition from the starting provision.',
        limit='Amendment rejected. Separate passage does not adopt this condition. Health relevance needs its own review.',
        sources=[dict(stage=k,url=d['original_link_only'],locator=d['label'],excerpt_sha256=d['utf8_sha256'])
                 for k,d in sorted(j['documents'].items())],source_pin=justice.CERT)}


def freeze():
    for module,pin in PINS.items():
        inv.pinned(Path(module.__file__),pin)
    bills=health.scope()
    root=questions.ROOT.parent/'docs/editorial/shared_candidates/house_119_health_20260916/generated'
    actions=json.loads(inv.pinned(root/'shared_action_core.json',health.CORE))['actions']
    mapping=json.loads(inv.pinned(root/'shared_issue_mapping.json',health.MAP))['action_mappings']
    episodes={m['action_id']:m['episode_id'] for m in mapping}
    known=alternatives()
    rows={}
    offers=questions.audit()
    for a in actions:
        uid=a['action_id']
        day=a['action_date']
        stage=a['legislative_stage']
        src,=a['action_outcome_source_identities']
        need(uid==a['exact_action_identity']==f"house:119:{a['session']}:{a['roll']}" and uid not in rows
             and health.valid_day(day) and '2025-01-03'<=day<=health.DAY
             and int(day[:4])==2024+int(a['session'])
             and src['source_id']==uid.replace('house:','clerk:') and src['source_type']=='house_clerk_roll_call'
             and re.fullmatch('[0-9a-f]{64}',src['raw_sha256']),'identity')
        row=dict(episode=episodes[uid],day=day,stage=stage,question=a['exact_question'],
                 source=src['source_id'],raw_sha256=src['raw_sha256'],
                 lane='house_question',holds=['owner_receipt_missing','issue_review_missing'])
        if stage=='amendment':
            o=offers[day[:4]+str(a['roll'])]
            row['offer_lane']=dict(capture=o['capture'],label_state=(
                'ID withheld' if o['floor']=='desk declaration, ID held' else
                'no label retained' if o['floor']=='unknown' else 'source context only'))
        if uid in known:
            need(all(row[k]==known[uid][k] for k in ('episode','day','stage','question')),'alternative drift')
            row['alternative']=digest(known[uid])
        else:
            row['holds'].append('material_alternative_unassessed')
        if stage in ('division_retention','concurrence','suspension_and_concurrence','veto_override'):
            row['holds'].append('distinct_instrument_required')
        rows[uid]=row
    need(len(rows)==115 and len(set(episodes.values()))==84 and len(bills)==83 and
         len(offers)==sum('offer_lane' in r for r in rows.values())==25 and known.keys()<=rows.keys(),
         'wrong horizon')
    # Reuse neutral bill-status coverage only, without loading any owner ledger.
    status=[x for x in map(json.loads,inv.pinned(inv.HERE/'records.ndjson',health.INDEX).splitlines())
            if x['kind']=='bill' and x['key'] in bills]
    need(len(status)==1 and status[0]['key']=='119hr7567' and status[0]['updated'][:10]>health.DAY,
         'status availability changed')
    return dict(version='prospective-health-v1',issue='HEALTH_SOCIAL',window=['2025-01-03',health.DAY],
        first_observed=min(r['day'] for r in rows.values()),revision=dict(core=health.CORE,mapping=health.MAP,
        role_index=health.INDEX,bill_set=health.IDS),denominator=dict(questions=115,episodes=84,
        bills=83,amendment_questions=25,material_checks=2),questions=rows,alternatives=known,
        formal=dict(lanes=['primary_sponsor','cosponsor'],opportunities={
            b:'post_cutoff_only' if b=='119hr7567' else 'file_unavailable' for b in bills}),
        exclusions=['outside_issue_edition','role_only_addenda','unmapped_procedures'])


def record(scope,owner,run):
    need(owner in ('F000477','M001184') and re.fullmatch('[a-zA-Z0-9_-]{1,64}',run)
         and digest(scope)==SCOPE_PIN,'wrong scope or run')
    return encode(dict(owner=owner,run=run,phase='before_selection',scope_sha256=SCOPE_PIN,
                       source_frame=scope,owner_ledger=None,eligibility=None))


def create(path,data):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),'wb') as stream:
        stream.write(data)
    return sha256(data).hexdigest()


def check(path,expected,data):
    need(expected==sha256(data).hexdigest() and not path.is_symlink() and path.is_file()
         and path.read_bytes()==data,'changed freeze or external seal')


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scope=freeze()

    def test_boundary(self):
        d=self.scope
        self.assertEqual(digest(d),SCOPE_PIN)
        self.assertEqual(set(d['alternatives']),{AUTH,CONDITION})
        self.assertNotIn('house:119:1:348',d['questions'])
        self.assertNotIn('119hr7733',d['formal']['opportunities'])
        self.assertEqual(d['questions']['house:119:2:244']['offer_lane']['label_state'],'ID withheld')
        self.assertTrue(all('owner_receipt_missing' in r['holds'] for r in d['questions'].values()))

    def test_seal(self):
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/'freeze'
            a=record(self.scope,'F000477','demo')
            seal=create(p,a)
            check(p,seal,a)
            with self.assertRaises(FileExistsError): create(p,a)
            for owner,run in [('M001184','demo'),('F000477','other')]:
                with self.assertRaises(ValueError): check(p,seal,record(self.scope,owner,run))
            p.write_bytes(a+b' ')
            with self.assertRaises(ValueError): check(p,seal,a)
            for change in [dict(questions={}),dict(score=1),dict(alternatives={}),dict(window=[])]:
                with self.assertRaises(ValueError): record(dict(self.scope,**change),'F000477','demo')

    def test_synthetic_review_only(self):
        # No production caller or owner inputs. An eligible option is not a winner.
        def trial(owner,proofs):
            need(owner in ('fixture-A','fixture-B'),'synthetic only')
            return sorted({k for k in self.scope['alternatives'] if
                (owner,SCOPE_PIN,k,self.scope['questions'][k]['alternative'],'reviewed') in proofs})
        def mock(o,k):
            return o,SCOPE_PIN,k,self.scope['questions'][k]['alternative'],'reviewed'
        a,b='fixture-A','fixture-B'
        for owner in (a,b):
            proof=mock(owner,AUTH)
            self.assertEqual(trial(owner,[proof,proof]),[AUTH])
        self.assertEqual(trial(a,[mock(b,AUTH)]),[])
        self.assertEqual(trial(a,[mock(a,CONDITION)]),[CONDITION])
        self.assertEqual(trial(a,[(a,SCOPE_PIN,AUTH,'wrong','reviewed')]),[])
        self.assertEqual(trial(a,[(a,SCOPE_PIN,'house:119:1:348','unbound','reviewed')]),[])
        self.assertEqual(trial(a,[]),[])
        self.assertEqual(trial(a,[(a,'other',AUTH,mock(a,AUTH)[3],'reviewed')]),[])
        self.assertEqual(trial(a,[mock(a,AUTH)[:-1]+('unknown',)]),[])
        self.assertEqual(trial(a,[mock(a,AUTH),mock(b,CONDITION)]),[AUTH])
        with self.assertRaises(ValueError): trial('F000477',[mock(a,AUTH)])


if __name__=='__main__':
    args=sys.argv[1:]
    scope=freeze()
    need(digest(scope)==SCOPE_PIN,'scope changed')
    if not args:
        print(json.dumps(dict(scope_sha256=SCOPE_PIN,denominator=scope['denominator'],
              alternatives=sorted(scope['alternatives']),owner_ledger=None,eligibility=None,
              stages=Counter(r['stage'] for r in scope['questions'].values())),sort_keys=True))
    elif len(args)==4 and args[0]=='record':
        print(create(Path(args[3]),record(scope,*args[1:3])))
    elif len(args)==5 and args[0]=='check':
        check(Path(args[4]),args[3],record(scope,*args[1:3]))
        print('Verified prospective inputs only')
    else:
        sys.exit(__doc__)
