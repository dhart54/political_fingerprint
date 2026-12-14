"""Offline 119th House introduction union. Run in checkpoints/area-audit:
python -B test_introduction_union.py M001184    # or F000477
Nine fixed source opportunities per owner. Separate named Record leads
are not part of this denominator. Only positive dated events are admitted.
No member-wide catalog, contemporary snapshot or active-status inference.
"""
from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
import sys
import unittest
import test_initiative_reader as reader

inv = reader.inv
check = inv.check
F,M = reader.F,reader.M
START,END = '2025-01-03','2026-12-09'
KEYS = {f'119hconres{n}' for n in (38,40,61,64,68,75,84,108)}
NOTICE = 'https://www.govinfo.gov/content/pkg/CREC-2026-01-30/html/CREC-2026-01-30-pt1-PgH1922-36.htm'
# Previously identified Rule XII clause 7 locators. No replayable dated ID.
LEADS = {F:'119hr1061',M:'119hr569'}


def identity(key):
    match=re.fullmatch(r'119(hconres|hr)([1-9][0-9]*)',key)
    check(match is not None,'House measure only')
    return (119,'House',match[1],int(match[2]))


def sources(owner):
    check(owner in (F,M),'owner')
    inv.pinned(Path(reader.__file__),'7f96eedfd1195708fe5db757422786c9796e8fcd2babc1d904c660e09cc83e3e')
    manifest=json.loads(inv.pinned(inv.HERE/'prints.json',
        '052d801259604cd593e45d160f7d07f6bf6419f60061773e648eb8af43959589'))
    check(set(manifest)==KEYS,'different denominator')
    for key,p in sorted(manifest.items()):
        r=inv.introduced(key,p)
        check(r['stage']=='IH' and r['key']==key,'wrong edition')
        # The public print independently identifies both kinds of actors.
        role=('primary' if r['sponsor']==owner else
              'original_cosponsor' if owner in (r['cosponsors'] or []) else None)
        state=role or ('no_matching_printed_ID' if r['cosponsors'] else 'cosponsor_field_unavailable')
        yield dict(key=key,day=r['day'],state=state,pin=r['sha256'],url=r['url'],
                   locator='form/action/action-desc · sponsor or cosponsor @name-id')
    # One later index observation corroborated by an opening paragraph.
    # Never use that owner's receipt as the other owner's membership test.
    if owner==F:
        reader.sponsor(owner,reader.gate.INTRO)
        r=reader.gate.view.gate.role.introduction()
        yield dict(key=r['key'],day=r['day'],state='primary',pin=r['receipt'],url=r['url'],
                   locator='Later sponsor index tuple and IH opening paragraph')
    else:
        yield dict(key=reader.gate.INTRO,day=None,state='owner_receipt_unavailable')


def union(owner,cutoff=END):
    check(START<=cutoff<=END and date.fromisoformat(cutoff).isoformat()==cutoff,'cutoff')
    groups={}
    for row in sources(owner):
        groups.setdefault(identity(row['key']),[]).append(row)
    check(set(groups)=={identity(k) for k in KEYS|{reader.gate.INTRO}},'missing measure')
    counts=Counter()
    records=[]
    for measure,items in sorted(groups.items()):
        first=items[0]
        if any(x!=first for x in items):
            state='conflicting_captures'
        elif first['day'] and first['day']>cutoff:
            state='post_cutoff'
        else:
            state=first['state']
        counts[state]+=1
        record=dict(measure=measure,classification=state)
        if state in ('primary','original_cosponsor'):
            record.update(first,stage='IH')
        records.append(record)
    return dict(owner=owner,window=[START,cutoff],scope='fixed introductions only',
                measures=len(groups),classifications=dict(counts),
                verified_measures=counts['primary']+counts['original_cosponsor'],
                repeated_captures=sum(len(v)-len({json.dumps(x,sort_keys=True) for x in v})
                                      for v in groups.values()),
                later_joins=None,withdrawals=None,active_at_cutoff=None,
                outside_lane=dict(measure=identity(LEADS[owner]),locator=NOTICE,day='2026-01-30',
                                  kind='named_later_addition',state='post_cutoff' if cutoff<'2026-01-30'
                                  else 'held_missing_dated_ID_and_local_span'),
                records=records)


class Union(unittest.TestCase):
    def test_partition(self):
        for owner,expected in ((F,dict(primary=1,no_matching_printed_ID=6,cosponsor_field_unavailable=2)),
                               (M,dict(primary=1,original_cosponsor=1,no_matching_printed_ID=4,
                                       cosponsor_field_unavailable=2,owner_receipt_unavailable=1))):
            r=union(owner)
            self.assertEqual(r['classifications'],expected)
            self.assertEqual(sum(expected.values()),r['measures'])
            self.assertEqual(r['outside_lane']['kind'],'named_later_addition')
            for k in ('later_joins','withdrawals','active_at_cutoff'):
                self.assertIsNone(r[k])

    def test_time_and_source(self):
        before=union(M,'2026-01-06')
        self.assertEqual(before['verified_measures'],1)
        self.assertEqual(before['outside_lane']['state'],'post_cutoff')
        after=union(M,'2026-01-07')
        self.assertEqual(after['verified_measures'],2)
        self.assertEqual(union(F,'2026-02-25')['verified_measures'],0)
        pair={x['key']:x for x in after['records'] if 'key' in x}
        self.assertEqual(pair[reader.RES]['pin'],reader.PIN)
        self.assertEqual(pair['119hconres68']['state'],'original_cosponsor')
        pin=pair['119hconres68']['pin']
        p=json.loads(inv.pinned(inv.HERE/'prints.json',inv.PRINTS))['119hconres68']
        xml=inv.ET.fromstring(inv.pinned(inv.HERE.parent.parent/p['path'],pin))
        self.assertEqual([e.get('name-id') for e in xml.findall('form/action/action-desc/cosponsor')],[M])
        self.assertNotEqual(xml.find('form/action/action-desc/sponsor').get('name-id'),M)

    def test_collision(self):
        from unittest.mock import patch
        rows=list(sources(M))
        item=next(r for r in rows if r['key']==reader.RES)
        with patch.object(sys.modules[__name__],'sources',return_value=rows+[item]):
            result=union(M)
            self.assertEqual((result['verified_measures'],result['repeated_captures']),(2,1))
        with patch.object(sys.modules[__name__],'sources',return_value=rows+[dict(item,state='original_cosponsor')]):
            result=union(M)
            self.assertEqual(result['verified_measures'],1)
            self.assertEqual(result['classifications']['conflicting_captures'],1)
        for k in ('119hamdt38','118hconres38','119s38','115787-ANS-6','voice'):
            self.assertRaises(ValueError,identity,k)
        self.assertNotEqual(identity('119hr38'),identity('119hconres38'))


if __name__=='__main__':
    check(len(sys.argv)==2,'choose one owner')
    print(json.dumps(union(sys.argv[1]),indent=2))
