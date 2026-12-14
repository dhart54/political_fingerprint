"""Offline admission audit, checkpoints/area-audit. Run with no arguments.
The two review limits summarize separate minimized source readings. They do
not attest packet bytes, relative preference, issue approval or any owner.
Only the existing public introduction is a trusted actor control here.
"""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import test_health_source_review as view
sys.path.insert(0, str(Path(__file__).resolve().parent.parent/'role-inventory'))
try:
    import test_role_source_pair as pair
finally:
    sys.path.pop(0)

b = view.b
DOCKET = pair.ITEM
INTRO = '119hr7733'
# Review scope includes the particular dependency, not the whole instrument.
LIMITS = {
    b.CONDITION: ('Health','amendment','2025-02-06','offer','decision',
                  'Joint overdose-outcome certification was proposed and rejected. '
                  'No eventual language or impact established.'),
    b.AUTH: ('Health','final_passage','2025-06-04','floor_record','public_law',
             'Renewed authorization in the later statute. Spending and correspondence with House wording remain unverified.')
}


def inspect(uid):
    for mod, digest in [(view,'f5eff3138128a5e217383a6ca43c253fe612b143b2a78f9ea0189b4da13f7707'),
                        (pair,'7bd82a476af1b24530af6c0da49cf0d28725ebe64627da63cf93dc87ad985f29')]:
        b.inv.pinned(Path(mod.__file__), digest)
    if uid in LIMITS:
        issue,stage,day,first,second,limit = LIMITS[uid]
        row = view.read(uid,'why')
        ref = row['required_receipt']
        b.need((row['id'],row['day'],row['stage']) == (uid,day,stage)
               and ref['frame_sha256']==b.SCOPE_PIN and 'fact' in row
               and {first,second} <= row['local_sources'].keys(), 'source chain held')
        return dict(issue=issue,stage=stage,day=day,limit=limit,
                    source_actions=[f'test_health_source_review.py {uid} {k}' for k in (first,second)],
                    review='limited issue context', required=ref)
    if uid==DOCKET:
        d=pair.inspect_case('B',pair.health.M,'Evidence',uid,pair.READ)
        b.need(d['identity']==pair.Identity.NAMED and d['scope']==pair.Scope.CONTEXT
               and d['member_id'] is None and d['amendment_text'] is None
               and d['committee_record']['disposition']=='adopted-by-voice'
               and d['committee_record']['reported_role']=='committee_offerer'
               and d['excerpt_sha256']=='c4fc2d82edf2ca245c8c4a220b7a4b8a1903c298aad5da2e1904bf6cc1b73fde'
               and d['edition']=='Judiciary 115787 ANS #6' and d['date']=='2023-04-19',
               'committee evidence changed')
        return dict(issue='Immigration',stage=d['edition'],day=d['date'],
                    limit='Committee adopted the offered amendment by voice. No individual ballot.',
                    source_actions=[d['original'],d['locator']],review='committee history only',
                    required='Exact docket-linked No. 6 text and independent issue review. '
                             'An official action-specific ID must bind the named offerer.')
    b.need(uid==INTRO,'no reviewed source for that question')
    r=view.gate.role.introduction()
    b.need((r['key'],r['owner'],r['scope'],r['stage'],r['day'],r['receipt'])==
           (INTRO,pair.health.F,'outside frozen 115','IH','2026-02-26',
            'e7a70b37616134d1ad3d7334c27e6e2899b490153e50f1a3882e5d5520ab0308'),
           'wrong introduction')
    return dict(issue='Health',stage='IH',day=r['day'],source_actions=[r['url'],r['locator']],
                limit='Introduction only. Outside the frozen 115.',review='role only',
                required='Independent issue review in a scope admitting introductions.')


def audit(uid, issue, stage, owner):
    b.need(owner in (pair.health.F,pair.health.M), 'unknown owner')
    row=inspect(uid)
    b.need((issue,stage)==(row['issue'],row['stage']), 'different issue or stage')
    # No user-supplied certification. Closed set of authenticated owner events.
    actor = uid==INTRO and owner==pair.health.F
    holds=['Independent finding-level approval absent']
    if not actor:
        holds.append('Missing authenticated member ID and role for this exact event and revision')
    if uid not in LIMITS:
        holds.append(row['required'])
    return dict(row,event=uid,actor_receipt='introduction only' if actor else 'withheld',
                blocked_by=holds,member_headline=actor and not holds)


class Boundary(unittest.TestCase):
    def test_no_borrowing(self):
        for owner in (pair.health.F,pair.health.M):
            for uid,stage in [(b.AUTH,'final_passage'),(b.CONDITION,'amendment')]:
                record=audit(uid,'Health',stage,owner)
                self.assertEqual(record['actor_receipt'],'withheld')
                self.assertFalse(record['member_headline'])
                self.assertEqual(len(record['source_actions']),2)
            intro=audit(INTRO,'Health','IH',owner)
            self.assertEqual(intro['actor_receipt']=='introduction only',owner==pair.health.F)
            self.assertFalse(intro['member_headline'])

    def test_scope(self):
        for uid,issue,stage in [(b.AUTH,'Health','enacted'),(b.CONDITION,'Justice','amendment'),
                                (view.OTHER,'Health','amendment'),(DOCKET,'Immigration','passage')]:
            with self.assertRaises(ValueError):
                audit(uid,issue,stage,pair.health.F)
        with patch.object(view.gate,'verify_sources',side_effect=ValueError):
            with self.assertRaises(ValueError):
                inspect(b.AUTH)

    def test_voice(self):
        for owner in (pair.health.F,pair.health.M):
            d=audit(DOCKET,'Immigration','Judiciary 115787 ANS #6',owner)
            self.assertEqual(d['actor_receipt'],'withheld')
            self.assertFalse(d['member_headline'])
        with patch.object(pair,'inspect_case',return_value={'identity':pair.Identity.VERIFIED}):
            with self.assertRaises(ValueError):
                inspect(DOCKET)


if __name__=='__main__':
    b.need(len(sys.argv)==1,'fixed source audit only')
    for uid in (*LIMITS,DOCKET):
        source=inspect(uid)
        results=[audit(uid,source['issue'],source['stage'],o) for o in (pair.health.F,pair.health.M)]
        b.need(results[0]==results[1],'do not combine different owner dispositions')
        print(json.dumps(results[0],ensure_ascii=False))
