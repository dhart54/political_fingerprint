"""Preselected discovery only. Clerk header + floor reading + exact numbered
disposition. Never promote via topic title, roll adjacency or a name alone."""
SAMPLE='622348bdf34faf85f673012ab09455f8454e071c3f0625b705799e2393b315af'
CASES={'2023410':4368,'2023421':4368,'202424':5585,'2023219':3091,'2023688':5283,'2024214':8146}

import base64
from hashlib import sha256
import io
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
AMENDMENTS = {'2023410':308,'2023421':341,'202424':842,'2023219':176,'2023688':812,'2024214':916}
QUESTION = 'On Agreeing to the Amendment'
# Report, part, printed number, Clerk order, offer date/page, recorded date.
INDEX = {
    '2023410': (216,'F',33,5,'2023-09-26','H4529','2023-09-27'),
    '2023421': (216,'F',89,38,'2023-09-27','H4560-4561','2023-09-27'),
    '202424': (362,'A',1,1,'2024-01-30','H295','2024-01-30'),
    '2023219': (59,'B',2,2,'2023-05-17','H2391','2023-05-17'),
    '2023688': (280,'A',2,2,'2023-11-29','H5968-5969','2023-11-30'),
    '2024214': (511,'B',6,4,'2024-05-16','H3305','2024-05-16'),
}
# Reviewed Record transcriptions: after 'The text of the amendment is as
# follows:' before the Chair resumes. Drop running furniture, collapse
# whitespace, preserve doubled curly quotes. 219 uses archived proof verbatim.
# These are span pins, not whole PDFs or a bundled offline text archive.
OFFERS = {
    '202424': 'e15e502017a1a6caadead6d0a26935d7af98085e12a1ffb3093673e44dbea8cf',
    '2023219': 'a87341ab2b35df914d7dcc0a6cb2a11d6e2c11c09d711d7c5a6e9bd24d264d9d',
    '2023688': 'f0fe59c95f4d17df229bed0d88b8e01c5dd020e6f115294b9badcc5653a78557',
    '2024214': '2412176e12e5efbcf9938b27663dee75ea87b1cfb489fd4ddce223941b7ef0a7',
}
# House resolution invoked, recorded question locator, aggregate ayes/noes,
# explicit recorded result, bounded proposal scope. No personal fields.
RECORD = {
    '202424': (980,'H296–98',201,224,'rejected',
               'Page 2 line 2 would remove “actively assisting, or” only.'),
    '2023219': (398,'H2402–03',248,184,'agreed to',
                'Replace fair market value with salvage value and define the latter.'),
    '2023688': (891,'H6027–28',206,223,'rejected',
                'Exception to subsection (a) on Interior certification of interstate transport, originating-state involvement and at least one specified failure or deception.'),
    '2024214': (1227,'H3309',197,213,'rejected',
                'Strike page 2 lines 17–19, redesignate and delete the specified surname throughout.'),
}
# Independently compared full print against offer. HTML comparison permits
# case, whitespace, straight vs curly quotes and double hyphen vs em dash.
PRINT_MATCH = {'202424','2023219','2023688'}
HOLDS = {
    '2023410':'Report F33 located, floor designation and recorded disposition unavailable',
    '2023421':'Index F89 only, floor offer, independent print and disposition unavailable',
    '2024214':'Floor reading verified, independent report text unavailable',
}
CONFLICT = {
    '2023688':'Digest C12 conflicts with Record A2 at offer and redesignation and report A2. Reject Digest identity.',
    '2024214':'Digest S3309 cannot locate House action. Use House Record H3309.',
}

def digest(data):
    return sha256(data).hexdigest()

def require(condition):
    if not condition:
        raise ValueError('unbound source or stage')

def sources():
    raw = base64.b64decode((ROOT/'bootstrap/amendment-index-public.zip.base64').read_bytes())
    require(digest(raw)=='cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e')
    with ZipFile(io.BytesIO(raw)) as z:
        clerk = json.loads(z.read('clerk.json'))
        routes = [r for r in json.loads(z.read('official_routes.json')) if r['roll'] in CASES]
    proof = (ROOT/'printed/proof.json').read_bytes()
    require(digest(proof)=='88cd6a5dd854c6f87dc24b78d069d440284314cbbcfc244be612e294d5c72fc0')
    prior = json.loads(proof)['2023219']
    require(prior['printed']==prior['offer'] and digest(prior['offer'].encode())==OFFERS['2023219']
            and prior['tally'].endswith('[Roll No. 219]') and prior['result']=='So the amendment was agreed to.')
    return clerk, routes

def crec(day,section='house'):
    return f'https://www.govinfo.gov/content/pkg/CREC-{day}/pdf/CREC-{day}-{section}.pdf'

def admit(clerk, routes):
    require(len(routes)==len(CASES) and {r['roll'] for r in routes}==set(CASES))
    out = {}
    for r in routes:
        key = r['roll']
        c = clerk[key]
        report,part,num,order,day,page,date = INDEX[key]
        bill = CASES[key]
        require(r['amendment']==f'118hamdt{AMENDMENTS[key]}' and
                c['official_question']==r['question']==QUESTION and
                c['official_xml_measure']==f'H R {bill}' and r['measure']==f'118hr{bill}' and
                c['page']==f'https://clerk.house.gov/Votes/{key}' and
                c['xml_sha256']==r['xml_sha'] and r['xml']==c['url'] and
                c['amendment_author'].endswith(f'Part {part} Amendment No. {num}') and
                int(c['amendment_num_raw'])==int(r['clerk_order'])==order and
                (r['offered'],r['page'],r['recorded'])==(day,page,date))
        # Only the prior independently archived crosswalk can fill this null.
        expected = (None,None,None) if key=='2023219' else (f'118-{report}',part,str(num))
        require((r.get('report'),r.get('part'),r.get('printed'))==expected)
        row = dict(clerk=c['page'], parent=r['measure'], question=QUESTION,
                   indexedAmendment=r['amendment'], order=order, designation=f'118-{report} {part}{num}',
                   date=date, offer=None, recorded=None, printMatched=key in PRINT_MATCH,
                   hold=HOLDS.get(key), citationConflict=CONFLICT.get(key),
                   personal=None, issueReview=None, passage=None, operativeBase=None)
        if key in PRINT_MATCH or key=='2023410':
            pkg=f'CRPT-118hrpt{report}'
            row['print']=f'https://www.govinfo.gov/content/pkg/{pkg}/html/{pkg}.htm' if key!='2023219' else (
                'https://www.govinfo.gov/content/pkg/CRPT-118hrpt59/pdf/CRPT-118hrpt59.pdf#page=5')
        if key in RECORD:
            rule,loc,yes,no,result,scope = RECORD[key]
            require(yes!=no and result==('agreed to' if yes>no else 'rejected'))
            row['offer']=dict(date=day, page=page, source=crec(day), spanSHA256=OFFERS[key],
                              scope=scope, ruleInvoked=f'H.Res.{rule}')
            row['recorded']=dict(source=crec(date), page=loc, roll=int(key[4:]), result=result,
                                 ayes=yes,noes=no, present=1 if key=='2023688' else None)
            if key!='2023219':
                row['digestCrosscheck']=crec(date,'dailydigest')
        row['printOfferDecision']=bool(row['printMatched'] and row['offer'] and row['recorded'] and not row['hold'])
        out[key]=row
    return out

class Six(unittest.TestCase):
    def test_partition(self):
        a=admit(*sources())
        self.assertEqual({k for k,v in a.items() if v['printOfferDecision']},PRINT_MATCH)
        self.assertEqual({k for k,v in a.items() if v['recorded']},set(RECORD))
        self.assertEqual(len({v['parent'] for v in a.values()}),5)
        self.assertTrue(all(v['personal'] is v['issueReview'] is v['passage'] is None for v in a.values()))
        self.assertIsNone(a['2023410']['offer'])
        self.assertIsNone(a['2023421']['recorded'])
        self.assertFalse(a['2024214']['printOfferDecision'])
        self.assertEqual(a['2023688']['designation'],'118-280 A2')
        self.assertIn('C12',a['2023688']['citationConflict'])

    def test_adverse(self):
        c,rows=sources()
        for key,update in [('2023410',dict(amendment='118hamdt341')),
                           ('2023688',dict(part='C',printed='12')),('2023410',dict(printed='5')),
                           ('2023421',dict(page='H4529')),('202424',dict(question='On Passage')),
                           ('2023219',dict(report='118-59')),('2024214',dict(measure='119hr8146')),
                           ('2023688',dict(offered='2023-11-30'))]:
            with self.assertRaises(ValueError):
                admit(c,[dict(r,**update) if r['roll']==key else r for r in rows])
        with self.assertRaises(ValueError):
            admit(c,rows+rows[:1])

if __name__=='__main__':
    print(json.dumps(admit(*sources()),sort_keys=True,ensure_ascii=False))
