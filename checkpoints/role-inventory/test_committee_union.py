"""Offline only. From checkpoints/role-inventory run python -B test_committee_union.py
or append --report. House Judiciary markup April 19 2023, updated April 21.
Freeze all numbered H.R. 2640 ANS amendment bullets and the roll index, excluding
the underlying substitute, motions and reporting decisions. Bracketed PDF labels
are preserved without hyperlink markup. Added timestamps are publication metadata.
No attachment, individual ballot, amendment wording or actor ID is inferred.
"""
import base64
import io
import zipfile
import hashlib
import json
import re
import sys
import unittest
from collections import Counter
from pathlib import Path

URL = 'https://docs.house.gov/Committee/Calendar/ByEvent.aspx?EventID=115787'
MEETING = ('committee', '118', 'Judiciary', '115787', '118hr2640', 'ANS')
DOCKET = """\
* Amendment #1 to HR 2640 ANS offered by Mr. Nadler of NY - failed 12-18 [PDF] Added 04/19/2023 at 11:55 AM
* Amendment #2 to HR 2640 ANS offered by Ms. Lofgren of CA - failed 11-17 [PDF] Added 04/19/2023 at 02:31 PM
* Amendment #3 to HR 2640 ANS offered by Mr. Massie of KY - failed 18-18 [PDF] Added 04/19/2023 at 02:31 PM
* Amendment #4 to HR 2640 ANS offered by Ms. Lofgren of CA - failed 8-21 [PDF] Added 04/19/2023 at 02:31 PM
* Amendment #5 to HR 2640 ANS offered by Mr. Roy of TX - passed by voice vote [PDF] Added 04/19/2023 at 08:26 PM
* Amendment #6 to HR 2640 ANS offered by Mr. Massie of KY - passed by voice vote [PDF] Added 04/19/2023 at 08:26 PM
* Amendment #7 to HR 2640 ANS offered by Ms. Jayapal of WA - failed 12-22 [PDF] Added 04/19/2023 at 08:26 PM
* Amendment #8 to HR 2640 ANS offered by Mr. Massie - withdrawn [PDF] Added 04/19/2023 at 08:26 PM
* Amendment #9 to HR 2640 ANS offered by Mr. Correa of CA - failed 10-19 [PDF] Added 04/19/2023 at 08:26 PM
* Amendment #10 to HR 2640 ANS offered by Mr. Schiff of CA - ruled not germane [PDF] Added 04/19/2023 at 08:26 PM
* Amendment #11 to HR 2640 ANS offered by Mr. Johnson of Georgia - failed 10-20 [PDF] Added 04/19/2023 at 08:26 PM
* Amendment #12 to HR 2640 ANS offered by Ms. Jackson Lee of TX - failed 13-21 [PDF] Added 04/19/2023 at 08:26 PM
* Amendment #13 to HR 2640 ANS offered by Ms. Scanlon of PA - failed 13-23 [PDF] Added 04/19/2023 at 08:26 PM
* Amendment #14 to HR 2640 ANS offered by Ms. Scanlon of PA - failed 13-22 [PDF] Added 04/19/2023 at 09:44 PM
* Amendment #15 to HR 2640 ANS offered by Ms. Scanlon of PA - failed 12-21 [PDF] Added 04/19/2023 at 09:44 PM
* Amendment #16 to HR 2640 ANS offered by Ms. Jackson Lee of TX - failed 12-21 [PDF] Added 04/19/2023 at 09:44 PM
* Amendment #17 to HR 2640 ANS offered by Ms. Jackson Lee of TX - failed 12-22 [PDF] Added 04/19/2023 at 09:44 PM
* Amendment #18 to HR 2640 ANS offered by Mr. Schiff of CA - failed 13-22 [PDF] Added 04/19/2023 at 10:41 PM
* Amendment #19 to HR 2640 ANS offered by Mr. Ivey of MD - failed 14-22 [PDF] Added 04/19/2023 at 10:41 PM
* Amendment #20 to HR 2640 ANS offered by Mr. Cicilline of RI - failed 14-21 [PDF] Added 04/19/2023 at 10:41 PM
* Amendment #21 to HR 2640 ANS offered by Mr. Cicilline of RI - failed 14-23 [PDF] Added 04/20/2023 at 12:21 AM
* Amendment #22 to HR 2640 ANS offered by Ms. Jayapal of WA - failed 13-23 [PDF] Added 04/20/2023 at 12:21 AM
* Amendment #23 to HR 2640 ANS offered by Mr. Correa of CA - ruled not germane [PDF] Added 04/20/2023 at 12:21 AM
* Amendment #24 to HR 2640 ANS offered by Mr. Ivey of MD - failed 14-23 [PDF] Added 04/20/2023 at 12:21 AM
* RC #1 - Vote on Nadler Amendment (1) to HR 2640 ANS [PDF] Added 04/19/2023 at 11:55 AM
* RC #2 - Vote on Lofgren Amendment (2) to HR 2640 ANS [PDF] Added 04/19/2023 at 02:31 PM
* RC #3 - Vote on Massie Amendment (3) to HR 2640 ANS [PDF] Added 04/19/2023 at 02:31 PM
* RC #4 - Vote on Lofgren Amendment (4) to HR 2640 ANS [PDF] Added 04/19/2023 at 02:31 PM
* RC #5 - Vote on Jayapal Amendment (7) to HR 2640 ANS [PDF] Added 04/19/2023 at 08:26 PM
* RC #6 - Vote on Correa Amendment (9) to HR 2640 ANS [PDF] Added 04/19/2023 at 08:26 PM
* RC #7 - Vote on Motion to Table [PDF] Added 04/19/2023 at 08:26 PM
* RC #8 - Vote on Johnson (GA) Amendment (11) to HR 2640 ANS [PDF] Added 04/19/2023 at 08:26 PM
* RC #9 - Vote on Jackson Lee Amendment (12) to HR 2640 ANS [PDF] Added 04/19/2023 at 08:26 PM
* RC #10 - Vote on Scanlon Amendment (13) to HR 2640 ANS [PDF] Added 04/19/2023 at 08:26 PM
* RC #11 - Vote on Scanlon Amendment (14) to HR 2640 ANS [PDF] Added 04/19/2023 at 09:44 PM
* RC #12 - Vote on Scanlon Amendment (15) to HR 2640 ANS [PDF] Added 04/19/2023 at 09:44 PM
* RC #13 - Vote on Jackson Lee Amendment (16) to HR 2640 ANS [PDF] Added 04/19/2023 at 09:44 PM
* RC #14 - Vote on Jackson Lee Amendment (17) to HR 2640 ANS [PDF] Added 04/19/2023 at 09:44 PM
* RC #15 - Vote on Schiff Amendment (18) to HR 2640 ANS [PDF] Added 04/19/2023 at 10:41 PM
* RC #16 - Vote on Ivey Amendment (19) to HR 2640 ANS [PDF] Added 04/19/2023 at 10:41 PM
* RC #17 - Vote on Mr. Cicilline Amendment (20) to HR 2640 ANS [PDF] Added 04/19/2023 at 10:41 PM
* RC #18 - Vote on Cicilline Amendment (21) to HR 2640 ANS [PDF] Added 04/20/2023 at 12:21 AM
* RC #19 - Vote on Jayapal Amendment (22) to HR 2640 ANS [PDF] Added 04/20/2023 at 12:21 AM
* RC #20 - Vote on Ivey Amendment (24) to HR 2640 ANS [PDF] Added 04/20/2023 at 12:21 AM
* RC #21 - Vote on Final Passage of HR 2640, as amended [PDF] Added 04/20/2023 at 12:21 AM
* RC #22 - Vote on Final Passage of H.J.Res. 44 [PDF] Added 04/20/2023 at 01:10 AM
"""
PIN = 'd10e63d2c8fbc078c3fed7fc3f268e724a9d8690163b927bd507dd6b4955b86c'
OBS = 'c606ca9debbe43fecc076b8338050ba0a6e0a59ba2cf8cf2399369e2fe20e4ca'


def put(table, key, value):
    if table.setdefault(key, value) != value:
        raise ValueError('conflicting docket evidence')


def action(meeting, order, kind='offer'):
    return (*meeting, order, kind)


def decode(lines):
    offers, index = {}, {}
    for line in lines:
        stem, sep, posted = line.partition(' [PDF] Added ')
        if not sep or not posted:
            raise ValueError('missing posting metadata')
        m = re.fullmatch(r'\* Amendment #(\d+) to HR 2640 ANS offered by (.+?) - (.+)', stem)
        if m:
            n, label, status = m.groups()
            put(offers, int(n), (label, status, posted))
            continue
        m = re.fullmatch(r'\* RC #(\d+) - Vote on (.+)', stem)
        if not m:
            raise ValueError('unscoped row')
        put(index, int(m[1]), m[2])
    return offers, index


def union(offers, index):
    records, excluded = {}, {}
    for rc, title in index.items():
        m = re.fullmatch(r'(.+) Amendment \((\d+)\) to HR 2640 ANS', title)
        if not m:
            if title not in ('Motion to Table', 'Final Passage of HR 2640, as amended',
                             'Final Passage of H.J.Res. 44'):
                raise ValueError('unresolved roll title')
            excluded[rc] = title
            continue
        n = int(m[2])
        if n not in offers:
            raise ValueError('orphan committee roll')
        label = offers[n][0].split(' of ')[0].split('. ', 1)[-1]
        if label != m[1].removeprefix('Mr. ').removesuffix(' (GA)'):
            raise ValueError('offerer mismatch')
        put(records, n, rc)
    joined = {}
    for n, (label, status, posted) in offers.items():
        rc = records.get(n)
        if re.fullmatch(r'failed \d+-\d+', status):
            disposition = 'recorded defeat' if rc else 'unresolved roll'
        else:
            if rc:
                raise ValueError('contradictory disposition')
            disposition = {'passed by voice vote':'voice adoption', 'withdrawn':'withdrawn',
                           'ruled not germane':'not germane'}.get(status, 'unknown')
        joined[action(MEETING,n)] = dict(label=label, role='offered', status=status,
            disposition=disposition, committee_roll=rc, posted=posted, actor_id=None)
    return joined, excluded


def house_index():
    path=Path(__file__).resolve().parents[1]/'bootstrap/amendment-index-public.zip.base64'
    raw=base64.b64decode(path.read_bytes())
    if hashlib.sha256(raw).hexdigest()!='cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e':
        raise ValueError('House archive drift')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        routes=json.loads(z.read('official_routes.json'))
    selected={}
    for r in routes:
        if r['session']=='1' and r['measure'].startswith('118'):
            put(selected,('house','118','1',r['roll']),r)
    return selected


def report():
    if hashlib.sha256(DOCKET.encode()).hexdigest()!=PIN:
        raise ValueError('changed docket')
    rows, excluded = union(*decode(DOCKET.splitlines()))
    chamber=house_index()
    return dict(source=URL, meeting=MEETING, distinct=len(rows),
                outcomes=dict(Counter(r['disposition'] for r in rows.values())),
                excluded=excluded, no_id=sum(r['actor_id'] is None for r in rows.values()),
                # Chamber and committee action namespaces never intersect.
                house_actions=len(rows.keys() & chamber.keys()),
                indexed_house_amendments=len(chamber),
                same_parent=sum(v['measure']==MEETING[4] for v in chamber.values()),
                label_probes={str(k[-2]):v for k,v in rows.items()
                              if re.search(r'\b(Massie|Foushee)\b',v['label'])})


class Coverage(unittest.TestCase):
    def test_partition(self):
        r=report()
        self.assertEqual(r['distinct'],24)
        self.assertEqual((r['indexed_house_amendments'],r['same_parent']),(392,0))
        self.assertEqual(r['outcomes'],{'recorded defeat':19,'voice adoption':2,
                                        'withdrawn':1,'not germane':2})
        self.assertEqual(set(r['excluded']),{7,21,22})
        self.assertEqual((r['no_id'],r['house_actions']),(24,0))
        self.assertEqual(set(r['label_probes']),{'3','6','8'})
        self.assertEqual([r['label_probes'][n]['committee_roll'] for n in ('3','6','8')],[3,None,None])

    def test_join(self):
        lines=DOCKET.splitlines()
        offers,index=decode(lines)
        self.assertEqual((set(offers),set(index)),(set(range(1,25)),set(range(1,23))))
        rows,_=union(offers,index)
        self.assertEqual(rows[action(MEETING,9)]['committee_roll'],6)
        self.assertEqual(union(*decode(lines+lines[::-1])),union(offers,index))
        with self.assertRaises(ValueError):
            decode(lines+[lines[5].replace('passed by voice vote','withdrawn')])
        for title in [index[6].replace('(9)','(6)'),index[3].replace('(3)','(6)'),index[3]]:
            with self.assertRaises(ValueError):
                union(offers,{**index,23:title})
        del index[3]
        self.assertEqual(union(offers,index)[0][action(MEETING,3)]['disposition'],'unresolved roll')

    def test_namespaces(self):
        # Synthetic H.R.5089 repeated-number collision only. No event asserted.
        base=('committee','fixture','fixture','meeting','HR5089','ANS')
        repeated={action(base,n):'same printed number' for n in (1,2)}
        self.assertEqual((len(repeated),len(set(repeated.values()))),(2,1))
        self.assertEqual(len({action(base,1),action(base,2),
                              action(base,1,'second degree'),action((*base[:-1],'bill'),1)}),4)
        self.assertNotEqual(action(MEETING,3),action(('house','118','1'),3))
        self.assertNotEqual(action(MEETING,3),action((*MEETING[:3],'other',*MEETING[4:]),3))

    def test_floor_is_not_voice_final(self):
        raw=(Path(__file__).resolve().parents[1]/'role-controls/observations.json').read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),OBS)
        chamber=house_index()
        for key,num in [('2023615','59'),('2023616','60')]:
            item=chamber[('house','118','1',key)]
            self.assertEqual((item['measure'],item['printed']),('118hr4820',num))
            x=json.loads(raw)[key]
            self.assertEqual((x['voice_prevailed'],x['postponed'],x['redesignated']),('ayes',True,True))
            self.assertTrue(x['span_sha256']['question'])
            self.assertEqual(item['question'],'On Agreeing to the Amendment')


if __name__=='__main__':
    if sys.argv[1:]==['--report']:
        print(json.dumps(report(),sort_keys=True,indent=2))
    else:
        unittest.main()
