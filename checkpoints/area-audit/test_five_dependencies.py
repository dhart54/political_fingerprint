"""Offline audit of five custodian-reported direct amendment dependencies.
python -B test_five_dependencies.py
python -B test_five_dependencies.py house:119:1:32 offer
The scope is supplied, not extracted here. Hints describe external targets,
never inspected anchors, action dates or independent source attestations.
No private data input. Compare only locally opened neutral excerpts by stage
after independently binding a private candidate route and exact row.
"""
import json
from hashlib import sha256
from pathlib import Path
import sys
import unittest
import test_amendment_slots as slots
import test_retained_decisions as retained
from area_audit import check

D='house:118:1:700'
P='house:118:1:190'
A,B,J=slots.A,slots.B,slots.J
HINTS={D:'2023-12-06 H6166',P:'2023-04-20 H1890-6 PDF p. 2',
       A:'2025-03-25 H1241',B:'2025-03-25 H1241',J:'2025-02-06 H520-3'}
STAGES=('print','offer','voice','resume','decision')


def verify_scope():
    for mod,pin in [(slots,'8068ce235bee6080e29202b2f53d07b3d8ad00f3d4c6ede4bcf4c314d383cd85'),
                    (retained,'b0c6cfe4cb09b356dfdac3620199d584da0df8965c1fe2f4435009f4e13a0f71'),
                    (retained.join,'5cbae128b09ea719cc53b99034a963228e77fbe709a44dcbabb55cd6e04f4d7b')]:
        check(sha256(Path(mod.__file__).read_bytes()).hexdigest()==pin,'wrong audit source')
    clerk,index,prior=retained.join.archive()
    later=retained.inventory()
    check(len(prior)==7 and len(later)==42,'recheck prior intake')
    for key in ('2023700','2023190','202579'):
        check(all(key not in lane for lane in (clerk,index,prior,later)),
              'additional candidate requires independent review')


def catalog():
    verify_scope()
    controls=slots.evidence()
    result={}
    for uid in HINTS:
        row={}
        for doc in controls.get(uid,{}).get('docs',[]):
            stage={'question':'resume'}.get(doc['stage'],doc['stage'])
            check(stage not in row and doc['excerpt'] and doc['cite'],'duplicate or empty stage')
            row[stage]=dict(id=uid,stage=stage,locator=doc['locator'],cite=doc['cite'],
                            excerpt=doc['excerpt'],availability='binder_source')
        result[uid]=row
    voice=slots.edu.pair.lookup(B,'voice')
    check('ayes appeared to have it' in voice['excerpt'] and 'postponed' in voice['excerpt'],
          'preliminary only')
    result[B]['voice']=dict(id=B,stage='voice',locator=voice['locator'],cite=voice['source_link_only'],
                            excerpt=voice['excerpt'],availability='archive_only_preliminary')
    return result


def open_stage(records,uid,stage):
    check(uid in HINTS and stage in STAGES,'outside five amendment dependencies')
    return records[uid].get(stage,dict(id=uid,stage=stage,availability='held',
        reason='No independently bound span in this replay.'))


def assess(records,uid,observations):
    """Only the opened excerpts, no DOM text, owner data, or URLs alone.
    Each observation is exactly {id,stage,cite,excerpt}. Scope to one slot.
    """
    check(uid in HINTS,'unrecognized action')
    seen=set()
    for obs in observations:
        if type(obs)!=dict or set(obs)!={'id','stage','cite','excerpt'}:
            return 'invalid_projection'
        stage=obs['stage']
        if type(stage)!=str or stage in seen or stage not in STAGES:
            return 'conflict'
        d=records[uid].get(stage)
        if not d or d['availability']!='binder_source' or any(d[k]!=obs[k] for k in obs):
            return 'unsupported'
        seen.add(stage)
    if not records[uid]:
        return 'held'
    return 'opened_chain' if {'offer','resume','decision'}<=seen else 'unverified_chain'


def summary(records):
    out=[]
    for uid,hint in HINTS.items():
        row=records[uid]
        chain=all(k in row for k in ('offer','resume','decision'))
        if chain:
            check('So the amendment was rejected.'==row['decision']['excerpt'] and
                  '[Roll No. '+uid.split(':')[-1]+']' in row['resume']['excerpt'],'wrong disposition')
        out.append(dict(id=uid,external_hint=hint,anchor_match=None,
            sources={s:open_stage(records,uid,s)['availability'] for s in STAGES},
            decision='rejected' if chain else None,passage='outside amendment scope',
            candidate_opened=None))
    return out


class Five(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records=catalog()

    def observe(self,u,s):
        return {k:self.records[u][s][k] for k in ('id','stage','cite','excerpt')}

    def test_chains(self):
        self.assertEqual([r['decision'] for r in summary(self.records)],
                         [None,None,None,'rejected','rejected'])
        for u in (B,J):
            chain=[self.observe(u,s) for s in ('offer','resume','decision')]
            self.assertEqual(assess(self.records,u,chain),'opened_chain')
            self.assertEqual(assess(self.records,u,chain[1:]),'unverified_chain')
            self.assertEqual(assess(self.records,u,chain+chain),'conflict')
        self.assertEqual(open_stage(self.records,B,'print')['availability'],'held')
        self.assertIn('PART B',open_stage(self.records,J,'print')['excerpt'])

    def test_no_fallback(self):
        for uid in (D,P,A):
            self.assertEqual(assess(self.records,uid,[]),'held')
            for stage in STAGES:
                self.assertNotIn('excerpt',open_stage(self.records,uid,stage))
                self.assertEqual(assess(self.records,uid,[dict(self.observe(J if stage=='print' else B,stage),id=uid)]),'unsupported')
        for bad in [dict(self.observe(B,'voice'),stage='decision'),
                    dict(self.observe(J,'decision'),excerpt='So the bill was passed.'),
                    dict(self.observe(J,'offer'),excerpt=self.records[J]['base']['excerpt']),
                    dict(self.observe(J,'offer'),excerpt='')]:
            self.assertEqual(assess(self.records,bad['id'],[bad]),'unsupported')
        with self.assertRaises(ValueError):
            open_stage(self.records,'house:119:1:33','decision')


if __name__=='__main__':
    records=catalog()
    print(json.dumps(summary(records) if len(sys.argv)==1 else open_stage(records,*sys.argv[1:]),
                     ensure_ascii=False,sort_keys=True))
