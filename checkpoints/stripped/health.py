"""Recheck the bounded Title I instruction. No use of member ballots or later law."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'area-audit'))
from area_audit import check, lines

DIGEST = 'cca2c72d44b648a5aa101fa19264936e61f7229e917e0e05a178a0f3ee302661'


def packet():
    raw = (HERE/'health.json').read_bytes()
    check(sha256(raw).hexdigest()==DIGEST, 'packet digest')
    return json.loads(raw)


def compare(p):
    clerk, floor, rule = p['clerk'], p['floor'], p['rule']
    check(clerk['url']=='https://clerk.house.gov/Votes/2025151' and clerk['header']==[
        'Roll Call 151 | Bill Number: H. R. 2483','Jun 04, 2025, 05:09 PM | 119th Congress, 1st Session',
        'Vote Question: On Passage'], 'wrong House question')
    check(floor['passage']==['H R 2483 – SUPPORT for Patients and Communities Reauthorization Act',
          'On passage Passed by the Yeas and Nays: 366 – 57 (Roll no. 151).'], 'result')
    check('bill (H.R. 2483)' in rule['bill'] and 'Rules Committee Print 119-4 shall be considered as adopted'
          in rule['deemed'] and 'except those printed in part A' in rule['deemed']
          and 'Rules Committee Print 119-4 – Showing the text of H.R. 2483' in p['schedule']['entry'], 'rule')
    check(p['report']['partA']==['At the end of title '+n+', add the following:' for n in ['II','II','IV','III']],
          'further amendments')
    printed, eh = p['print'], p['eh']
    check('RULES COMMITTEE PRINT 119–4 TEXT OF H.R. 2483,' in printed['cover']
          and printed['url'].startswith('https://docs.house.gov/billsthisweek/20250602/RCP_H2483_')
          and eh['version']=='[H.R. 2483 Engrossed in House (EH)]'
          and eh['url'].endswith('/BILLS-119hr2483eh/html/BILLS-119hr2483eh.htm'), 'stage')
    check(printed['title']=='1 TITLE I—PREVENTION' and eh['title']=='TITLE I--PREVENTION'
          and printed['section']=='3 '+eh['section'] and eh['section'].startswith('SEC. 103.'), 'locator')
    body = lines(printed['page3'],5).replace('IN GENERAL.', 'In General.').replace('—','--').replace('–','-')
    check(body == eh['instruction'] and 'Section 392A' in body and '(1) in subsection (a)(2)' in body
          and "in subparagraph (D), by striking ``opioids'' and inserting ``substances causing overdose''" in body,
          'replacement')
    return dict(roll='2025151',measure='119hr2483',question='On Passage',outcome='Passed',
                stage='119hr2483eh',locator='§103(a)(1)(B)',instruction_sha256=sha256(body.encode()).hexdigest())


if __name__=='__main__':
    print(json.dumps(compare(packet()),sort_keys=True))
