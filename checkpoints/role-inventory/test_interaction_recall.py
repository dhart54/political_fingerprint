"""Offline, test only. Run python -B -m unittest test_interaction_recall here.
Frozen at 661399d942bdc7039b00624754668e1bc6f15f44 before testing:
118hr4665 and every attached amendment, all eight IH controls, both owner
masks. Require every known formal hit, no false admissions or lost unknowns.
Press/title and participation probes are synthetic, never actual member data.
"""
from collections import Counter, defaultdict
import json
import unittest
import inventory as inv

BASE = '118hr4665'
EDITION = 'e714171ad82bb160572f869e9ff44be1b9020987b90277d4811b1167d8235b00'


def formal(pid, row, role, evidence, channel):
    # evidence must be from the separately pinned role inventory.
    if channel != 'official' or role not in ('sponsor','cosponsors') or row != evidence:
        return 'unverified'
    ids = [evidence[role]] if role == 'sponsor' else evidence[role]
    return inv.classify(pid, ids)


def participation(owner, question, certificate, trusted):
    # Synthetic non-directional test issuer only. A question is not a certificate.
    if question['stage'] != 'floor_checked' or certificate is None:
        return 'unknown'
    key = (owner, EDITION, question['parent'], question['roll'], question['key'], question['receipt'])
    if trusted.get(key) != inv.digest(inv.enc(certificate)):
        return 'unknown'
    if certificate[:-1] != key or certificate[-1] not in ('participated','explicit_nonparticipation'):
        return 'unknown'
    return certificate[-1]


class Recall(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = inv.build()['records.ndjson']
        inv.check(inv.digest(raw)==EDITION, 'inventory drift')
        rows = list(map(json.loads,raw.splitlines()))
        cls.scope = [r for r in rows if r.get('parent')==BASE or r['stage']=='IH']
        cls.index = {r['key']:r for r in cls.scope}
        cls.xml = inv.archive({r['key']:dict(measure=r['key'],status_sha=r['sha256'])
                               for r in rows if r['kind']=='bill'})[BASE]

    def test_full_masks(self):
        self.assertEqual(len(self.index),59)
        self.assertEqual(len(self.scope),59)
        self.assertEqual(Counter(r['stage'] for r in self.scope),
                         dict(IH=8,status_only=14,floor_checked=34,text_hold=3))
        # Prior validated roles, independent of selection, filenames and issue labels.
        gold = {'F000477':set(), 'M001184':{('118hamdt484','sponsor'),
                ('119hconres38','sponsor'),('119hconres68','cosponsors')}}
        for pid in inv.PROFILES:
            actual = inv.masks(self.scope,pid)
            own = {(key,role) for part in actual.values() for role in ('sponsor','cosponsors')
                   for key in part[role]['own']}
            self.assertEqual(own,gold[pid])
            missing = {key for p in actual.values() for key in p['cosponsors']['unverified']}
            self.assertEqual(missing,{k for k in self.index if k.startswith('118')} |
                             {'119hconres84','119hconres108'})
            for key,r in self.index.items():
                for role in ('sponsor','cosponsors'):
                    expected = ('own' if (key,role) in gold[pid] else
                                'unverified' if role=='cosponsors' and key in missing else 'other_listed')
                    self.assertEqual(formal(pid,r,role,r,'official'),expected)
                for channel in ('member_press','title_mention'):
                    self.assertEqual(formal(pid,r,'sponsor',r,channel),'unverified')
                self.assertEqual(formal(pid,dict(r,stage='later'),'sponsor',r,'official'),'unverified')
                if r['kind']=='amendment':
                    parent = self.index[BASE]
                    for x,y in ((parent,r),(r,parent)):
                        self.assertEqual(formal(pid,x,'sponsor',y,'official'),'unverified')

    def test_reference_multiplicity_and_unknowns(self):
        counts = Counter()
        for child in self.xml.findall('amendments/amendment'):
            key = '118hamdt'+child.findtext('number')
            row = self.index[key]
            self.assertEqual(row['parent'],BASE)
            refs = child.findall('actions/actions/item/recordedVotes/recordedVote')
            counts[len(refs)] += 1
            self.assertEqual({v.findtext('rollNumber') for v in refs},
                             {row['roll'][4:]} if 'roll' in row else set())
            for pid in inv.PROFILES:
                self.assertEqual(participation(pid,row,None,{}),'unknown')
        self.assertEqual(counts,{0:13,4:31,5:6})
        self.assertEqual(len({r['roll'] for r in self.scope if 'roll' in r}),37)

    def test_synthetic_participation(self):
        q = self.index['118hamdt484']
        key = ('fixture-A',EDITION,BASE,'2023497','118hamdt484',q['receipt'])
        for state in ('participated','explicit_nonparticipation'):
            cert = key + (state,)
            trusted = {key:inv.digest(inv.enc(cert))}
            self.assertEqual(participation('fixture-A',q,cert,trusted),state)
            self.assertEqual(participation('fixture-B',q,cert,trusted),'unknown')
            self.assertEqual(participation('fixture-A',q,None,trusted),'unknown')
            self.assertEqual(participation('fixture-A',q,key+('missing',),trusted),'unknown')
            for change in [dict(stage='text_hold'),dict(roll='2023498'),dict(key=BASE),
                           dict(parent='119hr7567'),dict(receipt='different')]:
                self.assertEqual(participation('fixture-A',dict(q,**change),cert,trusted),'unknown')

    def test_two_issue_projections(self):
        # Synthetic overlapping labels. Preserve role rows, per-issue decisions and
        # source identity even when the same action appears under both labels.
        for pid in inv.PROFILES:
            merged = defaultdict(dict)
            for issue,review in [('scope-A','reviewed'),('scope-B','pending')]:
                for r in self.scope:
                    for role in ('sponsor','cosponsors'):
                        key = (pid,EDITION,r['key'],r['stage'],role,inv.digest(inv.enc(r)))
                        merged[key][issue] = (review,formal(pid,r,role,r,'official'))
            self.assertEqual(len(merged),118)
            for branches in merged.values():
                self.assertEqual([x[0] for x in branches.values()],['reviewed','pending'])
                self.assertEqual(branches['scope-A'][1],branches['scope-B'][1])
            self.assertEqual(len({r.get('parent',r['key']) for r in self.scope}),9)
