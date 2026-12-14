"""Read-only diagnostic at 619140e. python -B -m unittest test_cross_area_count
Count only the chamber question. No equivalence of operative text, issue
interpretation, package components, attribution, participation or approval.
A snapshot reference is identified by both file pins and its issue mapping.
"""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import unittest
from test_health_coverage import inv, CORE, MAP
from test_health_questions import snapshot, bind

ROOT = inv.HERE.parents[1]/'docs/editorial/shared_candidates'
MANIFEST = 'c94bf174fc30176bbf6ca31c9c1680f2a2e2e5e6baab7c89b597993f3625927b'
FIELDS = ('action_id','exact_action_identity','chamber','congress','session','roll',
          'action_date','exact_question','legislative_stage','chamber_outcome',
          'source_contract_version','action_outcome_source_identities')


def check_manifest(pins):
    inv.check(len({r[0] for r in pins})==len(pins)==137 and inv.digest(inv.enc(pins))==MANIFEST,
              'missing or stale snapshot')


def editions():
    dirs = sorted(ROOT.glob('house_119_infrastructure_batch*_20260916'),
                  key=lambda d:int(d.name.split('batch')[1].split('_')[0]))
    bundles = {}
    pins = []
    for d in dirs:
        n = int(d.name.split('batch')[1].split('_')[0])
        blobs = [(d/'generated'/('shared_'+k+'.json')).read_bytes()
                 for k in ('action_core','issue_mapping')]
        pins.append([n,*map(inv.digest,blobs)])
        bundles[n] = blobs
    check_manifest(pins)
    return bundles


def identity(a, reference, role='chamber_question'):
    # reference is the separately pinned question, never supplied by a batch.
    inv.check(role=='chamber_question' and a.get('role',role)==role
              and all(a[k]==reference[k] for k in FIELDS),
              'different action, role, outcome or source version')
    return tuple(reference[k] for k in ('chamber','congress','session','roll','exact_question'))


def labels(mapping, domain):
    inv.check(mapping['domain_id']==domain and not mapping['authoritative_for_new_editorial_work']
              and mapping['review_state']=='candidate_pending_external_semantic_review','review drift')
    rows = mapping['action_mappings']
    result = {r['action_id']:r for r in rows}
    inv.check(len(result)==len(rows),'duplicate mapping')
    return result


def audit():
    selected,_,headers,routes = snapshot()
    health = ROOT/'house_119_health_20260916/generated'
    mapping = json.loads(inv.pinned(health/'shared_issue_mapping.json',MAP))
    hm = labels(mapping,'HEALTH_SOCIAL')
    anchors = {a['action_id']:a for a in selected}
    refs = defaultdict(dict)
    prior = set()
    sizes = []
    for n,(core,issue) in editions().items():
        doc = json.loads(issue)
        im = labels(doc,'INFRASTRUCTURE_TECH_TRANSPORT')
        actions = json.loads(core)['actions']
        by = {a['action_id']:a for a in actions}
        inv.check(len(by)==len(actions) and prior<=by.keys() and by.keys()==im.keys(),
                  'duplicate, missing or noncumulative action')
        prior = set(by)
        sizes.append(len(by))
        for key in anchors.keys() & by.keys():
            a = anchors[key]
            roll = a['action_date'][:4]+str(a['roll'])
            route, = [r for r in routes if r['roll']==roll]
            # This independent index corroborates labels only. Different bytes
            # are never used in place of the two matching candidate captures.
            inv.check(bind(a,'119hr4553',headers[roll],route)=='different capture hash',
                      'recheck independent route')
            num = route['descriptor'].split('Amendment No. ')[-1]
            inv.check(hm[key]['episode_id']=='episode:hr4553:119' and
                      im[key]['episode_id']==f'episode:hr4553:amend{num}:119','wrong proposal')
            group = refs[identity(by[key],a)]
            for batch,row,d,link,cp,mp in [
                    ('health',a,mapping,hm[key],CORE,MAP),
                    (n,by[key],doc,im[key],inv.digest(core),inv.digest(issue))]:
                # Preserve pointers to the full original interpretations, including
                # distinct package boundaries. Never pick a winning description.
                ref = (d['domain_id'],d['review_state'],link,cp,mp,row['action_core_sha256'])
                inv.check(group.setdefault(batch,ref)==ref,'conflicting reference')
    return refs,sizes


class CrossArea(unittest.TestCase):
    def test_reference_counts(self):
        refs,sizes = audit()
        self.assertEqual((len(sizes),sum(sizes),sizes[-1]),(137,6901,70))
        self.assertEqual({k[3]:len(v)-1 for k,v in refs.items()},{232:100,233:31,234:31,235:31})
        self.assertEqual(len(refs),4)
        self.assertEqual(sum(len(g)-1 for g in refs.values()),193)
        for group in refs.values():
            self.assertEqual({r[0] for r in group.values()},
                             {'HEALTH_SOCIAL','INFRASTRUCTURE_TECH_TRANSPORT'})
            self.assertEqual(len({r[2]['episode_id'] for r in group.values()}),2)
            self.assertTrue(all(v[-1]!=group['health'][-1] for n,v in group.items() if n!='health'))

    def test_stale(self):
        pins = [[n,*map(inv.digest,files)] for n,files in editions().items()]
        self.assertRaises(ValueError,check_manifest,pins[:-1])
        pins[0][2] = pins[-1][2]
        self.assertRaises(ValueError,check_manifest,pins)

    def test_adversarial(self):
        rows = snapshot()[0]
        a, = [r for r in rows if r['action_id']=='house:119:1:232']
        for field,value in [('role','sponsor'),('session',2),('roll',233),('chamber','senate'),('congress',118),
                            ('legislative_stage','final_passage'),('action_date','2025-09-04'),
                            ('exact_question','On Passage'),('chamber_outcome','Agreed to'),
                            ('source_contract_version','other')]:
            self.assertRaises(ValueError,identity,dict(a,**{field:value}),a)
        for field in ('text_version','raw_sha256','governed_bytes_sha256','source_id'):
            bad = deepcopy(a)
            bad['action_outcome_source_identities'][0][field]='stale'
            self.assertRaises(ValueError,identity,bad,a)
        for role in ('sponsor','presenter','participation','component'):
            self.assertRaises(ValueError,identity,a,a,role)
        self.assertEqual(identity(a,a),identity(dict(a,action_core_sha256='variant'),a))
