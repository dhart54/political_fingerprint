"""Offline public committee evidence. Run python -B test_transport_offers.py or add --report.
Scope: event 119211, all Foushee/Massie-labeled offers on the H.R.8870 substitute
in the 146 amendment index entries (not a date-wide or member-wide census).
Order is one-based listing position, not timing. May 21 is the markup date.
Each PDF was independently opened from its bullet. Store a 250-character opening
and digest of extracted lines, not a PDF checksum. To reproduce the text pin,
drop URL and line/page prefixes, lines starting G:, g:, May or the end diamond,
retain printed line numbers, map discretionary breaks to space, collapse
whitespace. Use exact archived extraction for comparison, never auto-normalize
a mismatch. Printed section blanks do not supply enacted section numbers.
"""
import hashlib
import json
import re
import sys
import unittest

EVENT='https://docs.house.gov/Committee/Calendar/ByEvent.aspx?EventID=119211'
BASE='https://docs.house.gov/meetings/PW/PW00/20260521/119211/'
MEETING=BASE+'HMKP-119-PW00-20260521-SD003.pdf#page=1'
DIRECTORY='https://clerk.house.gov/Members/F000477'
# Clerk heading and district. No party or voting data.
PERSON=('F000477','Valerie P. Foushee','North Carolina','4th',DIRECTORY)
RAW=r'''[
  {
    "n": "064",
    "order": 27,
    "bullet": "An Amendment to the Amendment in the Nature of a Substitute to H.R. 8870, offered by Mrs. Foushee of North Carolina (Foushee 064); was NOT AGREED TO by voice vote. [PDF] Added 05/27/2026 at 09:36 AM",
    "url": "https://docs.house.gov/meetings/PW/PW00/20260521/119211/BILLS-119-8870-F000477-Amdt-064.pdf",
    "stamp": "20",
    "pages": 1,
    "footer": "FOUSHE_064.XML",
    "excerpt": "AMENDMENT OFFERED BY MRS. FOUSHEE OF NORTH CAROLINA At the end of subtitle A of title I, insert the fol lowing: 1 SEC. 11ll. EXTENSION OF ELECTRIC VEHICLE CHARGING 2 INFRASTRUCTURE FUNDING PROGRAMS. 3 The Highway Infrastructure Program of the Federal",
    "text_sha256": "0e965d62c1e19d101ef3c6d392cb0ba2ea3487100bce199041aae7484b165488"
  },
  {
    "n": "065",
    "order": 61,
    "bullet": "An Amendment to the Amendment in the Nature of a Substitute to H.R. 8870, offered by Mrs. Foushee of North Carolina (Foushee 065); was NOT AGREED TO BY voice vote. [PDF] Added 05/27/2026 at 09:36 AM",
    "url": "https://docs.house.gov/meetings/PW/PW00/20260521/119211/BILLS-119-8870-F000477-Amdt-065.pdf",
    "stamp": "20",
    "pages": 1,
    "footer": "FOUSHE_065.XML",
    "excerpt": "AMENDMENT OFFERED BY MRS. FOUSHEE OF NORTH CAROLINA Page 19, after line 10 insert the following (and re designate subsequent subparagraphs accordingly): 1 (B) CHARGING AND FUELING INFRASTRUC 2 TURE GRANTS.—To carry out section 151(f) of 3 title 23, U",
    "text_sha256": "b913abcaf4386cc5f687954eb013893cfb93e14cb81863677d191ab5af229203"
  },
  {
    "n": "063",
    "order": 78,
    "bullet": "An Amendment to the Amendment in the Nature of a Substitute to H.R. 8870, offered by Mrs. Foushee of North Carolina (Foushee 063); was WITHDRAWN. [PDF] Added 05/27/2026 at 09:36 AM",
    "url": "https://docs.house.gov/meetings/PW/PW00/20260521/119211/BILLS-119-8870-F000477-Amdt-063.pdf",
    "stamp": "19",
    "pages": 8,
    "footer": "FOUSHE_063.XML",
    "excerpt": "AMENDMENT OFFERED BY MRS. FOUSHEE OF NORTH CAROLINA At the end of subtitle C of title I of the bill, add the following: 1 SEC. 13ll. IMPACT ACT 2.0. 2 (a) PURPOSE.—The purpose of this section is to en 3 courage States to improve State-level cement, c",
    "text_sha256": "a3bf5c6a3fcaaf658ae91c98299e8c6e235e63191cad7a9fa4bee9fb26e6157b"
  },
  {
    "n": "061",
    "order": 91,
    "bullet": "An Amendment to the Amendment in the Nature of a Substitute to H.R. 8870, offered by Mrs. Foushee of North Carolina (Foushee 061); was NOT AGREED TO by a recorded vote of 28 Yeas and 36 Nays (RC#101). [PDF] Added 05/27/2026 at 09:36 AM",
    "url": "https://docs.house.gov/meetings/PW/PW00/20260521/119211/BILLS-119-8870-F000477-Amdt-061.pdf",
    "stamp": "18",
    "pages": 2,
    "footer": "FOUSHE_061.XML",
    "excerpt": "AMENDMENT OFFERED BY MRS. FOUSHEE OF NORTH CAROLINA At the end of subtitle E of title X, insert the fol lowing: 1 SEC. 10516. SET-ASIDE FOR STATES. 2 Section 22907 of title 49, United States Code, is fur 3 ther amended by adding at the end the follow",
    "text_sha256": "3849b59fdb766e9592701f5b7070101aebf1fa2167c5ddf23b0b34fb6a106005"
  },
  {
    "n": "066",
    "order": 97,
    "bullet": "An Amendment to the Amendment in the Nature of a Substitute to H.R. 8870, offered by Mrs. Foushee of North Carolina (Foushee 066); was NOT AGREED TO by voice vote. [PDF] Added 05/27/2026 at 09:36 AM",
    "url": "https://docs.house.gov/meetings/PW/PW00/20260521/119211/BILLS-119-8870-F000477-Amdt-066.pdf",
    "stamp": "20",
    "pages": 1,
    "footer": "FOUSHE_066.XML",
    "excerpt": "AMENDMENT OFFERED BY MRS. FOUSHEE OF NORTH CAROLINA Page 176, insert after line 23 the following (and re designate the following subsections accordingly): 1 ‘‘(g) EXCEPTION FOR SENIORS.—The fees imposed 2 under this section shall not apply to seniors",
    "text_sha256": "bc3fba534f08de38b90b3e5e4e05606dbcffd1de636fba436c1697928aef1e0b"
  }
]'''
PIN='4e2810d4a5a689de8fc4db936c1bc887ab2cce4863a0f9f07e656f71a5cfd86f'
PREFIX='An Amendment to the Amendment in the Nature of a Substitute to H.R. 8870, offered by Mrs. Foushee of North Carolina '
POST=' [PDF] Added 05/27/2026 at 09:36 AM'
STATES={'NOT AGREED TO BY VOICE VOTE.':'voice_not_agreed',
        'NOT AGREED TO BY A RECORDED VOTE OF 28 YEAS AND 36 NAYS (RC#101).':'recorded_not_agreed',
        'WITHDRAWN.':'withdrawn'}
SCOPE={'061':'49 USC 22907 state rail set-aside, minimum allocation and nonduplication',
       '063':'Title I subtitle C, IMPACT Act 2.0, low-emissions highway materials',
       '064':'Title I subtitle A, changes program years for electric vehicle charging infrastructure',
       '065':'Page 19 after line 10, 23 USC 151(f) charging and fueling grants FY2027-31',
       '066':'Page 176 after line 23, fee exception for seniors age 65 or older on fixed income'}


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def archive():
    if sha(RAW)!=PIN:
        raise ValueError('source drift')
    return json.loads(RAW)


def join(row, identities, *, event=EVENT, day='2026-05-21', parent='119hr8870', stage='ANS', text=None):
    """Return one documented offer or withhold. Only independently pinned inputs count."""
    if (event,day,parent,stage)!=(EVENT,'2026-05-21','119hr8870','ANS'):
        return None
    if row not in archive() or list(identities)!=[PERSON]:
        return None
    n=row['n']
    actor=PERSON[0]
    if row['url']!=BASE+f'BILLS-119-8870-{actor}-Amdt-{n}.pdf':
        return None
    if row['footer']!=f'FOUSHE_{n}.XML' or not row['excerpt'].startswith(
            'AMENDMENT OFFERED BY MRS. FOUSHEE OF NORTH CAROLINA '):
        return None
    if text is not None and (not text.startswith(row['excerpt']) or sha(text)!=row['text_sha256']):
        return None
    m=re.fullmatch(re.escape(PREFIX+f'(Foushee {n}); was ')+r'(.+)'+re.escape(POST),row['bullet'])
    if not m or m[1].upper() not in STATES:
        return None
    return dict(key=['119','PW00','119211',parent,stage,actor,n,'offer'],
                listing_order=row['order'],meeting_date=day,document_date='2026-05-'+row['stamp'],
                posted='2026-05-27',actor=actor,role='offered',scope=SCOPE[n],
                disposition=STATES[m[1].upper()],event=event,meeting_source=MEETING,
                identity_source=DIRECTORY,document=row['url'],extract_sha256=row['text_sha256'])


def union(rows):
    out={}
    for row in rows:
        hit=join(row,[PERSON])
        if hit is None:
            raise ValueError('hold conflicting evidence')
        out[tuple(hit['key'])]=hit
    return list(sorted(out.values(),key=lambda x:x['listing_order']))


def report():
    return dict(version=1,unit='committee offer',index_entries=146,meeting=EVENT,
                withholding=['missing or ambiguous independent identity','draft without explicit offer',
                             'different meeting, date, parent or stage','unmatched link, text or disposition'],
                unknown=['individual vote','formal sponsorship','authorship','later passage','implementation'],
                actions=union(archive()))


class Checks(unittest.TestCase):
    def test_union(self):
        rows=archive()
        out=union(rows)
        self.assertEqual(out,union(rows[::-1]+rows))
        self.assertEqual([x['key'][6] for x in out],['064','065','063','061','066'])
        self.assertEqual([x['disposition'] for x in out],['voice_not_agreed','voice_not_agreed',
                          'withdrawn','recorded_not_agreed','voice_not_agreed'])
        self.assertEqual(len(set(x['extract_sha256'] for x in out)),5)

    def test_identity(self):
        first=archive()[0]
        collision=('M001184',*PERSON[1:])
        for candidates in ([],[collision],[PERSON,collision],[PERSON,PERSON]):
            self.assertIsNone(join(first,candidates))
        for change in [dict(event=EVENT+'0'),dict(stage='bill'),dict(parent='119hr5089'),
                       dict(day='2026-05-27'),dict(day='2026-05-20'),dict(text='draft')]:
            self.assertIsNone(join(first,[PERSON],**change))

    def test_sibling_and_draft(self):
        one,two=archive()[:2]
        for field in ('order','n','url','footer','excerpt','text_sha256','bullet'):
            with self.assertRaises(ValueError):
                union([one,dict(one,**{field:two[field]})])
        for word in ['drafted','submitted','sponsored']:
            self.assertIsNone(join(dict(one,bullet=one['bullet'].replace('offered',word)),[PERSON]))


if __name__=='__main__':
    if sys.argv[1:]==['--report']:
        print(json.dumps(report(),sort_keys=True,indent=2))
    else:
        unittest.main()
