"""Private direction-free comparison. No retrieval, XML, projections or ranking inputs.
python -B test_health_participation.py OWNER [STRIPPED_JSON EXTERNAL_SHA]
Use one separately authenticated packet per owner. Run without packet to
emit requests. For each certified request append basis ('capture' for
independently verified governed Clerk extract or 'xml' for exact XML),
state (substantive/nonvoting/present_only/missing/ambiguous). Envelope
{owner,frame,rows}. Include only positively checked source metadata. A
digest checks transport integrity. The separate operator must authenticate
the origin, exact metadata, name-ID, uniqueness and classification. Never
derive XML verification from the existence of a governed source capture.
"""
import json
import sys
import unittest
from pathlib import Path

import test_health_competitors as comp

b=comp.b
F,M=comp.editor.F,comp.editor.M
C,A,V=b.CONDITION,b.AUTH,'house:119:2:180'
BASIS=('capture','xml')
STATES=('substantive','nonvoting','present_only','missing','ambiguous')
PURPOSE={
    C:'H.R. 27 · Proposed certification condition. The amendment failed. No inference about passage or effects.',
    A:'H.R. 2483 · Renewal package. The later law authorizes funding. Package participation cannot establish a section-level position or spending.',
    V:'S. 2393 · St. Louis VA facility project. The Senate print authorizes a FY2026 project up to $1,762,668,000. House action cannot establish appropriation or construction.'}


def inputs():
    b.inv.pinned(Path(comp.__file__),'11887fbf6af176bd972f8103c4fa0d0d639765b05233cda8dde8f580632c0132')
    frame=b.freeze()
    core=comp.corpus()
    screened=comp.screen(frame,core)
    b.need(screened[V]['independent_print']['version']=='es' and
           screened[V]['independent_print']['mechanisms'][0]['group']=='facility-authorization','facility proof')
    comp.editor.gate.verify_sources(frame,comp.editor.gate.export('Health'),b.justice.documents(*b.justice.sources()))
    return frame,core


def requests(owner,frame,core):
    b.need(owner in (F,M) and b.digest(frame)==b.SCOPE_PIN,'owner or frame')
    out={}
    for k in (C,A,V):
        q=frame['questions'][k]
        a=core[k]
        ref,=a['action_outcome_source_identities']
        b.need(ref['source_id']==q['source'] and ref['raw_sha256']==q['raw_sha256']
               and a['action_id']==k and a['exact_question']==q['question']
               and a['action_date']==q['day'] and a['legislative_stage']==q['stage'],'metadata')
        out[k]=dict(owner=owner,id=k,date=q['day'],stage=q['stage'],episode=q['episode'],
                    question=q['question'],source=q['source'],raw=q['raw_sha256'],
                    governed=ref['governed_bytes_sha256'],action=a['action_core_sha256'])
    return out


def review(owner,frame,core,packet=None):
    expected=requests(owner,frame,core)
    evidence={k:{} for k in expected}
    if packet is not None:
        b.need(type(packet)==dict and type(packet.get('rows'))==list and
               packet==dict(owner=owner,frame=b.SCOPE_PIN,rows=packet['rows']),'packet')
        for r in packet['rows']:
            k,src,state=r['id'],r['basis'],r['state']
            b.need(k in expected and src in BASIS and state in STATES and
                   r==dict(expected[k],basis=src,state=state),'binding')
            lane=evidence[k]
            lane[src]=state if src not in lane else 'ambiguous'
    rows={}
    for k,recs in evidence.items():
        conflict=len(set(recs.values()))>1
        rows[k]=dict(context=PURPOSE[k],capture=recs.get('capture','unknown'),
                     xml=recs.get('xml','unknown'),conflict=conflict,
                     participation_review=('hold' if conflict or 'substantive' not in recs.values()
                                           else 'exact XML' if recs.get('xml')=='substantive'
                                           else 'capture only'))
    def eligible(key,strict):
        return rows[key]['participation_review'] in (('exact XML',) if strict else ('exact XML','capture only'))
    def slate(strict):
        return dict(condition_amendment=C if eligible(C,strict) else None,
                    renewal_package=A if eligible(A,strict) else None,
                    project_authorization=V if eligible(V,strict) else None)
    return dict(owner=owner,frame=b.SCOPE_PIN,requests=expected,rows=rows,
                editorial_questions={'allow_certified_extract':slate(False),'require_exact_xml':slate(True)},
                rule='Only a substantive record opens a participation question. Never substitute another measure for a held question.',
                separate_family='H.R. 980 §5 and H.R. 3123 §3 propose alternative pension endpoints. One timing family held for Health scope. Survivor routing is a separate provision.',
                boundary='Three of 115 questions. No introductions in this denominator. No member direction, initiative, issue approval or comparative preference.',
                lead=None,score=None)


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f,cls.c=inputs()

    def run_rows(self,o,rows):
        return review(o,self.f,self.c,dict(owner=o,frame=b.SCOPE_PIN,rows=rows))

    def test_one_receipt(self):
        for o in (F,M):
            for k,r in requests(o,self.f,self.c).items():
                hit=dict(r,basis='capture',state='substantive')
                out=self.run_rows(o,[hit])
                plans=out['editorial_questions']
                self.assertEqual([x for x in plans['allow_certified_extract'].values() if x],[k])
                self.assertFalse(any(plans['require_exact_xml'].values()))
                ok=self.run_rows(o,[hit,dict(hit,basis='xml')])
                self.assertEqual(ok['editorial_questions']['require_exact_xml'],plans['allow_certified_extract'])
                self.assertIsNone(ok['lead'])
                self.assertIsNone(ok['score'])

    def test_missing_and_ambiguous(self):
        for o in (F,M):
            r=dict(requests(o,self.f,self.c)[V],basis='capture',state='substantive')
            for state in STATES[1:]:
                out=self.run_rows(o,[dict(r,state=state)])
                self.assertEqual(out['rows'][V]['capture'],state)
                self.assertEqual(out['rows'][V]['participation_review'],'hold')
            for rows in ([],[r,r],[r,dict(r,basis='xml',state='nonvoting')]):
                self.assertEqual(self.run_rows(o,rows)['rows'][V]['participation_review'],'hold')

    def test_denials(self):
        for o,peer in ((F,M),(M,F)):
            r=dict(requests(o,self.f,self.c)[A],basis='capture',state='substantive')
            for update in (dict(owner=peer),dict(date='2025-06-05'),dict(stage='amendment'),
                           dict(raw='0'*64),dict(governed='a'*64),dict(extra='unexpected'),dict(id=C)):
                with self.assertRaises(ValueError):
                    self.run_rows(o,[dict(r,**update)])


if __name__=='__main__':
    owner,*args=sys.argv[1:]
    b.need(len(args) in (0,2),'expected owner and optional private stripped file with independent pin')
    packet=json.loads(b.inv.pinned(Path(args[0]),args[1]),object_pairs_hook=comp.unique) if args else None
    print(json.dumps(review(owner,*inputs(),packet),indent=2))
