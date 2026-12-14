"""Two bounded source-reading exercises, not an edition or a ranker.
From checkpoints/role-inventory: python -B test_blind_relevance.py A first
Use B for a separate reader. Send only stdout. Seal each first response before
revealing 'roles'. Do not relay operator notes/source IDs until both are sealed.
The same question is repeated after role evidence is revealed.
Same choice and abstention are allowed. No per-member tally, ballot or deployment.

Selection frozen at b9435e690f9d42d0599e25e64bd25a8feb75b1a8:
A: withdrawn transport offer 063 + introduced 7733. B: introduced resolutions
38 + 68, one authorization family with different targets and different roles.
Both receive the same oversight context. Source editions differ. Do not infer
a current inventory, approval, member votes, novelty or willingness to implement.
The Judiciary docket is reserved for a separate actor-binding falsifier.
"""
from pathlib import Path
import hashlib
import json
import sys
import unittest
import inventory as inv
import test_health_role_shadow as health
import test_heldout_initiative as held

FIRST = ('Which item or group, if any, would you explain first to someone trying to understand '
         'what this person did and why it matters in practice? Group overlapping mechanisms first. '
         'Cite the item numbers, give one concrete consequence and one important limit. A tie or '
         'insufficient evidence is allowed. Use only these notes. Do not search or identify anyone.')
ROLES = FIRST+' What, if anything, did the additional evidence change about your answer?'
LAW = 'a4211594169062091e8bccbb9f2e01fc76917956bd2850dced9e3ba300a015f7'
TRIGGER = '5554dd1311376069a44d8059fbafa1344a67db58e92db09f14f096ac27df9917'
ORDER = {'A':('oversight','materials','referral'), 'B':('first','second','oversight')}


def shared():
    root=inv.HERE.parent/'area-audit'
    law=json.loads(inv.pinned(root/'hr3019.json',LAW))['law']
    trigger=json.loads(inv.pinned(root/'inspection.json',TRIGGER))['law']['effective']
    inv.check('shall conduct periodic inspections' in law['duty'] and 'does not include' in law['scope']
              and '90 days after' in trigger and 'appropriations' in trigger,'oversight scope')
    return ('An enacted law requires periodic inspector general inspections of covered federal '
            'prisons, excluding residential re-entry centers. It takes effect 90 days after '
            'specific appropriations become available. No trigger date is supplied.',
            'The record identifies the institution that acted. No individual role is supplied.')


def a_records():
    h=held.retrieve(held.F,held.transport.archive(),[held.transport.PERSON])['fact']
    inv.check(h['disposition']=='withdrawn' and 'reimbursement for the additional cost' in h['excerpt'],
              'offer limitation')
    state,detail=health.evidence(health.F,health.INDEX)
    inv.check(state=='matched' and detail['role']=='sponsor','missing role')
    intro=health.source(health.F,detail,health.INTRO)
    inv.check(intro['access']=='Offline excerpt' and 'referred to the Committee on the Judiciary' in intro['excerpt'],
              'introduction')
    return dict(materials=(
        'A committee amendment to a substitute proposed reimbursing states for the extra cost of specified '
        'low-emissions materials on federal highway projects. The amendment was withdrawn.',
        'The dated committee docket and amendment document identify the person as the offerer.'),
        referral=('A bill was introduced and referred to the Judiciary Committee. The supplied opening '
                  'paragraph gives no operative terms or further disposition.',
                  'The introduced print and a later member index identify the person as the sponsor.'))


def b_records():
    prints=json.loads(inv.pinned(inv.HERE/'prints.json',inv.PRINTS))
    for n,day,terms in [('38','2025-06-17',('against the Islamic Republic of Iran','defending itself from imminent attack')),
                        ('68','2026-01-07',('from Venezuela','specific statutory authorization'))]:
        k='119hconres'+n
        p=prints[k]
        row=inv.introduced(k,p)
        inv.check(row['day']==day and row['stage']=='IH','edition')
        inv.check(row['sponsor']==held.M if n=='38' else held.M in (row['cosponsors'] or []),'role')
        doc=inv.ET.fromstring(inv.pinned(inv.HERE.parent.parent/p['path'],p['sha256']))
        section=doc.find('resolution-body').findall('section')[1 if n=='38' else 0]
        body=' '.join(''.join(section.itertext()).split())
        inv.check(all(t in body for t in (*terms,'section 5(c)','unless explicitly authorized',
                                            'declaration of war')), 'scope')
    return dict(first=(
        'An introduced resolution would direct an end to U.S. hostilities against Iran unless Congress '
        'expressly authorized them by a declaration of war or specific authorization. It preserves '
        'defense against imminent attack. This extract covers introduction.',
        'The introduced resolution identifies the person as sponsor.'),
        second=('Another introduced resolution would direct removal of U.S. forces from Venezuela '
                'unless Congress expressly authorized the use of force by a declaration of war '
                'or specific statute. This extract covers introduction.',
                'The introduced resolution lists the person as an original cosponsor.'))


def packet(which,phase):
    inv.check(which in ORDER and phase in ('first','roles'),'outside scope')
    records=(a_records if which=='A' else b_records)()
    records['oversight']=shared()
    slot=int(phase=='roles')
    return '\n'.join([('First reading' if not slot else 'Additional evidence'),
                      *(str(i)+'. '+records[k][slot] for i,k in enumerate(ORDER[which],1)),
                      (FIRST,ROLES)[slot]])


class Trial(unittest.TestCase):
    def test_isolation(self):
        from unittest.mock import patch
        for which,other in [('A','b_records'),('B','a_records')]:
            with patch(__name__+'.'+other,side_effect=AssertionError):
                a,b=packet(which,'first'),packet(which,'roles')
                for text in [a,b]:
                    self.assertFalse(any(s in text for s in ('Massie','Foushee',held.M,held.F,'http','winner')))
                self.assertNotIn('sponsor',a)
                self.assertIn(shared()[0],a)
                self.assertIn(shared()[1],b)

    def test_family_and_holdout(self):
        families={'oversight':'inspection duty','materials':'reimbursement','referral':None,
                  'first':'War Powers Resolution 5(c)','second':'War Powers Resolution 5(c)'}
        self.assertEqual(len({families[n] for n in ORDER['B']}),2)
        self.assertIsNone(families['referral'])
        self.assertNotEqual(b_records()['first'][1],b_records()['second'][1])
        self.assertEqual(held.contrast()['state'],'context_only')
        self.assertIsNone(held.contrast()['independent_person_id'])

    def test_content_pin(self):
        for key,expected in PINS.items():
            self.assertEqual(hashlib.sha256((packet(*key)+'\n').encode()).hexdigest(),expected)


PINS = {('A', 'first'): 'e5cbea895b17177536f8886a15d81684afe8cef144e12e1a60163369831d0714', ('A', 'roles'): '69546dfea726c61b5b4b7848e95ebe5df3636d0a9b660330c6c905b9c1e7d4c4', ('B', 'first'): '3cbed7b4fb4c677a7a614a757994cc12f5d5b55c0f0ca98bcced548e5ad01fe6', ('B', 'roles'): '395c6c30ba089df142123f080ff26729fd1bdd7ecefd05b2b247e2a96b658357'}
if __name__=='__main__':
    if len(sys.argv)!=3:
        sys.exit('A|B first|roles')
    msg=packet(*sys.argv[1:])+'\n'
    inv.check(hashlib.sha256(msg.encode()).hexdigest()==PINS[tuple(sys.argv[1:])],'changed packet')
    sys.stdout.buffer.write(msg.encode())
