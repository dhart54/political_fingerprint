"""Prospective, source-only editorial replay. No personal votes or ranks.
Freeze the three previously reviewed VA controls if present, then sample one
amendment and one passage by ascending digest, one per new mapped episode.
No replacement for missing proof. Run in checkpoints/area-audit using
python -B test_health_competitors.py F000477 or M001184. Keep stdout private.
"""
import test_health_editor as editor
b=editor.b

def sample(s):
    b.need(b.digest(s)==b.SCOPE_PIN,'edition')
    rows=s['questions']
    used={rows[k]['episode'] for k in s['alternatives']}
    chosen={}
    for name in ['hr3123','hr980','s2393','amendment','passage']:
        def qualifies(row):
            if name in ('amendment','passage'):
                return editor.lane(row['stage'])==name
            return editor.lane(row['stage'])=='passage' and row['episode'] in {
                'house:119:'+name,'episode:'+name+':119'}
        pool=[k for k,r in rows.items() if r['episode'] not in used and qualifies(r)]
        key=min(pool,key=lambda k:b.digest(['health-competition-1',k]),default=None)
        chosen[name]=key
        if key:used.add(rows[key]['episode'])
    return chosen


# Private stdout only. python -B test_health_competitors.py OWNER
# Optional flags --receipts FILE SHA and --catalog MANIFEST SHA. Only supply
# externally certified neutral receipts. Never pass raw rolls or projections.
# --catalog uses test_intro_candidates.run's existing nine-role manifest.
# A separately authenticated operator must attest participation from the
# exact Clerk capture before issuing {owner,frame,rows:[{...request,
# participation:"confirmed"}]}. No inference from a row's presence.
import argparse
from hashlib import sha256
import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET
from test_reader_dependencies import unique

PICK='dc24882c1d73f1c64d6a3f334cb05ea4b6d52791f02a7f84c87f1199dc751fd1'
PRINTS={
    'hr3123':('eh','8598c6f2bdfbafe70cd764fdb3ae04baf139037864b0f43658e9fdc76d39ddaa'),
    'hr980':('eh','0840856e5a4637be8a80785db1904c146a7397373b790692e98520dc7f4e2023'),
    's2393':('es','04f063befa42e8b335fc14539b218401408cfb806c3e734438a67d944db10689')}
NEED={
    'passage':'H.R. 3633 package. Verify the RCP 119-6 bankruptcy priority clause against EH and the priority of health-plan claims in the affected pool before admitting a Health effect.',
    'amendment':'H.R. 3838. Reconcile differing captures and the floor offer with 119-255 A23 and RCP 119-8. A mixed aid account alone cannot establish a medical share.'}


def corpus():
    path=b.questions.ROOT.parent/'docs/editorial/shared_candidates/house_119_health_20260916/generated/shared_action_core.json'
    return {a['action_id']:a for a in json.loads(b.inv.pinned(path,b.health.CORE))['actions']}


def inspect(name,raw):
    version,pin=PRINTS[name]
    b.need(sha256(raw).hexdigest()==pin,'print pin')
    bill=ET.fromstring(raw)
    house=version=='eh'
    stamp='Passed the House of Representatives February 2, 2026.' if house else 'Passed the Senate December 17, 2025.'
    b.need(bill.get('bill-stage')==('Engrossed-in-House' if house else 'Engrossed-in-Senate')
           and bill.findtext('.//attestation-date')==stamp and
           ''.join(bill.findtext('form/legis-num').lower().replace('.','').split())==name,'stage')
    sections={x.findtext('enum'):' '.join(' '.join(x.itertext()).split()) for x in bill.findall('.//section')}
    rows=[]
    if house:
        sec,end=('3.','February 28, 2033') if name=='hr3123' else ('5.','July 31, 2033')
        b.need(all(k in sections[sec] for k in ['5503(d)(7)','January 31, 2033',end]),'timing')
        rows.append(('pension-limit',sec,'Would change January 31, 2033 to '+end+
                     ' in 38 USC 5503(d)(7). Alternative endpoint in a package, never add the extensions.'))
        if name=='hr3123':
            b.need(all(k in sections['2.'] for k in ['before the death','one-year period','unless the estate will escheat']),'routing')
            rows.append(('pension-routing','2.','A pre-death award paid later follows survivor priority. No application within a year routes payment to the estate unless it would escheat. Separate from the limit extension.'))
    else:
        b.need(all(k in sections['2.'] for k in ['St. Louis','2026','not to exceed $1,762,668,000','year in which funds are appropriated']),'facility')
        rows.append(('facility-authorization','2.','FY2026 St. Louis VA facility project capped at $1,762,668,000. Appropriation authorized for FY2026 or the funding year. No expenditure or construction established.'))
    return dict(version=version,source='BILLS-119'+name+version,sha256=pin,attestation=stamp,
                scope='House result text only' if house else 'Senate print paired with House suspension and passage without amendment in the question',
                mechanisms=[dict(group=k,section=sec,review=text,section_sha256=sha256(sections[sec].encode()).hexdigest())
                            for k,sec,text in rows])


def screen(s,core):
    picked=sample(s)
    b.need(b.digest(picked)==PICK,'sample drift')
    out={}
    for name,k in picked.items():
        q=s['questions'][k]
        a=core[k]
        b.need(a['action_id']==k and a['action_date']==q['day'] and a['exact_question']==q['question']
               and a['action_outcome_source_identities'][0]['raw_sha256']==q['raw_sha256'],'wrong question')
        row=dict(day=q['day'],episode=q['episode'],question=q['question'],outcome=a['chamber_outcome'],
                 question_pin=q['raw_sha256'],health_approval=None,personal_action=None)
        out[k]=row
        if name in NEED:
            row.update(hold=NEED[name],mapped_only=[d['source_id'] for d in a['operative_meaning_source_identities']])
            continue
        version,pin=PRINTS[name]
        ref,=[d for d in a['operative_meaning_source_identities'] if d['source_id']=='govinfo:'+name+version]
        b.need(ref['text_version']==version.upper() and a['chamber_outcome']=='Passed' and
               q['question']=='On Motion to Suspend the Rules and Pass'+(', as Amended' if version=='eh' else ''),'version')
        path=b.questions.ROOT.parent/'docs/editorial/full_record_reviews/source_readiness/evidence/f000477_national_security_foreign_119_v1'
        file=path/(pin+'_BILLS-119'+name+version+'.xml')
        if file.is_file():
            row.update(independent_print=inspect(name,file.read_bytes()),frame_source=ref['raw_sha256'],
                       screening=('Direct medical facility scope. Test against the renewal as a different program and authorization window.'
                                  if name=='s2393' else
                                  'Veterans benefits. Require a Health scope decision. Group the two timing edits before comparing them with unrelated authorizations.'))
        else:
            row.update(hold='Missing independent official print')
    return out


def participation(owner,s,core,attestation=None):
    b.need(owner in (editor.F,editor.M) and b.digest(s)==b.SCOPE_PIN,'identity')
    requests={}
    for k in (b.AUTH,b.CONDITION):
        q=s['questions'][k]
        requests[k]=dict(owner=owner,id=k,episode=q['episode'],date=q['day'],stage=q['stage'],
                         clerk=q['source'],capture=q['raw_sha256'],core=core[k]['action_core_sha256'])
    observed={}
    if attestation:
        path,pin=attestation
        packet=json.loads(b.inv.pinned(Path(path),pin),object_pairs_hook=unique)
        b.need(type(packet.get('rows'))==list and packet==dict(owner=owner,frame=b.SCOPE_PIN,rows=packet['rows']),'owner or edition')
        for r in packet['rows']:
            k=r['id']
            b.need(k in requests and k not in observed and r==dict(requests[k],participation='confirmed'),'unbound participation')
            observed[k]='externally confirmed participation only'
    return [dict(request=r,status=observed.get(k,'unknown')) for k,r in requests.items()]


def initiative(owner,s,catalog=None):
    b.need(owner in (editor.F,editor.M) and b.digest(s)==b.SCOPE_PIN,'role frame')
    if owner==editor.F:
        r=editor.gate.role.introduction()
        b.need(r['owner']==owner and r['key']==editor.INTRO and r['role']=='primary_sponsor'
               and r['stage']=='IH' and r['receipt']=='e7a70b37616134d1ad3d7334c27e6e2899b490153e50f1a3882e5d5520ab0308','introduction')
        day,key,pin=r['day'],r['key'],r['receipt']
    else:
        if not catalog:
            return dict(measure='H.R. 4388',status='Prior sponsor confirmation reported separately. Exact dated introduction pin unavailable in this replay.',
                        opportunities=[k for k in s['formal']['opportunities'] if k.endswith('hr4388')],
                        admitted=False,needed='Authenticated status and matching IH print, independent Health scope')
        import test_intro_candidates as intake
        b.inv.pinned(Path(intake.__file__),'bc709cae67a30ae8e124447090918427f944310d6f10e9a113c6c37e17dceca3')
        report=intake.run(Path(catalog[0]),catalog[1],owner)
        slot,=[x for x in report['slots'] if x['stratum']=='Health']
        fact=slot.get('fact')
        if not fact:
            return dict(status='Exact introduction held',admitted=False)
        b.need(fact['key'] in ('118hr4388','119hr4388') and fact['owner']==owner and
               fact['role']=='primary sponsor' and fact['stage']=='House introduction','different role')
        day,key,pin=fact['day'],fact['key'],fact['status_sha256']
    member=key in s['formal']['opportunities']
    b.need(not member,'review changed role universe')
    return dict(measure=key,day=day,primary_evidence=pin,in_window=s['window'][0]<=day<=s['window'][1],
                in_frozen_bill_set=member,admitted=False,needed='Separately freeze role-only scope and verify an operative IH clause and Health relevance.')


def report(owner,receipts=None,catalog=None):
    s=b.freeze()
    core=corpus()
    screened=screen(s,core)
    return dict(owner=owner,frame=b.SCOPE_PIN,sample=PICK,questions=len(s['questions']),
                preexisting=len(s['alternatives']),screened=screened,
                interpretation='Independent XML by exact edition, not identical capture bytes. No component vote or enactment inference.',
                participation=participation(owner,s,core,receipts),initiative=initiative(owner,s,catalog),
                outside_sample_and_controls=len(s['questions'].keys()-screened.keys()-s['alternatives'].keys()),score=None,lead=None)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('owner',choices=(editor.F,editor.M))
    p.add_argument('--receipts',nargs=2)
    p.add_argument('--catalog',nargs=2)
    args=p.parse_args()
    print(json.dumps(report(args.owner,args.receipts,args.catalog),indent=2))


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.s=b.freeze()
        cls.core=corpus()

    def test_coverage(self):
        rows=screen(self.s,self.core)
        self.assertEqual(len({r['episode'] for r in rows.values()}),5)
        self.assertEqual(sum('hold' in r for r in rows.values()),2)
        self.assertFalse(set(rows)&self.s['alternatives'].keys())
        groups=[m['group'] for r in rows.values() if 'independent_print' in r
                for m in r['independent_print']['mechanisms']]
        self.assertCountEqual(groups,['pension-limit']*2+['pension-routing','facility-authorization'])
        self.assertTrue(all(r['personal_action'] is None for r in rows.values()))
        self.assertEqual(sample(self.s),sample(dict(self.s,questions=dict(reversed(list(self.s['questions'].items()))))))

    def test_wrong_stage(self):
        a='house:119:2:50'
        with self.assertRaises(ValueError):
            screen(self.s,{**self.core,a:self.core['house:119:2:49']})
        with self.assertRaises(ValueError):
            inspect('hr980',b'wrong version')

    def test_roles(self):
        self.assertFalse(initiative(editor.F,self.s)['in_frozen_bill_set'])
        self.assertEqual(initiative(editor.M,self.s)['opportunities'],[])
        for o in (editor.F,editor.M):
            self.assertFalse(initiative(o,self.s)['admitted'])
            self.assertEqual([x['status'] for x in participation(o,self.s,self.core)],['unknown']*2)

    def test_synthetic_external_boundary(self):
        from tempfile import TemporaryDirectory
        owner=editor.F
        req=participation(owner,self.s,self.core)[0]['request']
        row=dict(req,participation='confirmed')
        with TemporaryDirectory() as folder:
            path=Path(folder)/'synthetic'
            def check_rows(rows,actor=owner):
                blob=b.encode(dict(owner=owner,frame=b.SCOPE_PIN,rows=rows))
                path.write_bytes(blob)
                return participation(actor,self.s,self.core,(path,sha256(blob).hexdigest()))
            self.assertEqual(check_rows([row])[1]['status'],'unknown')
            with self.assertRaises(ValueError):
                check_rows([row],editor.M)
            for rows in ([row,row],[dict(row,owner=editor.M)],[dict(row,capture='0'*64)],
                         [dict(row,stage='amendment')],[dict(row,extra=True)]):
                with self.assertRaises(ValueError):
                    check_rows(rows)
