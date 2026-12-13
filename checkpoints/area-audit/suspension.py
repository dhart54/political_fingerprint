"""Replay one House question outside the four phone tasks, using official extracts.

Run python -B -m unittest test_suspension and python -B suspension.py here.
The packet digest pins selected passages only. Compare the introduced section
102 against suspension print page 4 lines 1–23, Record H6790 and House EH
section 103. The print cover identifies the replacement. The December 11
motion starts at H6789. Use the postponement at the end of that item and
the resumption and disposition at H6836, not the preliminary voice assessment.
The December 12 decision uses Record excerpts separated by omitted material.
No ballot fields. See renewal.py for independent Clerk header corroboration.

The packet joins wrapped HTML lines and omits page labels inside the motion.
The numbered PDF extract retains its line numbers. Join only the documented
breaks and map heading case, heading dashes, code citation dashes and quotation
glyphs. All operative punctuation and conditions must survive comparison.
This is a clause and House action check only. No member or enactment inference.
"""
from hashlib import sha256
import json
import sys
from area_audit import HERE, check, read, verify

sys.path.insert(0, str(HERE.parent / 'stripped'))
import health

PACKET = '206879cce69ed9bfe8c3c972cfe320012b4d68cc6d9cd5c66821e4efef1b3087'


def printed(rows):
    # PDF extraction splits these six words with a discretionary break.
    check(len(rows) == 23, 'page 4 extent')
    words = []
    for n, row in enumerate(rows, 1):
        number, text = row.split(' ', 1)
        check(number == str(n), 'line order')
        if n in (2, 4, 10, 13, 14, 16):
            words[-1] += text
        else:
            words.append(text)
    body = ' '.join(words).replace('‘‘', chr(96)*2).replace('’’', "''")
    body = body.replace('—Section', '--Section').replace('280b–1', '280b-1')
    for heading in ('Evidence-based Prevention Grants.',
                    'Use of Grants by States, Localities, and Indian Tribes to Conduct Wastewater Surveillance.',
                    'Authorization of Appropriations.'):
        body = body.replace(heading.upper(), heading)
    return body


def audit(p):
    ih, eh = p['introduced'], p['engrossed']
    for code, doc, label in [('ih', ih, 'Introduced'), ('eh', eh, 'Engrossed')]:
        package = 'BILLS-118hr4531' + code
        check(doc['url'] == f'https://www.govinfo.gov/content/pkg/{package}/html/{package}.htm'
              and doc['version'] == f'[H.R. 4531 {label} in House ({code.upper()})]', 'version')
    schedule, floor = p['schedule'], p['print']
    check(schedule['url'] == 'https://docs.house.gov/floor/Default.aspx?date=2023-12-11'
          and schedule['entry'] == ['H.R. 4531', 'Support for Patients and Communities Reauthorization Act, as amended']
          and floor['url'] == 'https://docs.house.gov/billsthisweek/20231211/HR%204531%20-%20Guthrie.pdf'
          and 'strikes all after the enacting clause and inserts a new text' in floor['cover']
          and floor['cover'].endswith('118TH CONGRESS 1ST SESSION H. R. 4531'), 'suspension')
    offer, vote = p['motion'], p['decision']
    for doc, day, page in [(offer, 11, 'H6789'), (vote, 12, 'H6836')]:
        pkg = f'CREC-2023-12-{day}'
        check(doc['url'] == f'https://www.govinfo.gov/content/pkg/{pkg}/html/{pkg}-pt1-Pg{page}.htm', 'Record')
    subject = offer['offer'].split('I move to ', 1)[-1].removesuffix('.')
    check(subject.startswith('suspend the rules and pass the bill (H.R. 4531)') and subject.endswith(', as amended')
          and 'pass the bill, H.R. 4531, as amended.' in offer['close']
          and 'The yeas and nays were ordered.' in offer['close']
          and offer['close'].endswith('further proceedings on this motion will be postponed.')
          and vote['question'].endswith('unfinished business is the vote on the motion to ' + subject +
                                        ', on which the yeas and nays were ordered.'), 'postponed motion')
    check(vote['page'] == 'H6836' and vote['roll'] == '[Roll No. 715]'
          and vote['outcome'] == 'So (two-thirds being in the affirmative) the rules were suspended and the bill, as amended, was passed.'
          and eh['stamp'] == 'Passed the House of Representatives December 12, 2023.', 'disposition')
    body = printed(floor['page4'])
    check(body == offer['H6790'] == eh['section'], 'three-way text')
    check(sha256(body.encode()).hexdigest() == 'b5922d8aaae69f96bbbd22016cc0477eb74ba2f9aed68177b853b3eec466a556', 'frozen section')
    heading, a = body.split(' (a) ', 1)
    first, rest = a.split(' (b) ', 1)
    second, third = rest.split(' (c) ', 1)
    check(heading == 'SEC. 103. PREVENTING OVERDOSES OF CONTROLLED SUBSTANCES.'
          and 'Section 392A(a)(2)(D)' in first and ', such as the fentanyl crisis,' in first
          and 'Section 392A(a)(3)(A)' in second and 'if it is determined by appropriate evidence that' in second
          and 'Section 392A(e)' in third, 'instruction scope')
    expected = (heading.replace('103.', '102.') + ' (a) ' +
                first.replace('Evidence-based', 'Evidence-Based') + ' (b) ' + third)
    check(ih['section'] == expected and ih['next'].startswith('SEC. 103. RESIDENTIAL TREATMENT'), 'introduced scope')
    return dict(roll='2023715', date='2023-12-12', question='Suspend rules and pass as amended',
                result='Passed', stage='118hr4531eh', locator='§103(a)–(c)',
                section_sha256=sha256(body.encode()).hexdigest())


def replay():
    history = read('../../frontend/tests/renewal-sources.json',
                   'e908d5c140fcfc75a4831ec5ec13026a5354378db6ae91413780a18c11f427f1')
    primary = audit(read('suspension.json', PACKET))
    later = health.compare(health.packet())
    other = verify(read('s5.json', 'aa6a7a6aef754eb537b5a8eb509b59bd7b01fa43e83af2699a61e61c9504adaf'))
    check([(x['house'], x['version']) for x in history if x['house'] == primary['roll']]
          == [(primary['roll'], primary['stage'])], 'history identity only')
    check(later['roll'] == '2025151' and later['question'] != primary['question']
          and other == '202523', 'independent controls')
    return dict(held_out=primary, prior_control_rolls=[later['roll'], other])


if __name__ == '__main__':
    print(json.dumps(replay(), sort_keys=True))
