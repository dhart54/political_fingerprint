"""Freeze at 5c1841a2b58d5e3ff5ec4ab6c74dae3b21906bad.
Select every recommit question in the September 16 Health shared action core,
the verified 348 motion plus 349 and 11 as passage controls, and all four
archived amendments to rules in rule-questions/four.ndjson. Collapse exact
House keys. Stop on conflicts. No selection on outcome or owner.
Review separately printed instructions first, then disposition bridges from
amendments to rules. No priority from a title, mere adjacency or missing context.
Only a verified floor instrument can fill operative scope. Later prints and
policy bills cannot. No inference of novelty from an absent owner inventory.
"""
# Secondary stratum after zero Health recommit hits: audit all four companion
# rule adoption questions as independent questions. Require complete voted
# resolution text for whole-rule scope. Partial extracts qualify only for
# the specific amendment effect. Do not count downstream policy votes.

from collections import Counter
from datetime import date
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
import unittest

import test_adjacent_scope as adj
from area_audit import HERE, check, read
sys.path.insert(0,str(HERE.parent/'rule-questions'))
import four

DESIGN='e15e58516ac9d1c0ee64283ad0d66134f863df6e43fd20718f5fe235ae5f2277'
CORE='ca7859adbc775e0844bb17aadcf0b25a392b2ccfa1590c8f9ae86e92147880e3'
WIDTH=(724,517,362,346)
FIELDS={'id','date','measure','question','outcome'}
# Optional offline input: independently pinned UTF-8 JSON array, exactly FIELDS.
# id house:119:1:348, date 2025-12-17 (civil roll date), measure 119hr6703,
# question On Motion to Recommit, outcome Failed. Use Clerk spellings or
# null for absent fields other than id. No marks or owner data. Pin outside
# this script. The optional join never expands the predeclared proof cohort.


def ref(key):
    year=int(key[:4])
    return f'house:{118+(year-2023)//2}:{1+(year-2023)%2}:{int(key[4:])}'


def receipt(step,field):
    return dict(url=step['url'],field=field,sha256=sha256(step[field].encode()).hexdigest())


def item(key,day,measure,clerk,status,source,reason,**other):
    header=clerk['header']
    check(clerk['url']=='https://clerk.house.gov/Votes/'+key,'roll mismatch')
    return dict(id=ref(key),date=day,measure=measure,question=header[2].removeprefix('Vote Question: '),
                outcome=header[-1].removeprefix('Status: '),clerk=clerk['url'],
                scope=status,operative=source,reason=reason,**other)


def cohort():
    check(sha256(Path(__file__).read_bytes().split(b'\nfrom collections import',1)[0]).hexdigest()
          ==DESIGN,'design changed')
    actions=read('../../docs/editorial/shared_candidates/house_119_health_20260916/generated/'
                 'shared_action_core.json',CORE)['actions']
    check(len({a['action_id'] for a in actions})==len(actions)==115 and
          all(a['exact_question'] for a in actions),'core drift')
    matches=[a['action_id'] for a in actions if 'recommit' in a['exact_question'].lower()]
    check(not matches,'re-freeze before adding rows')
    health=adj.h.packet()
    adj.h.verify(health)
    r=health['recommit']
    later=health['later']
    rows=[item('2025348','2025-12-17','119hr6703',r['clerk'],'as_read',
               [receipt(health['ordered'],'text')],'Separate instructions cannot supply the motion.',
               outside=receipt(health['material'],'text'),later=ref('202611'),
               result=receipt(r['result'],'text')),
          item('2025349','2025-12-17','119hr6703',health['clerk'],'passage_control',None,
               'Different question. Only section 102 checked here.',
               section=receipt(health['floor'],'text')),
          item('202611','2026-01-08','119hr1834',later['clerk'],'passage_control',None,
               'Different bill. Resulting House print only.',eh=receipt(later,'section'))]
    manifest=four.pinned(four.HERE/'four.ndjson',four.SCOPE)
    proof=json.loads(four.pinned(four.HERE/'four.json',four.PROOF))
    for line in manifest.splitlines():
        row=json.loads(line)
        k=row['roll']
        p=proof[k]
        companion,passed=four.identity(row,p)
        effect=four.scope(row,p)
        rec=p['record']
        check('Clerk read as follows: ' in rec['offer'],'no reading')
        rows.append(item(k,row['recorded'],row['measure'],p['clerk'],'as_read',
                         [receipt(rec,'offer')],effect,companion=ref(companion),
                         result=receipt(rec,'result'),bridge=receipt(p['digest'],'bridge')))
        # Only these two cases matched the entire recorded addition against
        # retained reported and engrossed bodies in four.scope. Preserve the
        # distinction between reconstructed scope and a floor reading.
        joined=k in ('2023293','2025188')
        base=receipt(p['reported'],'body')
        rows.append(item(companion,'2025-07-03' if k=='2025188' else row['recorded'],
                         row['measure'],p['resolution'],'reconstructed' if joined else 'held',
                         [base,receipt(rec,'offer')] if joined else None,
                         'Reported body plus agreed addition, checked against EH.' if joined else
                         ('Only selected sections retained.' if passed else
                          'Reported text alone lacks confirmation of full floor version.'),
                         amendment=ref(k),reported=base,result=receipt(rec,'nextResult'),
                         resulting=receipt(p['adopted'],'body') if passed else None))
    check(len(rows)==len({r['id'] for r in rows})==11,'duplicate')
    return rows


def unique(pairs):
    out={}
    for k,v in pairs:
        check(k not in out,'duplicate field')
        out[k]=v
    return out


def ledger(blob,pin):
    check(sha256(blob).hexdigest()==pin,'ledger digest')
    rows=json.loads(blob.decode('utf8'),object_pairs_hook=unique)
    check(type(rows) is list,'expected array')
    indexed={}
    expected={ref(str(y)+str(n)):y for y,w in enumerate(WIDTH,2023) for n in range(1,w+1)}
    for row in rows:
        check(type(row) is dict and set(row)==FIELDS and all(
              x is None or type(x) is str and x.strip() for x in row.values()),'stripped schema')
        k=row['id']
        check(k in expected and k not in indexed,'duplicate or unexpected id')
        if row['date']:
            day=date.fromisoformat(row['date'])
            check(day.year==expected[k] and day.isoformat()==row['date'],'wrong date')
        if row['measure']:
            check(re.fullmatch(k.split(':')[1]+r'(?:hr|s|[hs](?:jres|conres|res))[1-9][0-9]*',
                               row['measure']),'measure')
        indexed[k]=row
    check(indexed.keys()==expected.keys(),'incomplete census')
    return indexed


def audit(rows,index=None):
    queue=[]
    held=[]
    controls=[]
    checks=[]
    conflicts={r['id'] for r in rows if index is not None and
               (r['id'] not in index or any(index[r['id']][k]!=r[k] for k in FIELDS))}
    for r in rows:
        key=r['id']
        if key in conflicts:
            held.append([key,'metadata missing or conflicting'])
        elif any(r.get(k) in conflicts for k in ('amendment','companion','later')):
            held.append([key,'linked metadata missing or conflicting'])
        elif r['scope']=='passage_control':
            controls.append(key)
        elif not r['operative']:
            held.append([key,r['reason']])
        elif r['scope']=='as_read':
            # One review per linked pair. The rule outcome can be cited even
            # when the whole rule text is held. Never promote policy passage.
            queue.append([1 if 'outside' in r else 2,key,r['reason']])
        else:
            checks.append(key)
    result=dict(screened_health_core=115,core_recommit_hits=0,questions=len(rows),
                procedure_controls=9,known_scope=dict(Counter(r['scope'] for r in rows)),
                scope_review=sorted(queue),priority_held=sorted(held),
                reconstructed_checks=sorted(checks),passage_controls=sorted(controls),
                new_primary_records=0,owner_novelty=None,census=None,records=rows)
    if index is not None:
        outside=set(index)-{r['id'] for r in rows}
        result['census']=dict(total=len(index),outside_slice=len(outside),
            recommit_discovery_only=sorted(k for k in outside
                if 'recommit' in (index[k]['question'] or '').lower()),
            unknown_question=sum(index[k]['question'] is None for k in outside))
    return result


class Gap(unittest.TestCase):
    def test_partition(self):
        a=audit(cohort())
        self.assertEqual(a['known_scope'],dict(as_read=5,reconstructed=2,held=2,passage_control=2))
        self.assertEqual([r[0] for r in a['scope_review']],[1,2,2,2,2])
        self.assertEqual({k for k,_ in a['priority_held']},{ref('202641'),ref('2026124')})
        self.assertIsNone(a['census'])

    def test_donor(self):
        m,passage,later=cohort()[:3]
        self.assertEqual(m['operative'][0]['url'],m['outside']['url'])
        self.assertNotEqual(m['operative'][0]['sha256'],m['outside']['sha256'])
        for x in (m['outside'],passage['section'],later['eh']):
            p=adj.h.packet()
            p['ordered']['text']=next(v[x['field']] for v in
                (p['material'],p['floor'],p['later']) if v['url']==x['url'])
            with self.assertRaises(ValueError):
                adj.h.verify(p)

    def test_contract_only(self):
        # Synthetic nulls for key validation, never returned as census results.
        fixture=[dict(id=ref(str(y)+str(n)),date=None,measure=None,question=None,outcome=None)
                 for y,w in enumerate(WIDTH,2023) for n in range(1,w+1)]
        def parse():
            blob=json.dumps(fixture).encode()
            return ledger(blob,sha256(blob).hexdigest())
        self.assertEqual(len(parse()),1949)
        fixture[-1]=fixture[0]
        with self.assertRaises(ValueError):
            parse()

    def test_missing(self):
        rows=cohort()
        index={r['id']:{k:r[k] for k in FIELDS} for r in rows}
        for value in (None,'On Passage'):
            index[ref('2025348')]['question']=value
            self.assertNotIn(ref('2025348'),[q[1] for q in audit(rows,index)['scope_review']])
        index[ref('2025189')]['date']='2025-07-02'
        self.assertIn([ref('2025188'),'linked metadata missing or conflicting'],
                      audit(rows,index)['priority_held'])
        for blob in (b'[]',b'[{"id":"x","id":"y"}]',b'[{"owner":1}]'):
            with self.assertRaises(ValueError):
                ledger(blob,sha256(blob).hexdigest())


if __name__=='__main__':
    check(len(sys.argv) in (1,3),'python -B test_procedure_gap.py [SHA256 stripped.json]')
    idx=None if len(sys.argv)==1 else ledger(Path(sys.argv[2]).read_bytes(),sys.argv[1])
    print(json.dumps(audit(cohort(),idx),sort_keys=True,indent=2))
