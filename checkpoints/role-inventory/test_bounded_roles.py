"""Offline from checkpoints/role-inventory: python -B test_bounded_roles.py
Two independent source editions. No issue review, member roll file or census.
The earlier files and their public-source pins anchor the reference side.
Container hashes are deterministic translations, never new attestations.
Cutoffs bound the selected events, not the acquisition dates or a status census.
"""
import hashlib
from pathlib import Path
import unittest
import test_health_role_shadow as h
import test_transport_offers as t
from test_action_export import check, pin, export, F
from test_coverage_report import report, encode

# ad8826904f1cb88a78c462199d4f2530dcf98e95, introduced print and prior index confirmation
HEALTH = '899acac2237653f6d798879ac1e07213d138da9796a4aa4e40fd4dee293d4da1'
SPONSOR = 'e7a70b37616134d1ad3d7334c27e6e2899b490153e50f1a3882e5d5520ab0308'
INTRO = 'c14d36ce3bfd23f1331fcec73268446e13b39da1e4adae0b7c682b8789280a04'
# 89f219ca4aac47a10c25f8457cafd783be535104, ordered docket and linked text pins
TRANSPORT = 'ff6bbbd105ee717a7f190a1a6aaf6ba5f84652ea97f252bc9b440c67661301b6'
DOCKET = '4e2810d4a5a689de8fc4db936c1bc887ab2cce4863a0f9f07e656f71a5cfd86f'
BODY = {
    '064':'0e965d62c1e19d101ef3c6d392cb0ba2ea3487100bce199041aae7484b165488',
    '065':'b913abcaf4386cc5f687954eb013893cfb93e14cb81863677d191ab5af229203',
    '063':'a3bf5c6a3fcaaf658ae91c98299e8c6e235e63191cad7a9fa4bee9fb26e6157b',
    '061':'3849b59fdb766e9592701f5b7070101aebf1fa2167c5ddf23b0b34fb6a106005',
    '066':'bc3fba534f08de38b90b3e5e4e05606dbcffd1de636fba436c1697928aef1e0b'
}


def reference(lane):
    if lane=='formal':
        return HEALTH, '119hr7733', '2026-02-26', [
            dict(action='119hr7733',day='2026-02-26',role='sponsor',stage='IH',
                 source=INTRO,receipt=SPONSOR)]
    check(lane=='committee')
    # One docket receipt, resolved by action key and distinct text fingerprint.
    return TRANSPORT, '119hr8870', '2026-05-21', [
        dict(action='committee:119:PW00:119211:119hr8870:ANS:'+n,day='2026-05-21',
             role='offer',stage='ANS',source=sha,receipt=DOCKET) for n,sha in BODY.items()]


def replay(lane):
    module = h if lane=='formal' else t
    check(hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest()==reference(lane)[0])
    if lane=='formal':
        state, detail = h.evidence(F,h.INDEX)
        check(state=='matched' and detail['actor']==F and detail['stage']=='Introduced in House')
        src = h.source(F,detail,h.INTRO)
        check(src['edition']=='BILLS-119hr7733ih' and src['original']==detail['original'])
        return [dict(action=h.KEY,day=detail['date'],role=detail['role'],stage=h.INDEX[3],
                     source=src['excerpt_sha256'],receipt=h.PIN)]
    rows = []
    for r in t.union(t.archive()):
        congress,committee,event,parent,stage,actor,n,role = r['key']
        check(actor==r['actor']==F and r['role']=='offered' and r['identity_source']==t.DIRECTORY)
        rows.append(dict(action=':'.join(('committee',congress,committee,event,parent,stage,n)),
                         day=r['meeting_date'],role=role,stage=stage,
                         source=r['extract_sha256'],receipt=t.PIN))
    return rows


def project(lane, rows):
    edition, parent, day, expected = reference(lane)
    envelope = dict(owner=F,edition=edition,coverage='bounded')
    trusted = dict(owner=F,edition=edition,pins={lane:pin(dict(envelope,rows=expected))})
    scope = dict(owner=F,edition=edition,mode='private',trusted_sha256=pin(trusted),
                 cutoff=day,boundaries={lane:parent+('-IH' if lane=='formal' else '-PW00-119211-ANS')},
                 episodes=[dict(action=r['action'],role=r['role'],episode=parent) for r in expected])
    docs = {lane:dict(envelope,rows=rows)}
    result = report(F,trusted,docs,scope,pin(scope))
    return dict(report=result,actions=export(F,trusted,docs)['actions'],
                trust='bounded source replay only', issue_review=None)


class Bounded(unittest.TestCase):
    def test_limits(self):
        for lane,n in [('formal',1),('committee',5)]:
            out=project(lane,replay(lane))
            r=out['report']
            self.assertEqual((r['observed_actions'],r['mapped_episodes']),(n,1))
            self.assertIsNone(r['queue'])
            self.assertIsNone(r['issue_pairs'])
            for name,record in r['lanes'].items():
                self.assertIsNone(record['denominator'])
                self.assertEqual(record['coverage'],'bounded' if name==lane else 'unavailable')
            self.assertTrue(all(x['issues'] is None for x in out['actions']))

    def test_no_splice(self):
        rows=replay('committee')
        for bad in [rows[:-1],rows+rows,replay('formal'),[dict(rows[0],role='sponsor')]+rows[1:],
                    [dict(rows[0],source=rows[1]['source'])]+rows[1:],
                    [dict(rows[0],receipt=SPONSOR)]+rows[1:]]:
            with self.assertRaises(ValueError):
                project('committee',bad)


if __name__=='__main__':
    print(encode({k:project(k,replay(k)) for k in ('formal','committee')}),end='')
