"""Bounded Justice screen. From area-audit, Python 3.11+:
python -B test_justice_screen.py [census.json ids.json]
Optional files use test_justice_draw's two independent pins. Without them,
use the custodian's neutral metadata, never claim a full local ledger replay.
Clause review is at the cited provision only. No inference about the entire
package, operative floor equivalence, enactment, implementation or a person.
"""
from collections import Counter,defaultdict
from hashlib import sha256
import json
import re
import sys
import unittest
import test_justice_continuation as batch
from test_reader_dependencies import require

prior=batch.prior
# One question per line, with print and operative locator locked before
# consulting participation. F = failed motion to suspend and pass.
LOCK='154613bb8562d6777359869c77a97c5debf938aeff593b6474795a31dd314002'
DATA="""202329 2023-01-11 118hr26eh P|C|born-alive|§3(a), proposed §1532(a)–(c)|Care and reporting duties with criminal penalties. Mother protected from specified prosecution.
2023225 2023-05-17 118hr2494eh P|X|officer-assault|§2, proposed (G)(i)–(ii)|Deportability for specified assault offenses via conviction or admission. No actual removal shown.
202394 2023-01-30 118hr500eh S|X|investment-protection|§2(a), proposed (h)(1)|Investment company and agent may elect safeguards. No automatic account freeze.
2023188 2023-04-19 118hjres42eh P|C|dc-policing|resolving clause|Disapproval of D.C. Act 24-781. Different stage from later repeal proposals.
2023383 2023-09-12 118hr3152eh A|A|foreign-report|§4(a)(1)|State diplomatic strategy report on international restrictions. No domestic prosecution duty.
2023211 2023-05-11 118hr1163eh P|A|unemployment|§2(a), retention (C)|Permits state retention of 25% of specified fraud recoveries for enumerated uses. No recovered total.
2023119 2023-02-09 118hjres26eh P|C|dc-criminal-code|resolving clause|Disapproval of D.C. Act 24-789. Separate from policing reform.
202441 2024-02-13 118hr5856eh A|X|trafficking-education|§101(a)(2)(B)|Adds accessibility and cultural responsiveness to prevention education grants. No awards implied.
2024230 2024-05-23 118hr5403eh P|A|reserve-banking|§2, proposed (18)|Restricts direct Federal Reserve digital currency issuance to individuals. No general private bank ban.
2024242 2024-06-04 118hr8282eh P|X|icc-sanctions|§3(a)(1)|Sanctions tied to ICC action against protected persons and presidential determinations. No implementation proved.
202414 2024-01-18 118s3250es S|C|remote-access|§1(b)(1)|Court must order reasonable efforts for remote access for defined victims in specified Pan Am proceedings. No general right inferred.
2024215 2024-05-16 118hr8146eh P|C|officer-report|§3|Attorney General report to Congress within 180 days of enactment on border impacts on officers. No report or impact established.
2024485 2024-12-05 118hr9598eh A|X|drug-policy|§2(a)(1)(C)|Rewrites emerging drug threat definition for national policy. No new offense established by definition.
2024160 2024-04-30 118hr4016eh S|X|fiduciary-reissue|§2, proposed 6107(a)(1)|Reissue misused benefits to beneficiary or successor fiduciary. No prosecution or payment demonstrated.
2024413 2024-09-11 118hr1398eh P|C|doj-initiative|§2(a)|Establishes DOJ national security initiative against state threats. No particular case established.
2024201 2024-05-15 118hr7530eh P|C|dc-youth|§2(a)|Changes D.C. youth rehabilitation limit from 24 or younger to 18 or younger. Includes age 18.
2024196 2024-05-14 118s546es S|C|police-hiring|§2(a)(2)|Expands eligible hiring grant uses for agencies with declining applications. No hires verified.
2024213 2024-05-16 118hr354eh P|X|officer-exception|§2(3)|Adds a limited statutory exception for specified officer categories. No general exemption.
202427 2024-01-31 118hr6678eh P|X|identity-fraud|§2(a), proposed (J)|Specified fraud convictions or admissions affect admissibility. Not proof of a new criminal conviction.
202433 2024-02-05 118hr443eh A|X|trafficking-training|§3(a)|Labor training within 180 days of enactment for personnel selected by duties. No training completion established.
20257 2025-01-09 119hr23eh P|X|icc-sanctions|§3(a)(1)|Related ICC sanctions trigger. Later reporting language differs from the earlier bill.
2025220 2025-09-02 119hr747eh A|X|sanctions-definition|§3(a)(3)|Expands sanctions definition subject to presidential determinations. No designation shown.
202543 2025-02-24 119hr825eh S|X|sba-assistance|§2(a), proposed (h)(1)–(2)|Covered final convictions affect associates and firms, preserving section 7(b) assistance.
2025271 2025-09-16 119hr5140eh P|C|dc-transfer|§1(a)(1)–(2)|Lowers age threshold from 16 to 14 for specified Family Court exclusions. Distinct from youth rehabilitation.
202542 2025-02-13 119hr35eh P|C|border-flight|§2(a), proposed 40B(a)|Intentional vehicle flight within 100 miles of border and specified pursuit nexus. Same proposal family as H.R.5585.
2025130 2025-05-15 119hr2255eh P|X|agency-property|§2(a)–(b)|Limited GSA property program. No general policing authority.
2025275 2025-09-17 119hr5143eh P|C|dc-pursuit|§2(a)(1)|Changes D.C. pursuit provisions in subtitle S, expressly excepted from H.R.5107 repeal.
2025340 2025-12-16 119hr4371eh P|X|child-placement|§3(1), proposed (2)(A)(i)|HHS placement requires consultations for covered children. No specific placement proved.
2025289 2025-11-18 119hr4405eh S|C|doj-disclosure|§2(a),(c)(1)|DOJ searchable disclosure within 30 days of enactment, with specified redactions including victim privacy. No full release inferred.
2025128 2025-05-14 119hr2243eh P|X|officer-exception|§2(3)|Limited statutory officer exception. Same mechanism as H.R.354.
2025298 2025-11-19 119hr5214eh P|C|dc-detention|§2(a)(2), proposed (j)|Mandatory pretrial detention for specified D.C. charges. Not every charged person.
2025351 2025-12-17 119hr3492eh P|C|minor-offense|§2(a), proposed 116(a)|Criminal provision includes attempts and knowledge, subject to subsection (d) circumstances and (g) exceptions.
2025313 2025-12-04 119hr1069eh P|A|school-funds|§2(a)(1)|Restricts school program funds for specified foreign-linked partnerships. No criminal penalty established here.
202527 2025-01-23 119hr21eh P|C|born-alive|§3(a), proposed §1532(a)–(c)|Care and reporting duties with penalties and prosecution limits. Same proposal family as H.R.26.
2026157 2026-05-12 119hr2853eh A|C|forfeiture|§3(1)(B)|Adds section 659 to criminal forfeiture provision. No forfeiture event established.
2026169 2026-05-14 119hr6260eh P|C|bail-definition|§2, 18 USC 1033(f)(1)(A)|Includes bail posting in statutory definition. No blanket prohibition.
2026221 2026-06-11 119hr9238cdh F|X|fisa-window|§1(a)(1)–(2)|CDH proposes June 12 to July 2 extension. Chair wording conflict unresolved. Do not treat these dates as voted or effective.
2026329 2026-11-30 119hr3100eh A|C|child-protection|§2(1),(3)|Broadens covered relationship to include contractors and specified personnel. No completed check shown.
2026171 2026-05-14 119hr5625eh P|C|bail-report|§2(a)–(b)|Attorney General annual list of jurisdictions permitting specified pretrial release. No mandate to change bail.
2026220 2026-06-10 119hr8464eh P|H|-|-|Exact BILLS-119hr8464eh HTML, PDF and XML unavailable. No inference from adjacent recommittal.
202694 2026-03-18 119hr1958eh P|X|benefit-fraud|§2(a), proposed (J)|Specified fraud or benefit offenses trigger inadmissibility through conviction or admissions. No individual determination.
2026285 2026-08-31 119s32es S|C|court-venues|§2, 28 USC 124(b)(2)|Adds College Station as court location. Different venue from S.227. No construction implied.
2026228 2026-06-29 119hr7757eh A|X|platform-verification|§103(a)(1)|Covered platforms must use technology to identify minors one year after enactment. No implementation inferred.
2026345 2026-12-09 119hr11236ih F|A|investment-ethics|§2(b), proposed 13152(a)|IH would restrict covered investment trades with exceptions. No independent floor wording or Digest binding.
2026155 2026-04-30 119s4465es S|X|fisa-window|§1(a)(1)–(2)|Senate text changes April 30 to June 12. Distinct from failed later extension. No continuity inference.
2026328 2026-11-30 119s4394es S|C|police-curriculum|§2(b), proposed (q)(1)(A)|Attorney General develops or identifies command training curricula within 180 days of enactment. No training delivered inferred.
2026190 2026-05-21 119hr1041eh P|X|va-data|§2(a), proposed 5501B|Limits VA information transfer based solely on fiduciary status absent specified judicial finding. Not a universal data ban.
2026309 2026-09-16 119hr9576eh P|C|doj-fraud|§2(a), proposed 509C(a)–(b)|Establishes DOJ fraud enforcement division with designated leadership. No prosecutions verified.
2026340 2026-12-08 119s3897es S|X|officer-benefits|§2(a)(2), proposed (f)(1)|Missing information notice within 90 calendar days after claim receipt. No benefit award implied.
2026305 2026-09-15 119hr9500eh A|X|theft-tax|§2(b)(1)|Allows tax-year election for certain theft losses. Not a restitution order.
2026225 2026-06-24 119hr7401eh S|A|sba-conflict|§2(a)|Written conflict certification for covered SBA loan work beginning 270 days after enactment. No enforcement result.
2026310 2026-09-16 119hr10326eh P|C|program-fraud|§2(a)–(b)|State information provision on written Attorney General request for covered fraud investigations or prosecutions. No specific disclosure shown.
2026293 2026-09-02 119hjres1rh F|C|court-composition|proposed article|RH proposes nine Supreme Court justices. Digest has inconsistent lead wording. No ratification or floor-text equivalence inferred.
202672 2026-02-24 119s2503es F|A|aviation|§3(a)(1)(A)|ES narrows an aviation exception. Exact floor wording not independently verified.
202696 2026-03-19 119hr4638eh P|X|animal-offense|§2(a), proposed (J)|Admissibility consequences for specified section 1368 convictions or admissions. No removal demonstrated.
2026184 2026-05-20 119hr2616eh P|A|school-consent|§2(a)–(b)|Conditions covered school funding on parental consent for listed changes affecting minors. No general offense.
"""
KINDS=dict(C='core',X='cross',A='administrative',H='held')
# Additional independent Daily Digest decision checks. No assertion that
# the Chair's wording is identical to this version of the print.
DIGEST={
 '119hr9238':(2,'H4098–99. Digest confirms failed Roll 221. CDH vs Chair wording unresolved.'),
 '119hjres1':(1,'H5443–51 and H5459–60. Inconsistent Digest lead, two-thirds not reached.'),
 '119s2503':(2,'PDF pp. 2–3, H2277. Failed resumed motion, Roll 72.')}
# Canonical hashes from the rendered GovInfo preformatted text, inclusive
# of punctuation, collapsed whitespace only. Stop before House attestation.
# Scope is the entire body from section 1, or a suffix as indicated.
PAIRS=[
 ('118hr26','119hr21',1,'0ab8cf5bf1f0bececad83869107eed24102ebf8fc2b4f4e3f03b84390a89e76a'),
 ('118hr5585','119hr35',1,'64e6cca1c38cda72f0f4633e38a9a7819d33d787fafb7c68d791ff080f6b042c'),
 ('118hr3091','119hr2255',2,'9ac69151daf3f4036d1c31749b51768b01069bef90c4fa95e15b7405dc499cc8'),
 ('118hr354','119hr2243',2,'d7a4d763116d5453d8f457d49c7c1b173f46b5a741529003056496b839a51a92'),
 ('118hr8205','119hr6260',2,'a821f76a8f8a88172a405919600c37acbef2e225eab8a8ab666c9f2f65c0f698')]
# Only public Clerk file fingerprints. No owner status stored.
PINS={
  "house:119:1:271": "ea078629f8c5917060805a0199e5c139ca02037b397c1f024606781e457a165e",
  "house:119:1:42": "fa2dcce87111a7f8237f397ecb91b030e6a0e51fde9deceb9d36de9d80af02f0",
  "house:119:1:275": "0a94030431b84103984c55af4ea9c6229e75a288020e3169e8fa91b82949171f",
  "house:119:1:289": "c053d5280ea8d5ad67cb6d13c0b6d5b0951c41c2a2e1afd0b82a61e9c6126ee2",
  "house:119:1:298": "a9ae200372594e6f9c228a951f34fe662ba9a25cb321a27b56e8b584ef9cd7e9",
  "house:119:1:351": "1eb17ba0064304be6972f7d1672596e3df8d42a1489a1d75ac05de9cbdd0a17a",
  "house:119:1:27": "dc5ad14ef8d34f4c14a55498bf7aaff96c4d8c1aedc23a9ca350a9068e8407ee",
  "house:119:2:157": "fa0a091516aac88bb2c57cb56d858870212609fff2de5a3635db130c72b1ac3a",
  "house:119:2:169": "13b543082316c4c0162f19126773ae967fa8c515f028b5acdf6df0fd599d3f4c",
  "house:119:2:171": "66bfbeae84fe3156fa76eb785c79c718b743f4191f027469fdc1685717376fc3"
}


def compare(left,right,pair):
    require(pair in PAIRS,'unreviewed comparison')
    def body(text,key):
        text=' '.join(text.split())
        require(f'[{key[:3]}th Congress]' in text or
                f'[Congressional Bills {key[:3]}th Congress]' in text,'Congress')
        require(f'[H.R. {key[5:]} Engrossed in House (EH)]' in text,'print')
        start='SECTION 1.' if pair[2]==1 else 'SEC. 2.'
        end='Passed the House of Representatives'
        require(text.count(end)==1 and start in text,'body anchors')
        piece=text[text.index(start):text.index(end)].strip()
        require(sha256(piece.encode()).hexdigest()==pair[3],'comparison drift')
        return piece
    return body(left,pair[0])==body(right,pair[1])


def parse(raw=DATA):
    require(sha256(raw.encode()).hexdigest()==LOCK,'wrong edition')
    rows={}
    for line in raw.splitlines():
        header,t,family,loc,fact=line.split('|')
        digit,day,pkg,q=header.split()
        year=int(day[:4])
        k=f'house:{118+(year-2023)//2}:{1+(year-2023)%2}:'+digit[4:]
        m,v=re.fullmatch(r'(\d+(?:hr|hjres|s)\d+)(eh|es|rh|ih|cdh)',pkg).groups()
        require(k not in rows and digit[:4]==day[:4] and m[:3]==k[6:9],'identity')
        printed=t!='H'
        failed=q=='F'
        pkg='BILLS-'+pkg
        rows[k]=r=dict(measure=m,date=day,question=dict(P=batch.P,A=batch.A,S=batch.S,F=batch.S)[q],
            outcome='Failed' if failed else 'Passed',version=v,
            clerk='https://clerk.house.gov/Votes/'+digit,
            locator=loc if printed else None,scope=KINDS[t],family=family if printed else None,
            print_url=f'https://www.govinfo.gov/content/pkg/{pkg}/html/{pkg}.htm',
            review=fact,state='text unavailable' if not printed else
               'failed, floor wording held' if failed else 'print reviewed')
        if m in DIGEST:
            page,r['decision_limit']=DIGEST[m]
            r['digest']=f'https://www.govinfo.gov/content/pkg/CREC-{day}/pdf/CREC-{day}-dailydigest.pdf#page={page}'
        elif failed:
            r['decision_limit']='Clerk identity via custodian. Independent floor and decision replay unavailable.'
    keys=list(rows)
    require(Counter(x['date'][:4] for x in rows.values())==dict(zip(('2023','2024','2025','2026'),(7,13,14,22))) and
            keys==sorted(keys,key=lambda k:(k[:11],sha256(('justice-unresolved-v1|'+k).encode()).digest())),'order')
    return rows


def screen(*paths):
    require(len(paths) in (0,2),'paired inputs')
    rows=parse()
    old=batch.inventory()
    for k,r in old.items():
        rows[k]=dict(r,family=r['group'],state='print reviewed')
    for k,r in (prior.REVIEW|prior.ADDITIONAL).items():
        v=prior.PLAN[k]
        package='BILLS-'+v[0]+v[3]
        fmt=r['format']
        ext='htm' if fmt=='html' else fmt
        digit=v[1][:4]+k.split(':')[-1]
        rows[k]=dict(measure=v[0],date=v[1],question=v[2],version=v[3],outcome='Passed',
          scope='administrative' if k==prior.LAST else 'cross' if k==prior.RES else 'core',
          print_url=f'https://www.govinfo.gov/content/pkg/{package}/{fmt}/{package}.{ext}',
          clerk='https://clerk.house.gov/Votes/'+digit,locator=v[4],review=r['fact']+' '+r['limit'],
          state='print reviewed',family=v[0],basis='custodian HTML' if k in prior.ADDITIONAL else 'direct')
    require(len(rows)==len({r['measure'] for r in rows.values()})==76,'duplicate measure or question')
    if paths:
        batch.verify(paths,old)
        ids=prior.earlier.load((paths[1],prior.IDS))
        require(set(ids)==set(rows),'coverage drift')
        for r in prior.earlier.load((paths[0],prior.CENSUS)):
            if r['id'] in rows:
                require(all(r[f]==rows[r['id']][f] for f in ('measure','date','question','outcome')),'ledger conflict')
    groups=defaultdict(list)
    for k,r in rows.items():
        if r['state']=='print reviewed':groups[r['family']].append(k)
    return dict(mode='replayed' if paths else 'custodian draw',screen=len(rows),census=1949,
        state=Counter(r['state'] for r in rows.values()),scope=Counter(r['scope'] for r in rows.values()),
        passed_scope=Counter(r['scope'] for r in rows.values() if r['state']=='print reviewed'),
        review_groups=groups,rows=rows)


def review(owner,receipts):
    require(owner in (prior.earlier.F,prior.earlier.M),'owner')
    data=screen()['rows']
    pins={**PINS,**batch.PINS,**prior.RAW}
    states={}
    for r in receipts:
        k=r['id']
        require(k in pins and r['state'] in prior.earlier.review.health.STATES and
           r==dict(id=k,raw=pins[k],owner=owner,state=r['state']),'unbound')
        states[k]=r['state'] if k not in states else 'ambiguous'
    groups=defaultdict(list)
    for k,r in data.items():
        if r['state']=='print reviewed' and r['scope']=='core':
            if states.setdefault(k,'unknown')=='substantive':
                groups[r['family']].append(k)
    return dict(coverage=Counter(states.values()),questions=groups,rank=None,stance=None)


class Test(unittest.TestCase):
    def test_account(self):
        d=screen()
        self.assertEqual(len(d['review_groups']),59)
        self.assertEqual(d['passed_scope'],dict(core=34,cross=27,administrative=10))
        self.assertEqual(d['state'],{'print reviewed':71,'text unavailable':1,'failed, floor wording held':4})
        by={r['measure']:r for r in d['rows'].values()}
        for a,b,_,_ in PAIRS:self.assertEqual(by[a]['family'],by[b]['family'])
        self.assertIn('Includes age 18',by['118hr7530']['review'])
        self.assertIn('under 18',by['119hr4922']['fact'])
        self.assertEqual(by['118s2051']['version'],'eah')
        for m,v in [('119hr9238','cdh'),('119hr11236','ih'),('119hjres1','rh'),('119s2503','es')]:
            self.assertEqual((by[m]['outcome'],by[m]['version']),('Failed',v))
        self.assertNotIn('house:119:2:221',sum(d['review_groups'].values(),[]))

    def test_roll128(self):
        r=parse()['house:119:1:128']
        self.assertEqual((r['clerk'],r['date'],r['measure'],r['version'],r['question']),
            ('https://clerk.house.gov/Votes/2025128','2025-05-14','119hr2243','eh','On Passage'))
        self.assertEqual(r['locator'],'§2(3)')
        self.assertEqual(PAIRS[3][:3],('118hr354','119hr2243',2))
        with self.assertRaises(ValueError):parse(DATA.replace('119hr2243eh P|','119hr2243eh A|'))

    def test_bad(self):
        with self.assertRaises(ValueError):parse(DATA.replace('9238cdh F','9238eh P'))
        with self.assertRaises(ValueError):compare('wrong','wrong',PAIRS[0])
        f,m=prior.earlier.F,prior.earlier.M
        k=next(iter(PINS))
        row=dict(owner=f,id=k,raw=PINS[k],state='substantive')
        with self.assertRaises(ValueError):review(m,[row])
        self.assertFalse(review(f,[row,row])['questions'])
        self.assertEqual(review(f,[row])['questions'],{'dc-transfer':[k]})


if __name__=='__main__':
    print(json.dumps(screen(*sys.argv[1:]),indent=2))
