"""Private, direction-free review. No raw votes, projections or ranking.
python -B test_issue_review_card.py OWNER [--evidence stripped.json SHA] [--roles intro.json SHA]
[--census neutral.json SHA]. --roles uses test_intro_candidates.run's
previously verified external archive. Without it the role remains pending.
Independently authenticate each stripped packet before using it. Envelope
{owner,frame,rows}. Each row is exactly one request plus raw (Clerk XML SHA)
and state from test_health_participation.STATES. Require the operator to verify
official XML metadata, source, unique Bioguide and substantive record before
issuing a substantive receipt. Hashing an assertion cannot authenticate it.
No packet or card belongs in the repo. Use one owner at a time.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

import test_immigration_trail as trail
import test_intro_candidates as roles
import test_recommit_gate as census
import test_health_participation as health
from test_offline_pairs import export
from test_reader_dependencies import require,unique

# Frozen independently of owner or outcome. Named alternative followed by
# the same bill's House question, then the retained cross-Congress ES control.
ALT,FINAL,OTHER='house:118:1:224','house:118:1:225','house:119:1:23'
FIXED={ALT:('118hr2494','2023-05-17','On Agreeing to the Amendment','118-59/A2'),
       FINAL:('118hr2494','2023-05-17','On Passage','EH'),
       OTHER:('119s5','2025-01-22','On Passage','ES')}
XML23='6d1534595e51c0e337312ac921109d8c58ae5f170a533beca888cc4d56fe1e3d'
F,M=roles.F,roles.M
PRIMARY={F:('118hr8683','119hr8683'),M:('118hr4726',)}
COUNTS={F:(49,882),M:(57,180)}  # prior index date screen, never as-of history
digest=health.b.digest


def cases():
    for mod,pin in [(trail,'16509a78edd47e390e71b7df73d06f8b707e45e2a008408c78b50d81623981eb'),
                    (roles,'bc709cae67a30ae8e124447090918427f944310d6f10e9a113c6c37e17dceca3'),
                    (census,'9760e3d375177fa1f91c7d8b3c8d951535c539863fb0c63cc4fe47031d0cac2b'),
                    (health,'e26df8b0925af3217b346f6902d6cd4e5324e7d4e28cc2db804a99bb3145001b')]:
        require(sha256(Path(mod.__file__).read_bytes()).hexdigest()==pin,'revision')
    t=trail.snapshot((224,225))
    require(t['source_packet']=='02cb2242c73f7e432e2e2dfeac42e86f64f8dbbd55cc4ceaf72c5d7697ff53db','House sources')
    out={}
    for r in t['selected_questions']:
        k=r['id']
        key,day,q,v=FIXED[k]
        require((t['measure'],t['day'],r['question'])==(key,day,'Vote Question: '+q),'House identity')
        out[k]=dict(episode=key,date=day,question=q,version=v,clerk=r['clerk'],proof=t['source_packet'],
                    sources=[r['offer' if k==ALT else 'bridge']['url'],r['recorded_question'],r['decision']['url']],
                    fact=('The proposed substitution of conviction wording failed.' if k==ALT else
                          'The amended bill passed the House with specified admissions alongside convictions and a reporting clause.'),
                    limit=r['limit'])
    p=export('Immigration')
    a,c=p['action'],p['caveat']
    key,day,q,v=FIXED[OTHER]
    require((a['event'],a['date'],p['question'],p['result'])==(OTHER,day,q,'Passed') and
            c['url'].endswith('/BILLS-119s5es/html/BILLS-119s5es.htm') and
            c['excerpt_sha256']=='8a2e8e8221fcdb493fad38545583f0166b3f68f6254b0c150dd463949de168d8','ES control')
    out[OTHER]=dict(episode=key,date=day,question=q,version=v,clerk=a['url'],
                    proof=digest([a,c]),sources=[a['url'],c['url']],
                    fact='The House passed S. 5. Section 2 of the Senate text concerns custody.',limit=p['qualification'])
    require(set(out)==set(FIXED),'scope')
    return out


def reconcile(rows,ledger):
    if ledger:
        path,pin=ledger
        raw=Path(path).read_bytes()
        census.census(raw,pin)
        ref={x['id']:x for x in json.loads(raw)}
        for k,r in rows.items():
            require(all(ref[k][f]==r[g] for f,g in [('measure','episode'),('date','date'),('question','question')]),
                    'wrong census question')
    return dict(universe=sum(census.WIDTH),question_slots=len(rows),outside=sum(census.WIDTH)-len(rows),
                scope='All areas, 118th and 119th House. Immigration total unknown.',
                census_pin=ledger[1] if ledger else None)


def primary(owner,manifest):
    if not manifest:
        return None
    d=roles.run(Path(manifest[0]),manifest[1],owner)
    slot,=[s for s in d['slots'] if s['stratum']=='Immigration']
    if not slot.get('fact'):
        return None
    r=slot['fact']
    require(d['owner']==owner and r['key'] in PRIMARY[owner] and slot['key']==r['key'] and
            (r['owner'],r['day'],r['stage'],r['role'])==
            (owner,slot['index_date'],'House introduction','primary sponsor')
            and roles.catalog.window(r['key'],r['day']),'introduction identity')
    return dict(r,manifest=manifest[1],index_page=slot['page'],index_row=slot['row'])


def card(owner,issue,rows,states):
    """Same editorial questions for any bounded issue. No peer input."""
    require(owner in (F,M) and set(states)==set(rows),'scope')
    baseline={}
    standalone={}
    for k,r in rows.items():
        group=r['episode']
        baseline.setdefault(group,[]).append(k)
        if states[k]=='substantive':
            standalone.setdefault(group,[]).append(k)
    return dict(owner=owner,issue=issue,shared_question_baseline=baseline,
                participation_review=standalone,context=rows,receipt_state=states,
                rule='Review common events on their own evidence. Stages remain distinct within one episode. Unknowns stay outside attribution.',
                headline=None,rank=None)


def health_card(owner,frame,core,packet=None):
    checked=health.review(owner,frame,core,packet)
    rows={k:dict(episode=r['episode'],fact=checked['rows'][k]['context']) for k,r in checked['requests'].items()}
    return card(owner,'Health',rows,{k:('ambiguous' if r['conflict'] else r['xml'])
                                    for k,r in checked['rows'].items()})


def review(owner,rows,packet=None,manifest=None,ledger=None):
    require(owner in (F,M) and rows==cases(),'source drift')
    frame=digest(rows)
    requests={k:dict(owner=owner,id=k,episode=r['episode'],date=r['date'],question=r['question'],
                     version=r['version'],source=r['clerk'],proof=r['proof']) for k,r in rows.items()}
    states={}
    raw_keys={XML23:OTHER}
    if packet is not None:
        require(type(packet.get('rows'))==list and packet==dict(owner=owner,frame=frame,rows=packet['rows']),'edition')
        for r in packet['rows']:
            k=r['id']
            require(k in rows and r['state'] in health.STATES and
                    re.fullmatch('[a-f0-9]{64}',r['raw']) and r['raw']!='0'*64 and
                    (k!=OTHER or r['raw']==XML23) and raw_keys.setdefault(r['raw'],k)==k and
                    r==dict(requests[k],state=r['state'],raw=r['raw']),'unbound event')
            states[k]=r['state'] if k not in states else 'ambiguous'
    for k in rows:
        states.setdefault(k,'unknown')
    intro=primary(owner,manifest)
    sponsor,co=COUNTS[owner]
    return dict(card(owner,'Immigration',rows,states),frame=frame,requests=requests,
                coverage=reconcile(rows,ledger),role_screen=dict(nominee=PRIMARY[owner],introduction_only=intro,
                previous_index_date_cutoff='2026-12-09',indexed_primary=sponsor,
                primary_outside_nomination=sponsor-1,cosponsors_unscreened=co,
                issue_text='Requires separate IH provision and scope review. No role is a vote.'))


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows=cases()

    def test_boundaries(self):
        for owner in (F,M):
            base=review(owner,self.rows)
            self.assertEqual(base['coverage']['outside'],1946)
            self.assertEqual(len(base['shared_question_baseline']),2)
            self.assertIsNone(base['role_screen']['introduction_only'])
            self.assertFalse(base['participation_review'])
            self.assertIsNone(base['headline'])

    def test_synthetic_counterfactual(self):
        for owner,peer in ((F,M),(M,F)):
            base=review(owner,self.rows)
            def use(*items):
                return review(owner,self.rows,dict(owner=owner,frame=base['frame'],rows=list(items)))
            def hit(k):
                return dict(base['requests'][k],state='substantive',raw=XML23 if k==OTHER else ('1' if k==FINAL else '2')*64)
            one,two,three=map(hit,(OTHER,FINAL,ALT))
            self.assertEqual(use(one)['participation_review'],{'119s5':[OTHER]})
            both=use(one,two)
            self.assertEqual(both['receipt_state'][ALT],'unknown')
            self.assertEqual(len(both['participation_review']),2)
            self.assertEqual(use(one,two,three)['participation_review']['118hr2494'],[ALT,FINAL])
            self.assertEqual(use(one,one)['receipt_state'][OTHER],'ambiguous')
            self.assertNotIn('118hr2494',use(one,dict(two,state='nonvoting'))['participation_review'])
            for edit in (dict(owner=peer),dict(version='ENR'),dict(raw='1'*64),dict(source=two['source']),dict(id=ALT)):
                with self.assertRaises(ValueError):use(dict(one,**edit))

            with self.assertRaises(ValueError):use(two,dict(three,raw=two['raw']))

    def test_synthetic_role(self):
        from unittest.mock import patch
        fact=dict(owner=M,key='118hr4726',day='2023-07-01',stage='House introduction',role='primary sponsor')
        def check(**edits):
            slot=dict(stratum='Immigration',page='synthetic',row=1,key=fact['key'],index_date=fact['day'],
                      fact=dict(fact,**edits))
            with patch.object(roles,'run',return_value=dict(owner=M,slots=[slot])):
                return review(M,self.rows,manifest=('synthetic','dummy'))
        self.assertFalse(check()['participation_review'])
        for edit in (dict(role='cosponsor'),dict(owner=F),dict(day='2025-01-05'),dict(key='119hr4726')):
            with self.assertRaises(ValueError):check(**edit)

    def test_transfer(self):
        self.assertEqual(len(health_card(F,*health.inputs())['shared_question_baseline']),3)


def sheet(result):
    lines=[f"## {result['issue']} · {result['owner']} · private review",
           'Read the baseline by episode. Only the stage named in the participation column has owner evidence.',
           '', '| Episode | Shared questions | Participation available for review |',
           '|---|---|---|']
    for key,actions in result['shared_question_baseline'].items():
        joined=result['participation_review'].get(key,[])
        lines.append(f"| {key} | {', '.join(actions)} | {', '.join(joined) or 'Withheld'} |")
    lines.append('')
    for k,r in result['context'].items():
        lines.append(f"- {k} ({result['receipt_state'][k]}) · {r['fact']} "+r.get('limit',''))
        for url in r.get('sources',[]): lines.append('  - '+url)
    if 'role_screen' in result:
        role=result['role_screen']
        intro=role['introduction_only']
        lines.extend(['','### Separate primary introduction',
                      (intro['key']+' · '+intro['day']+' · '+intro['locator'] if intro else
                       'Exact status and member-index join pending in this replay.'),
                      role['issue_text'], '',
                      'Three of 1,949 House question slots. The remaining 1,946 have no assessment here. '
                      'The Immigration denominator is unknown.',
                      f"Earlier all-issue index screen — {role['indexed_primary']} primary entries, one nomination. "
                      f"All {role['cosponsors_unscreened']} cosponsor entries outside this test."])
    return '\n'.join(lines+['',result['rule'],'No headline or rank.'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('owner',choices=(F,M))
    for name in ('evidence','roles','census'):
        p.add_argument('--'+name,nargs=2)
    p.add_argument('--sheet',action='store_true')
    a=p.parse_args()
    doc=json.loads(roles.catalog.load(Path(a.evidence[0]),a.evidence[1]),object_pairs_hook=unique) if a.evidence else None
    result=review(a.owner,cases(),doc,a.roles,a.census)
    print(sheet(result) if a.sheet else json.dumps(result,indent=2))
