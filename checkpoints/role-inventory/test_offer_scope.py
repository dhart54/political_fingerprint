"""Bounded source test. Group at the level of a program rule, not each line.
Compare target, intervention and qualifying scope. Count related clauses together
when they administer one intervention. Preserve independently operable provisions
within one offer. No outcome, title, author, docket number or topic in that key.
Manual reading of pinned extracts, not blind review. No extrapolation to law.
"""
import hashlib
import json
from pathlib import Path
import sys
import unittest

# Each entry: target, operation, scope, locator, literal extract anchors.
READINGS = {
 '064': [
  ('PL117-58 Highway Infrastructure Program','replace years',
   '2022 to 2027 and 2026 to 2031 including provisos',
   'p1 lines 3-11, title I subtitle A',
   ['The Highway Infrastructure Program','including in all provisos','‘‘2027’’','‘‘2031’’'])],
 '065': [
  ('23 USC 151(f)','insert annual amounts','FY27-31, $300/400/500/600/700 million',
   'p1 lines 1-10, bill p19 after line 10',
   ['section 151(f)', '$300,000,000','$400,000,000','$500,000,000','$600,000,000','$700,000,000'])],
 '063': [
  ('title I subtitle C state materials program','reimbursement, incentive and assistance',
   'low-emissions highway materials, reimbursement and incentive eligibility under (d)',
   'pp1-5 (b)-(i), (c)(3) cites (h) but authorization is in (i), cap interpretation held',
   ['incrementally higher cost','(2) INCENTIVE AMOUNT','(d) ELIGIBILITY','under subsection (h).',
    '(h) LOW-EMISSIONS','(i) AUTHORIZATION OF APPROPRIATIONS']),
  ('innovative domestic materials projects','allow qualifying projects and conditional advance contracts',
   'specified materials and process tests, delivery required before payment under (h)(6)(D)',
   'pp5-8, bill p86 after 16, p88 after 21, p91 line 24 and following',
   ['Page 86, after line 16','Page 88, after line 21','unless materials have been delivered',
    'Page 91, line 24','(m) ADVANCE MULTI-YEAR CONTRACTS'])],
 '061': [
  ('49 USC 22907(n)','state rail grant set-aside',
   'state and DC minimum with reduction for subsection (l) allocation',
   'p1 lines 1-18 and p2 lines 1-3, title X subtitle E',
   ['Section 22907','MINIMUM ALLOCATION','NONDUPLICATION','subsection (l)'])],
 '066': [
  ('bill p176 proposed (g)','fee exception','age 65 or older on fixed income',
   'p1 lines 1-3, bill p176 after line 23, underlying fee type unverified',
   ['Page 176, insert after line 23','aged 65','on a fixed income'])]}

FREEZE = '2c06610562167efa5952594da62d713d75ae1ba06a50420a38037d46a28ddb7b'
from test_bounded_roles import BODY, replay, t, check


def classify(texts):
    check(hashlib.sha256(json.dumps(READINGS,sort_keys=True).encode()).hexdigest()==FREEZE)
    check(READINGS.keys()==BODY.keys())
    checked = {}
    for n, clauses in READINGS.items():
        body = texts.get(n)
        if not isinstance(body,str) or t.sha(body)!=BODY[n]:
            continue
        check(all(anchor in body for clause in clauses for anchor in clause[-1]))
        checked[n]=clauses
    return checked


def mechanisms(rows):
    return {tuple(clause[:3]) for action,clauses in rows for clause in clauses}


def reconcile(texts):
    checked = classify(texts)
    roles = replay('committee')
    actions = t.union(t.archive())
    check({r['action'].split(':')[-1] for r in roles}==set(READINGS))
    out = []
    for row in actions:
        n = row['key'][6]
        check(row['extract_sha256']==BODY[n])
        out.append(dict(action=row['key'], source=row['document'], docket=row['event'],
                        meeting=row['meeting_date'], order=row['listing_order'], sha256=BODY[n], clauses=checked.get(n),
                        disposition=row['disposition'], committee_record=101 if n=='061' else None))
    return dict(actions=out, parent_episodes=len({r['action'][3] for r in out}),
                verified_groups=len(mechanisms(checked.items())),
                text_holds=sorted(READINGS.keys()-checked.keys()))


def load(path):
    texts={}
    for r in json.loads(Path(path).read_bytes()):
        n=r['n']
        check(n in BODY and n not in texts)
        texts[n]=r['body']
    return texts


class Test(unittest.TestCase):
    def test_distinct(self):
        # Different offer number, identical operative clauses, no additional breadth.
        rows=list(READINGS.items())
        self.assertEqual(len(mechanisms(rows)),6)
        self.assertEqual(mechanisms(rows),mechanisms(rows+[('synthetic',READINGS['065'])]))
        self.assertEqual(len(mechanisms([('064',READINGS['064']),('065',READINGS['065'])])),2)
        # Actual fee exception and state rail allocation are unrelated within this same parent.
        self.assertTrue(mechanisms([('066',READINGS['066'])]).isdisjoint(mechanisms([('061',READINGS['061'])])))
        self.assertEqual(len(mechanisms([('063',READINGS['063'])])),2)

    def test_held(self):
        result=reconcile({'064':'EXTENSION OF ELECTRIC VEHICLE CHARGING'})
        self.assertEqual(result['verified_groups'],0)
        self.assertEqual(result['text_holds'],sorted(BODY))
        self.assertEqual((len(result['actions']),result['parent_episodes']),(5,1))
        self.assertEqual({r['action'][6]:r['disposition'] for r in result['actions']},
            {'061':'recorded_not_agreed','063':'withdrawn','064':'voice_not_agreed',
             '065':'voice_not_agreed','066':'voice_not_agreed'})


if __name__=='__main__':
    # python -B test_offer_scope.py [JSON list of {n,body} from the archived extracts]
    # With no extracts, only the action and source routes survive.
    print(json.dumps(reconcile(load(sys.argv[1]) if sys.argv[1:] else {}),sort_keys=True))
