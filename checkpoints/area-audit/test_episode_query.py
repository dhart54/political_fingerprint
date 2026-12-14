"""Offline, from checkpoints/area-audit. No ballots, owner inputs or scoring.
python -B test_episode_query.py Health
python -B test_episode_query.py Justice
Append --sources for the standalone analyst exercise without comparison results.
Health groups two separate bills in a renewal family, never a single bill history.
Closed means verified for named fields and these specific documents only.
"""
import argparse
import json
import unittest
from area_audit import check
import renewal as r
import oversight as o


def health():
    p = r.packet()
    verified = r.compare(p)
    early = r.s.read('suspension.json', r.s.PACKET)
    late = r.s.health.packet()
    years = verified['fiscal_years_inclusive']
    def clause(version, text, url):
        start,end = years[version]
        check('striking ``$496,000,000 for each of fiscal years 2019 through 2023' in text,
              'different baseline')
        return dict(url=url, section=verified['locator'], excerpt=text,
                    annual_authorization_usd=verified['annual_authorization_usd'],
                    fiscal_years=[start,end])
    first = early['engrossed']['section']
    first = first[first.index('(c) Authorization of Appropriations'):]
    return [
        dict(id='house:118:1:715', parent='118hr4531', stage='House', date='2023-12-12',
             question=p['clerk']['header'][2], result='Passed', clerk=verified['clerk'],
             floor=early['print']['url'], lines='p4 lines 18-23', version='EH',
             **clause('118hr4531eh', first, p['earlier']['url'])),
        dict(id='house:119:1:151', parent='119hr2483', stage='House', date='2025-06-04',
             question=late['clerk']['header'][2], result='Passed', clerk=late['clerk']['url'],
             floor=p['print']['url'], lines='Rules Committee Print 119-4 p5 lines 1-6', version='EH',
             **clause('119hr2483eh',p['later']['authorization'],p['later']['url'])),
        dict(id='PL119-44', page='139 Stat. 671', parent='119hr2483', stage='enactment', date='2025-12-01',
             **clause('119publ44',p['law']['authorization'],p['law']['url']))]


def justice():
    p = o.packet()
    o.verify(p)
    docs = o.inspection_packet()
    proof = o.inspection(docs)
    agency = docs['agency']
    def clauses(version,stage):
        return dict(section='§2(a), 5 USC 413(e), §2(b) effective date',
                    excerpts=[p[version][k] for k in ('scope','duty','notice')] +
                    [docs[stage][k] for k in ('schedule','report','response','effective')])
    return [dict(parent='118hr3019', **row) for row in [
        dict(id=proof['action'],stage='House',date=proof['date'],question=proof['question'],
             result='Passed',clerk=p['clerk']['url'],version='EH',url=proof['source'],
             **clauses('eh','house')),
        dict(id='PL118-71',stage='enactment',date='2024-07-25',url=proof['law'],
             **clauses('law','law')),
        dict(id='26-055:visit',stage='site_visit',date='2025-06-02',through='2025-06-05',
             url=proof['report'],locator=agency['report'],excerpts=[agency['visit'],agency['basis']]),
        dict(id='26-055:release',stage='release',date='2026-05-21',url=proof['release'],
             excerpt=agency['heading'],stamp=agency['release'])]]


CASES = {'Health':health, 'Justice':justice}


def query(area, rows=None, sources=False):
    reference = {x['id']:x for x in CASES[area]()}
    present = set()
    for row in reference.values() if rows is None else rows:
        check(reference.get(row['id'])==row,'wrong stage, scope or source')
        present.add(row['id'])
    events = [x for k,x in reference.items() if k in present]
    out = dict(area=area,events=events,missing=sorted(reference.keys()-present))
    if sources:
        return out
    house = [x for x in events if x['stage']=='House']
    out.update(house_questions=len(house),house_measures=len({x['parent'] for x in house}),
               owner_evidence='unavailable',personal_recorded_interactions=None,formal_initiatives=None,
               verified_selected_stages=[x['id'] for x in events], partial=[])
    if area=='Health':
        out['partial']=['Appropriation, delivery and uninterrupted authority unverified.']
        if len(house)==2:
            a,b = house
            check(a['annual_authorization_usd']==b['annual_authorization_usd'],'amount')
            x,y = [set(range(i['fiscal_years'][0],i['fiscal_years'][1]+1)) for i in house]
            out.update(mechanism='One annual authorization provision across separate House proposals.',
                       earlier_only=sorted(x-y), shared=sorted(x&y), later_only=sorted(y-x))
        if {'PL119-44','house:119:1:151'}<=present:
            a,b = events[-2:]
            check(all(a[k]==b[k] for k in ('parent','section','annual_authorization_usd','fiscal_years')),
                  'law mismatch')
            out['repeated']='The later amount and period recur in the law. Count one authorization.'
    else:
        out['partial']=['Effective date depends on specific appropriations. Trigger date unverified.',
                        'Completion date, timeliness, response and systemwide compliance unverified.']
        if {'house:118:2:220','PL118-71'}<=present:
            out['repeated']='Selected duties carried into law. No whole-bill equality inferred.'
            out['distinct']=['Periodic risk-based inspections of covered BOP facilities, excluding residential re-entry centers',
                             'Report within six months of completion of an inspection or qualifying group',
                             'Written Bureau response with corrective plan within 60 days of issuance']
        if {'26-055:visit','26-055:release'}<=present:
            out['observed']='One Canaan visit and release of its report, distinct dates.'
    return out


class Query(unittest.TestCase):
    def test_units(self):
        for area,factory in CASES.items():
            rows=factory()
            all_rows=query(area)
            self.assertEqual(query(area,rows[::-1]+rows),all_rows)
            house=query(area,[x for x in rows if x['stage']=='House'])
            for field in ('house_questions','house_measures','personal_recorded_interactions','formal_initiatives'):
                self.assertEqual(house[field],all_rows[field])
            self.assertEqual(house['house_questions'],2 if area=='Health' else 1)
            self.assertIsNone(all_rows['formal_initiatives'])
            self.assertNotIn('repeated',house)
            self.assertNotIn('observed',house)
            self.assertNotIn('repeated',query(area,sources=True))

    def test_scope(self):
        q=query('Health')
        self.assertEqual((q['earlier_only'],q['shared'],q['later_only']),
                         ([2024,2025],[2026,2027,2028],[2029,2030]))
        self.assertEqual(len(query('Justice')['distinct']),3)
        self.assertNotIn('observed',query('Justice',justice()[:-1]))
        self.assertNotIn('repeated',query('Health',health()[::2]))
        self.assertEqual(query('Justice',justice()[2:])['house_questions'],0)

    def test_falsifiers(self):
        for area,row in [('Health',dict(health()[2],fiscal_years=[2024,2028])),
                         ('Justice',dict(justice()[2],stage='completion')),
                         ('Justice',dict(justice()[3],stage='House')),
                         ('Health',dict(health()[0],url=health()[2]['url'])),
                         ('Health',dict(health()[1],role='sponsor')),
                         ('Justice',health()[0])]:
            with self.assertRaises(ValueError):
                query(area,[row])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('area',choices=CASES)
    parser.add_argument('--sources',action='store_true')
    args=parser.parse_args()
    print(json.dumps(query(args.area,sources=args.sources),indent=2,ensure_ascii=False))
