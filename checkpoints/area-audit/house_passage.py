"""House engrossment and passage only. Run each control without any profile input."""
from pathlib import Path
import sys

from area_audit import check, read

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'stripped'))
import health

DIGEST = '3c4fc4435e5d258760394d23e95e73046b7969d69b68124d43257a14c98d81c8'
CASES = {
    '83': (1048, '03-27', 'March 27', 242, 11, 12),
    '151': (2483, '06-04', 'June 4', 458, 35, 35),
    '33': (27, '02-06', 'February 6', 93, 26, 27),
}


def load():
    return read('house-passage.json', DIGEST)


def record(step, day, page):
    issue = 'CREC-2025-' + day
    check(step['url'] == f'https://www.govinfo.gov/content/pkg/{issue}/pdf/{issue}-house.pdf#page={page}', 'locator')
    return step['text']


def compare(record_text, eh):
    body = record_text.replace('‘‘', chr(96)*2).replace('’’', "''").replace('—', '--')
    for heading in ['In General.', 'Disclosure Reports.', 'Aggregate gifts and contract disclosures.']:
        body = body.replace(heading.upper() + '--', heading + '--')
    check(body == eh['body'], 'passage wording')


def education(p):
    check('Rules Committee Print 119-1 shall be considered as adopted' in p['rule']['text']
          and 'Committee Print 119–1 shall be considered as adopted' in record(p['substitute'], '03-25', 25),
          'substitute')
    start = ' '.join(record(step, '03-25', i) for i, step in enumerate(p['start'], 25))
    compare(start, p['eh'])
    check('$50,000 or more' in start and 'indeterminate' in start and 'without regard to the value' in start,
          'threshold scope')
    a = p['rejected']
    offer = record(a['offer'], '03-25', 35)
    delay = record(a['delay'], '03-25', 36)
    q = record(a['question'], '03-27', 9)
    check('AMENDMENT NO. 4 OFFERED BY MR. SELF' in offer
          and 'Page 2, line 5, strike ‘‘$50,000’’ and insert ‘‘$1’’.' in offer
          and 'ayes appeared to have it' in delay and 'will be postponed' in delay
          and 'vote on amendment No. 4, printed in House Report 119–38' in q
          and 'ayes prevailed by voice vote' in q and q.endswith('[Roll No. 80]')
          and record(a['result'], '03-27', 10) == 'So the amendment was rejected.'
          and a['clerk']['url'] == 'https://clerk.house.gov/Votes/202580'
          and a['clerk']['header'][2:] == ['Vote Question: On Agreeing to the Amendment',
              'Amendment Author: Self of Texas Amendment No. 4', 'Status: Failed'], 'separate amendment')


def justice(p):
    check('further amendment printed in part B' in p['rule']['text']
          and 'part A of House Report 119–2 shall be considered as adopted' in record(p['deemed'], '02-06', 12)
          and 'amendment No. 2 to the bill, H.R. 27' in record(p['adjacent'], '02-06', 25)
          and 'printed in part B of House Report 119–2' in p['adjacent']['text']
          and record(p['roll'], '02-06', 26) == '[Roll No. 32]'
          and p['returnToHouse']['text'].startswith('So the amendment was rejected.'), 'separate amendment')
    body = record(p['start'], '02-06', 12)
    check('end of schedule I' in body and 'Unless specifically exempted or unless listed in another schedule' in body,
          'scope')
    compare(body, p['eh'])


def verify(roll, p):
    bill, day, date, rule, page, last = CASES[roll]
    returned = record(p['returnToHouse'], day, page)
    question = record(p['question'], day, page)
    check('engrossment and third reading' in returned and 'ordered to be engrossed' in question
          and 'question is on passage of the bill.' in question and question.endswith(f'[Roll No. {roll}]')
          and record(p['outcome'], day, last) == 'So the bill was passed.', 'recorded question')
    if roll != '33':
        check(f'(H.R. {bill})' in returned and f'Resolution {rule}' in returned
              and 'The amendments were agreed to.' in returned, 'amendments returned')
    if roll == '151':
        check(health.compare(health.packet())['roll'] == '2025151' and 'yeas 366, nays 57,' in question,
              'health')
    else:
        header = p['clerk']['header']
        check(p['clerk']['url'] == 'https://clerk.house.gov/Votes/2025' + roll
              and header[0] == f'# Roll Call {roll} | Bill Number: H. R. {bill}'
              and header[1].startswith(date[:3] + ' ' + day[-2:] + ', 2025,')
              and header[2:] == ['Vote Question: On Passage', 'Status: Passed'], 'Clerk')
        check(f'(H.R. {bill})' in p['rule']['text'] and p['rule']['url'].endswith(f'/BILLS-119hres{rule}eh.htm')
              and p['eh']['stamp'] == f'Passed the House of Representatives {date}, 2025.'
              and p['eh']['version'] == f'[H.R. {bill} Engrossed in House (EH)]'
              and p['eh']['url'].endswith(f'/BILLS-119hr{bill}eh.htm'), 'bill version')
        (education if roll == '83' else justice)(p)
    check(p == load()[roll], 'extract drift')
    return f'2025{roll} H.R. {bill} EH · bounded passage verified'


if __name__ == '__main__':
    for key in sys.argv[1:] or CASES:
        print(verify(key, load()[key]))
