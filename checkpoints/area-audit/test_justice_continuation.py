"""Neutral continuation. Run from area-audit with Python 3.11+.
python -B test_justice_continuation.py [neutral-census.json justice-ids.json]
Default uses the custodian-certified draw. Each row screens a specified
clause, not every provision or a finding. EH and EAH are resulting prints.
Core directly changes justice administration, assistance, courts or offenses.
Cross has a qualified nexus through another program or regulation.
Administrative includes other program rules with no direct Justice mechanism
in the reviewed provision. Unknown wording stays open. No personal evidence.
"""
from collections import Counter
from hashlib import sha256
import json
import sys
import unittest
import test_justice_draw as prior
from test_reader_dependencies import require

SELECTION='a088c6028018b8b6cf9f3524cb550c1d2fc1044ec15fdd1e4bf0dff5c12a054f'
P,S,A='On Passage',prior.SUSPEND,prior.SUSPEND+', as Amended'
# Session order and draw order fixed before clause review.
DRAW=[
 (222,'2023-05-17','118hr3091',P,'eh'),
 (643,'2023-11-13','118hr1105',A,'eh'),
 (718,'2023-12-13','118hr1147',P,'eh'),
 (183,'2023-04-17','118hr1151',A,'eh'),
 (454,'2024-09-25','118hr8205',P,'eh'),
 (25,'2024-01-30','118hr5585',P,'eh'),
 (106,'2024-04-09','118s2051',A,'eah'),
 (362,'2024-07-23','118s227',S,'es'),
 (201,'2025-07-17','119hr1919',P,'eh'),
 (162,'2025-06-10','119hr2096',P,'eh'),
 (299,'2025-11-19','119hr5107',P,'eh'),
 (270,'2025-09-16','119hr4922',P,'eh'),
 (70,'2026-02-12','119hr2189',P,'eh'),
 (227,'2026-06-25','119hr2478',A,'eh'),
 (218,'2026-06-10','119hr8312',P,'eh'),
 (301,'2026-09-15','119hr2978',A,'eh')]
XML={
 '119hr5107':'43aa8571cfd08ebf7e533fbf03eb06d0c012b6d31c4d1402cbc23820022d5741',
 '119hr2478':'78a9f2885e7d9a3ce275ab6c0ccf70f439943155b336c1ea7f6f60f83c1429af',
 '119hr2096':'d4f629164bba3497b94b09afd1cc4da858e0a14a277d20d40cfaf99bc823b6f3',
 '119hr4922':'f2b005d2a40d5e8f1fa2b637c2bbeb0ecf063d59040a96841f5f117357adbe14'}
# Type, operative locator, mechanism family, reviewed fact, inference withheld.
CLAUSES={
 '118hr3091':('cross','§2(a)–(b)','agency-property','GSA program for retired equipment previously issued to federal law enforcement officers.','Conditional property policy, no general policing authority.'),
 '118hr1105':('core','§2, 34 USC 40701(j)','backlog-authorization','Replaces FY2019–24 with FY2024–29 for the forensic backlog program.','FY2024 overlaps. No appropriation or backlog reduction proved.'),
 '118hr1147':('administrative','§2(1), (A)(ii)–(iii)','school-meals','School lunch milk options and dietary substitution rule.','Neither a general whole-milk mandate nor a Justice mechanism.'),
 '118hr1151':('administrative','§4(a)–(b)','diplomacy','State diplomatic strategy and congressional report on foreign surveillance.','No domestic police mandate from this section. Other sanctions outside review.'),
 '118hr8205':('core','§2, 18 USC 1033(f)(1)(A)','bail-definition','Adds posting monetary bail, criminal bail bonds and federal immigration bail bonds to the statutory definition.','Does not independently criminalize posting bail.'),
 '118hr5585':('core','§2(a), proposed offense (a)(1)–(2)','border-flight','Intentional vehicle flight within 100 miles of the border from specified pursuing officers.','Border Patrol authority or specified assistance nexus required. Not all vehicle flight.'),
 '118s2051':('core','House substitute §2(b)(2)(A)(i)','missing-child-assistance','Call center reporting and requests for child reunification procedure information.','Replacement after enacting clause. Senate wording alone cannot establish this House decision.'),
 '118s227':('core','§2(a)–(b)','court-venues','Adds Alpine and Mount Vernon as places to hold federal court.','No proof of new judges, construction or sittings.'),
 '119hr1919':('administrative','§2, proposed (18)(A)','reserve-banking','Restricts direct individual services, accounts and digital currency issuance by Federal Reserve banks.','No general private-bank prohibition or criminal offense established here.'),
 '119hr2096':('core','§2(a)–(b)','dc-policing','Removes a discipline bargaining restriction and repeals title I subtitle M of D.C. Law 24–345.','Subtitle M overlaps the broader repeal. Does not repeal the entire law.'),
 '119hr5107':('core','§2(a)–(b)','dc-policing','Repeals D.C. Law 24–345 with restoration of prior provisions except title I subtitles S and A.','Includes subtitle M. Broader scope, not a second independent change to that same subtitle.'),
 '119hr4922':('core','§2(a)(1)','dc-youth','Replaces age 24 or younger with under 18 in the D.C. Youth Rehabilitation Act definition.','Not a universal age rule for juvenile jurisdiction.'),
 '119hr2189':('cross','§102(1), 18 USC 921(a)(3)','statutory-exemption','A limited exemption changes a federal statutory definition.','No general exemption, operational effect or inference about other titles.'),
 '119hr2478':('cross','§2(a), proposed (h)(1)–(2)','investment-protection','Electing funds and agents must request trusted contact details for covered direct accounts.','Election and account type matter. No universal freeze or prosecution.'),
 '119hr8312':('cross','§2(a), proposed 306(c), and §3, clause (v) on Attorney General reports','fraud-referral','Fiscal Service functions exclude law enforcement. Separate Inspector General report duty on reasonable grounds of a federal criminal violation.','No Treasury police power or proof that a referral occurred.'),
 '119hr2978':('core','§3(a)(1)–(2)','fraud-investigations','Permits eligible grant funds for specified fraud investigations including personnel and training.','Existing eligible funds only in this provision. No award or recovery proved.')}


def inventory(draw=DRAW,clauses=CLAUSES):
    rows={}
    for n,date,m,q,v in draw:
        year=int(date[:4])
        k=f'house:{118+(year-2023)//2}:{1+(year-2023)%2}:{n}'
        require((n,date,m,q,v) in DRAW and k not in rows and k not in prior.KEYS,'duplicate or wrong stage')
        require(v==('eh' if 'hr' in m else 'eah' if q==A else 'es'),'wrong print')
        package='BILLS-'+m+v
        fmt='xml' if m in XML else 'html'
        ext='xml' if fmt=='xml' else 'htm'
        c=clauses.get(m)
        require(c is None or c==CLAUSES[m],'wrong scope')
        kind,loc,group,fact,limit=c or ('no source',None,None,None,'Need exact '+package+' operative clause.')
        rows[k]=dict(date=date,measure=m,question=q,outcome='Passed',version=v,
          clerk=f'https://clerk.house.gov/Votes/{year}{n}',scope=kind,locator=loc,group=group,
          fact=fact,limit=limit,xml_sha256=XML.get(m),
          print_url=f'https://www.govinfo.gov/content/pkg/{package}/{fmt}/{package}.{ext}')
    require(len(rows)==len({r['measure'] for r in rows.values()})==16,'batch denominator')
    return rows


def verify(paths,rows):
    prior.verify(*paths)
    ids=prior.earlier.load((paths[1],prior.IDS))
    ref={r['id']:r for r in prior.earlier.load((paths[0],prior.CENSUS))}
    expected=[]
    for prefix in ('118:1','118:2','119:1','119:2'):
        pool=[k for k in ids if k not in prior.KEYS and k.startswith('house:'+prefix+':')]
        expected.extend(sorted(pool,key=lambda k:sha256(('justice-continuation-v1|'+k).encode()).digest())[:4])
    require(list(rows)==expected,'draw mismatch')
    for k,r in rows.items():
        require(all(ref[k][f]==r[f] for f in ('date','measure','question','outcome')),'census mismatch')


def report(*paths):
    rows=inventory()
    require(len(paths) in (0,2),'paired inputs')
    if paths:verify(paths,rows)
    groups={}
    for k,r in rows.items():
        if r['group']:groups.setdefault(r['group'],[]).append(k)
    counts=Counter(r['scope'] for r in rows.values())
    return dict(verification='replayed' if paths else 'custodian draw only',selection=SELECTION,
        census=1949,screen=76,earlier=4,undrawn=56,open=56+counts['no source'],
        counts=counts,groups=groups,rows=rows)


# Clerk XML hashes at archive e94f56901c9e38a57d37303dfc8d9945ebd8eb2b.
# Only supply independently verified, direction-free categories offline.
PINS={
 'house:119:1:162':'578ffaef672d30526197a901c36b6fdda495e465fbb7e7186ea4d95cbb566aea',
 'house:119:1:299':'cd1a3f5cb92b4c4dfd10b9e12502088bbea5d1d495e79da3ea8445dff800a83a',
 'house:119:1:270':'66534bd5c2ce9e332babba2a593677bfe50473c4b34f8e5535fde16b5d0d81a4'}


def review(owner,attestations):
    require(owner in (prior.earlier.F,prior.earlier.M),'owner')
    rows=inventory()
    states={}
    for a in attestations:
        k=a['id']
        require(k in PINS and rows[k]['scope']=='core' and
                a['state'] in prior.earlier.review.health.STATES and
                a==dict(owner=owner,id=k,raw=PINS[k],state=a['state']),'unbound')
        states[k]=a['state'] if k not in states else 'ambiguous'
    groups={}
    for k,r in rows.items():
        if r['scope']!='core':continue
        if states.setdefault(k,'unknown')=='substantive':
            groups.setdefault(r['group'],[]).append(k)
    return dict(states=states,question_groups=groups,position=None,rank=None)


class Test(unittest.TestCase):
    def test_isolated(self):
        f,m=prior.earlier.F,prior.earlier.M
        rows=[dict(owner=f,id=k,raw=v,state='substantive') for k,v in PINS.items()]
        self.assertEqual(len(review(f,rows)['question_groups']),2)
        self.assertEqual(len(review(m,[])['states']),9)
        self.assertFalse(review(m,[])['question_groups'])
        self.assertFalse(review(f,[rows[0]]*2)['question_groups'])
        with self.assertRaises(ValueError):review(m,rows)
        with self.assertRaises(ValueError):review(f,[dict(rows[0],raw=rows[1]['raw'])])

    def test_plan(self):
        r=report()
        self.assertEqual(r['counts'],dict(core=9,cross=4,administrative=3))
        self.assertEqual(len(r['groups']),15)
        self.assertEqual(len(r['groups']['dc-policing']),2)
        self.assertEqual(r['rows']['house:118:2:106']['version'],'eah')
        self.assertEqual(r['rows']['house:118:2:362']['version'],'es')
        self.assertEqual(r['open'],56)

    def test_refusals(self):
        for x in (DRAW+[DRAW[0]],DRAW[:6]+[(*DRAW[6][:-1],'es')]+DRAW[7:],DRAW[1:]):
            with self.assertRaises(ValueError):inventory(x)
        with self.assertRaises(ValueError):inventory(clauses=dict(CLAUSES,**{'119hr5107':CLAUSES['119hr2096']}))
        few=inventory(clauses={})
        self.assertTrue(all(r['scope']=='no source' and not r['fact'] for r in few.values()))


if __name__=='__main__':
    print(json.dumps(report(*sys.argv[1:]),indent=2))
