"""Private issue review. No owner inputs or policy preference.
python -B test_justice_draw.py OWNER [neutral-census.json justice-ids.json]
Without both files use custodian-certified identities only. A reviewed
print establishes scope at its own stage. It cannot certify the vote.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
import unittest

import test_justice_selection as earlier
from test_reader_dependencies import require, unique

CENSUS='d13e811c14c76c8091b3d9a2d87c2cb05910f541b4a44739a17c66b2d62a5ea7'
IDS='0ce149b23644c83c88eacebc1c6c24dca004c835c8976955cad1a0db85f4457a'
RES,RESTITUTION,COURTS,LAST=KEYS=(
 'house:118:1:252','house:118:2:361','house:119:1:274','house:119:2:209')
# Frozen by the prior draw, not by text availability. A joint resolution
# can have a passage question without being a House or Senate bill.
SUSPEND='On Motion to Suspend the Rules and Pass'
PLAN={
 RES:('118hjres44','2023-06-13','On Passage','eh','whole joint resolution'),
 RESTITUTION:('118s3706','2024-07-23',SUSPEND,'es','§2 pp. 2–3'),
 COURTS:('119hr5125','2025-09-17','On Passage','eh','§2(a), (b), (e)'),
 LAST:('119hr8428','2026-06-08',SUSPEND+', as Amended','eh','§2')}
# Direct review of the GPO Senate PDF and retained House XML.
# These are paraphrases. No raw PDF digest is asserted.
REVIEW={
 RESTITUTION:dict(kind='core',stage='Senate engrossment',format='pdf',
   fact='When ordering restitution under 18 USC 3663A, the court would order reimbursement by the defendant to the person assuming victim rights under (a)(2).',
   limit='Necessary and reasonable costs tied to investigation, proceedings or specified transport. This does not prove collection, general medical coverage or payment.'),
 COURTS:dict(kind='core',stage='House engrossment',format='xml',
   sha256='0df63fc02b31dc6cfe01a4ef1fa3cb87c02d5c56be9210da3910426ee02b47ed',
   fact='The House print would remove the D.C. Judicial Nomination Commission and its nomination list requirement and assign chief judge designation to the President.',
   limit='Applies to appointments on or after enactment. No actual appointment, immediate removal of sitting judges or elimination of Senate confirmation inferred.')}


def identity(k,r):
    require(tuple(r[field] for field in ('measure','date','question'))==PLAN[k][:3],'identity or stage')


def reconcile(ref,ids):
    require(earlier.draw(ids)==list(KEYS) and not set(ids)&earlier.PLAN.keys(),'changed draw or intersection')
    require(set(ids)<=ref.keys() and Counter(k[:11] for k in ids)==
            Counter(dict(zip([k[:11] for k in KEYS],(12,18,19,27)))),'strata')
    measures=[ref[k]['measure'] for k in ids]
    require(all(measures) and len(set(measures))==76,'unbound or duplicate measure')
    for k in KEYS:
        identity(k,ref[k])


def verify(census,ids):
    raw=Path(census).read_bytes()
    earlier.audit.gate.census(raw,CENSUS)
    ref={r['id']:r for r in json.loads(raw,object_pairs_hook=unique)}
    reconcile(ref,earlier.load((ids,IDS)))


def report(owner,*paths):
    require(owner in (earlier.F,earlier.M) and len(paths) in (0,2),'scope')
    if paths:verify(*paths)
    rows={}
    for k,(measure,date,question,version,locator) in PLAN.items():
        doc='BILLS-'+measure+version
        proof=REVIEW.get(k)
        info=dict(proof) if proof else dict(kind='held',needed=doc+' '+locator+' exact official wording')
        if proof:
            fmt=proof['format']
            info['source']=f'https://www.govinfo.gov/content/pkg/{doc}/{fmt}/{doc}.{fmt}'
        rows[k]=dict(episode=measure,date=date,question=question,document=doc,
                     locator=locator,**info)
    card=earlier.review.card(owner,'Justice',rows,{k:'unknown' for k in rows})
    return dict(card,verification='replayed' if paths else 'custodian draw only',
                census=sum(earlier.audit.gate.WIDTH),screen=76,not_drawn=76-len(rows),
                clause_reviewed=list(REVIEW),no_clause_review=76-len(REVIEW),
                initiative='Separate lane, no role binding to this draw.',
                prior_control_overlap=0)


class Test(unittest.TestCase):
    def test_bound(self):
        for o in (earlier.F,earlier.M):
            d=report(o)
            self.assertEqual(len(d['shared_question_baseline']),4)
            self.assertEqual((d['not_drawn'],d['no_clause_review']),(72,74))
            self.assertFalse(d['participation_review'])
            self.assertIsNone(d['rank'])
            for k in (RES,LAST):
                self.assertNotIn('source',d['context'][k])
                self.assertEqual(d['context'][k]['kind'],'held')
            self.assertIn('118s3706es',d['context'][RESTITUTION]['source'])
            self.assertIn('119hr5125eh',d['context'][COURTS]['source'])

    def test_stage(self):
        for k in KEYS:
            r=dict(zip(('measure','date','question'),PLAN[k]))
            identity(k,r)
            for change in (dict(measure='111hjres44'),dict(date='2025-01-01'),
                           dict(question='On Agreeing to the Resolution')):
                with self.assertRaises(ValueError):identity(k,dict(r,**change))

    def test_foreign(self):
        with self.assertRaises(ValueError):report(earlier.M,'single')
        with self.assertRaises(ValueError):verify(__file__,__file__)
        with self.assertRaises(ValueError):reconcile({},list(earlier.PLAN))
        self.assertEqual(len(set(k[:11] for k in KEYS)),4)


if __name__=='__main__':
    print(json.dumps(report(sys.argv[1],*sys.argv[2:]),indent=2))
