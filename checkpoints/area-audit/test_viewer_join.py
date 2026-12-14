"""Offline fixture only. Run python -B -m unittest test_viewer_join.

Call audit(owner, edition, inventory, viewer, pins) once per owner and scope.
edition is the shared frozen evidence-manifest SHA256, never a date or a
viewer build ID. Independently trust each stripped input digest under
(owner, edition, kind) before joining. Do not derive trust from incoming
payloads. The viewer pin must attest its mapping to that evidence edition.
No attestation means no comparison. Scope belongs in the manifest.

Each input has owner, edition and rows. Each row has action (opaque exact
action ID), stage, role and source (SHA256 of exact action-stage proof).
Inventory adds state and receipt (SHA256 of the independently validated
owner review, null only for unknown). No ballots or prose. Admission here
is for the stated audit scope only. It grants no display permission.
"""
import hashlib
import json
from pathlib import Path
import re
import unittest


def pin(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=True).encode()).hexdigest()


def check(ok):
    if not ok:
        raise ValueError('unbound or conflicting selection input')


def sha(value):
    return type(value) is str and re.fullmatch('[0-9a-f]{64}', value) and value != '0'*64


def token(value):
    return type(value) is str and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._:/-]*', value)


def audit(owner, edition, inventory, viewer, pins):
    check(token(owner) and sha(edition))
    states = ('eligible', 'known_excluded', 'held', 'unknown')
    fields = {'action', 'role', 'stage', 'source'}
    def index(doc, kind):
        check(type(doc) is dict and set(doc) == {'owner','edition','rows'}
              and doc['owner'] == owner and doc['edition'] == edition
              and type(doc['rows']) is list and pins.get((owner, edition, kind)) == pin(doc))
        out = {}
        for row in doc['rows']:
            extra = {'state','receipt'} if kind == 'inventory' else set()
            check(type(row) is dict and set(row) == fields | extra)
            check(all(token(row[k]) for k in ('action','stage','role')) and sha(row['source']))
            key = (row['action'], row['role'])
            check(key not in out)
            if extra:
                check(row['state'] in states and (sha(row['receipt']) or
                      (row['state'] == 'unknown' and row['receipt'] is None)))
            out[key] = row
        return out
    inv, seen = index(inventory, 'inventory'), index(viewer, 'viewer')
    result = {side: {s: [] for s in states} for side in ('selected','not_in_view')}
    result['outside_inventory'] = []
    for key in sorted(inv.keys() | seen.keys()):
        if key not in inv:
            result['outside_inventory'].append(key)
            continue
        if key in seen:
            check(all(inv[key][k] == seen[key][k] for k in fields))
        result['selected' if key in seen else 'not_in_view'][inv[key]['state']].append(key)
    return result


class Join(unittest.TestCase):
    def setUp(self):
        self.owner, self.ed = 'fixture-A', pin('fixture manifest')
        self.rows = [dict(action='a'+str(i), stage='IH', role='sponsor',
                          source=pin(['source',i]), state=s,
                          receipt=None if s == 'unknown' else pin(['A',i,s]))
                     for i,s in enumerate(('eligible','known_excluded','held','unknown','eligible'))]
        self.inv = dict(owner=self.owner, edition=self.ed, rows=self.rows)
        self.view = dict(owner=self.owner, edition=self.ed, rows=[
            {k:v for k,v in r.items() if k not in ('state','receipt')} for r in self.rows[:4]])
        self.pins = self.freeze()

    def freeze(self):  # test issuer only
        return {(self.owner,self.ed,k):pin(d) for k,d in
                [('inventory',self.inv),('viewer',self.view)]}

    def run_join(self, pins):
        return audit(self.owner,self.ed,self.inv,self.view,pins)

    def test_states_and_unobserved(self):
        self.view['rows'].append(dict(self.view['rows'][0],role='cosponsor'))
        result = self.run_join(self.freeze())
        self.assertEqual(result['outside_inventory'], [('a0','cosponsor')])
        for r in self.rows[:4]:
            self.assertEqual(result['selected'][r['state']], [(r['action'],'sponsor')])
        self.assertEqual(result['not_in_view']['eligible'], [('a4','sponsor')])

    def test_bad_inputs_even_when_resealed(self):
        for doc in (self.inv,self.view):
            for key,val in [('owner','fixture-B'),('edition',None),('edition',pin('later'))]:
                old=doc[key]
                doc[key]=val
                self.assertRaises(ValueError,self.run_join,self.freeze())
                doc[key]=old
            doc['rows'].append(doc['rows'][0])
            self.assertRaises(ValueError,self.run_join,self.freeze())
            doc['rows'].pop()
        for change in [dict(stage='ENR'),dict(source=pin('different')),dict(extra=True)]:
            old=self.view['rows'][0]
            self.view['rows'][0]=dict(old,**change)
            self.assertRaises(ValueError,self.run_join,self.freeze())
            self.view['rows'][0]=old
        self.rows[0]['receipt']=None
        self.assertRaises(ValueError,self.run_join,self.freeze())

    def test_missing_or_stale_seal(self):
        self.assertRaises(ValueError,self.run_join,{})
        self.view['rows'].pop()
        self.assertRaises(ValueError,self.run_join,self.pins)

    def test_archive_identity_only(self):
        # Existing formal roles. No personal selection or review is asserted.
        data = Path(__file__).resolve().parents[1]/'role-inventory'/'records.ndjson'
        raw = data.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         'e714171ad82bb160572f869e9ff44be1b9020987b90277d4811b1167d8235b00')
        rows = [json.loads(line) for line in raw.splitlines()]
        self.assertEqual(len(rows),len({r['key'] for r in rows}))
        self.assertEqual(len(rows),91)
        self.assertEqual(sum(r['cosponsors'] is None for r in rows),85)
        formal = next(r for r in rows if r['key']=='118hamdt484')
        self.assertEqual((formal['roll'],formal['parent'],formal['stage'],formal['receipt']),
                         ('2023497','118hr4665','floor_checked',
                          '5415a52281f34877a27ae9672b573bda43faba3c748c7d21ba797a5aa0552c98'))
        ledger = (data.parents[1]/'role-ledger'/'joined.ndjson').read_bytes()
        self.assertEqual(hashlib.sha256(ledger).hexdigest(),
                         'd04c26c58a557ea8f43752d03535b01b5e41faaf4483ff0b3275c9e22f273265')
        question, = [json.loads(line) for line in ledger.splitlines(keepends=True)
                     if hashlib.sha256(line).hexdigest()==formal['receipt']]
        for field, key in [('roll','roll'),('amendment_inherited','key'),('measure','parent'),
                           ('sponsor_id','sponsor'),('status_sha256','sha256')]:
            self.assertEqual(question[field],formal[key])
        # A synthetic viewer references the question, not formal sponsorship.
        row = dict(action=formal['roll'], stage='amendment_question',
                   role='question',source=formal['receipt'])
        self.inv['rows']=[dict(row, state='unknown',receipt=None)]
        self.view['rows']=[row,dict(row,action=formal['key'],role='sponsor',
                                   stage=formal['stage'],source=pin(formal))]
        result=self.run_join(self.freeze())
        self.assertEqual(result['selected']['unknown'],[('2023497','question')])
        self.assertEqual(result['outside_inventory'],[('118hamdt484','sponsor')])
        self.assertEqual(result['selected']['eligible'],[])
