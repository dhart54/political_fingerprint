"""Discovery only from the neutral census. Two strata fixed before extraction.
Test House recommittal readings and outcomes independently. Never promote
adjacent instructions, amendments, rules or passage into the motion.
"""
FROZEN=(('Health','2023-01-31',497,97),('Health','2024-02-07',485,39),
        ('Immigration','2023-05-11',2,208),('Immigration','2025-06-12',2056,170))

from hashlib import sha256
import json
from pathlib import Path
import unittest

DESIGN='789d983dc78da2e0659d23361236f6895af77dda55007a637333252b40f425db'
BASE='https://www.govinfo.gov/content/pkg/CREC-'
# SHA256 of normalized, indexed Record fragments, NOT full document hashes.
# UTF-8, remove U+0002 and collapse whitespace. Columns: sentence after
# Clerk reading cue, separate instruction from mover through END inclusive,
# Digest rejection sentence through roll period (97: question through roll
# bracket instead). Preserve extraction spelling. No vote tables.
PINS=(
    ('f5313e20cecced0fc8472b6bafb00a120b9f5435cf0a76b77499f2a858824b52', '43edd9ecf83d762282ab33923329cc6f3e530c3d100d15774c80eef465b1bae2', '4be7fef7acf9f179c2d9d7e4356a8c80126d80bd9916b13d348306614f0dcc24'),
    ('59bc57204e9133273bcbf889aa063e4b5b867cc088de940ac8cb2d49b6de329c', '7502653b0a92818f310971b862f268d09db3abef380d2cf1607da0b874faa923', '1551e0360dd8034d8bd9d6777d39048b596f2b4c806f0b56e1fbf997abeb1a34'),
    ('1080740143b7506f7ecf85bb483ecb72fbedc562470d49af2c7446d3cc7ad37a', '1a845bf50f2addbc5b763e329623a7eff0615a224c6e91e2b4cc6ffbcaedb4d9', '4f9d0c693a8f9e833e1478cba69105acc4e2f418f7bb1867600727abb9bc7672'),
    ('279cc30a19138e9ef4105a58f5c8e883686ba8ebe82495a8b1b098d134c355b9', '091601b39accde7c0b5c7bb18e07d2111412d6b91a396e2d8ce2f853ff361f2b', 'e1c53a12c7812d7a7a48786a96d9980a2f49b5fa3b86cdf4509447ccdca90727'),
)
END=('Protection Act of 2023','patient costs in the United States.',
     'American Dream and Promise Act of 2021','District of Columbia Local Funds Act, 2025')
MOTIONS=(
    'Ms. Jacobs moves to recommit the bill H.R. 497 to the Committee on Energy and Commerce.',
    'Mrs. Fletcher moves to recommit the bill H.R. 485 to the Committee on Energy and Commerce.',
    'Ms. Garcia of Texas moves to recommit the bill H.R. 2 to the Committee on the Judiciary.',
    'Mr. Lynch of Massachusetts moves to recommit the bill H.R. 2056 to the Committee on Oversight and Government Reform.',
)
OUTSIDE=(
    'Separate replacement identified as the Women’s Health Protection Act of 2023.',
    'Separate proposed section 3 conditioned effectiveness on a certification about drug prices and patient costs.',
    'Separate replacement identified as the American Dream and Promise Act of 2021.',
    'Separate replacement concerned District of Columbia local funds for fiscal 2025.')
# Granule or volume link, printed locator, aggregate result evidence, passage
# only where explicitly cross-referenced by the Digest. Never derive by +1.
INDEX=(
    ('2023-01-31',None,'H548',210,219,None,None),
    ('2024-02-07','H509','H518',207,210,40,'H518'),
    ('2023-05-11','H2258','H2281',211,221,209,'H2293–94'),
    ('2025-06-11','H2634','H2634–39',205,215,171,'H2808–09'))
JAN='https://www.govinfo.gov/link/crec/169/h/545'


def granule(day,page):
    return f'{BASE}{day}/html/CREC-{day}-pt1-Pg{page}.htm'


def fragment(text):
    return sha256(' '.join(text.replace(chr(2),'').split()).encode()).hexdigest()


def row(n):
    area,day,bill,roll=FROZEN[n]
    offered,page,where,yes,no,passage,result_page=INDEX[n]
    source=granule(offered,page) if page else JAN
    vote=JAN if n==0 else (f'{BASE}{day}/pdf/CREC-{day}'+
                           ('-dailydigest.pdf' if n==3 else '.pdf'))
    reading,other,result=PINS[n]
    if fragment(MOTIONS[n])!=reading or f'H.R. {bill} ' not in MOTIONS[n]:
        raise ValueError('unbound motion')
    return dict(stratum=area,id=f'house:{118 if day[:4] in ("2023","2024") else 119}:'
                f'{2 if day[:4]=="2024" else 1}:{roll}',measure=f'H.R. {bill}',
                day=day,question='On Motion to Recommit',
                motion_index=('https://www.govinfo.gov/content/pkg/CRI-2023/html/'
                              'CRI-2023-FREEDOM-FOR-HEALTH-CARE-WORKERS-ACT.htm' if n==0 else None),
                as_read=dict(day=offered,url=source,locator=where,text=MOTIONS[n],sha256=reading),
                outside=dict(url=source,locator='with instructions / '+END[n],
                             summary=OUTSIDE[n],sha256=other),
                decision=dict(url=vote,locator=f'Roll No. {roll}',yeas=yes,nays=no,
                              digest_reference=result_page,sha256=result,
                              explicit='rejected' if result_page else None),
                resumed=granule(day,'H2808-3') if n==3 else None,
                separate_passage=passage,owner_review=None)


def admission(record):
    matches=[n for n,(_,day,_,roll) in enumerate(FROZEN)
             if record['day']==day and record['decision']['locator']==f'Roll No. {roll}']
    if len(matches)!=1 or record!=row(matches[0]):
        raise ValueError('wrong question, source or stage')
    return 'motion and disposition' if record['decision']['explicit'] else 'motion only'


def confirm(n,reading,printed,result):
    """Optional independent verification against stripped source spans only."""
    if tuple(map(fragment,(reading,printed,result)))!=PINS[n]:
        raise ValueError('source span mismatch')
    return admission(row(n))


class Audit(unittest.TestCase):
    def test_scope(self):
        prefix=Path(__file__).read_bytes().split(b'\nfrom hashlib import',1)[0]
        self.assertEqual(sha256(prefix).hexdigest(),DESIGN)
        self.assertEqual([admission(row(n)) for n in range(4)],
                         ['motion only']+['motion and disposition']*3)
        self.assertEqual(row(3)['as_read']['day'],'2025-06-11')
        self.assertEqual(row(3)['day'],'2025-06-12')
        self.assertEqual(len({row(n)['id'] for n in range(4)}),4)
        self.assertTrue(all('with instructions' not in m for m in MOTIONS))

    def test_same_day_and_stage(self):
        bad=row(0)
        bad['as_read']['text']=MOTIONS[0].replace('Jacobs','Moskowitz').replace('497','382')
        bad['as_read']['sha256']=fragment(bad['as_read']['text'])
        with self.assertRaises(ValueError):
            admission(bad)
        for n in range(4):
            bad=row(n)
            bad['as_read']=bad['outside']
            with self.assertRaises(ValueError):
                admission(bad)
            with self.assertRaises(ValueError):
                confirm(n,MOTIONS[n],'','')
        for key,value in [('locator','Roll No. 171'),('explicit',None)]:
            bad=row(3)
            bad['decision'][key]=value
            with self.assertRaises(ValueError):
                admission(bad)
        bad=row(0)
        bad['decision']['explicit']='rejected'
        with self.assertRaises(ValueError):
            admission(bad)


if __name__=='__main__':
    print(json.dumps([dict(row(n),scope=admission(row(n))) for n in range(4)],
                     sort_keys=True,indent=2,ensure_ascii=False))
