"""Explicit two-decision review. Public sources only, no profile data loader."""
from dataclasses import dataclass
import json

from independence import Decision, HERE, catalog, check, pair, read, sha256

DESIGN = 'a88bc886761a2e59bc9f8e4b87001dd53571ee4cbcfbfc62a1bc4081e2518502'
PROOF = '02cb2242c73f7e432e2e2dfeac42e86f64f8dbbd55cc4ceaf72c5d7697ff53db'
REVIEW = ('4effa4aaec539a718eddc0491d1d395fadd6b699ecf220e8b710616a4c92e4ce',
          '4db25be3320015e303c2daea17214c5a355dd8e782900e84f46bef835cd87f23')


def packet():
    check(sha256((HERE/'second-episode.md').read_bytes()).hexdigest() == DESIGN, 'scope')
    return read('hr2494.json', PROOF)


def record(step, page):
    issue = 'CREC-2023-05-17'
    check(step['url'] == f'https://www.govinfo.gov/content/pkg/{issue}/pdf/{issue}-house.pdf#page={page}', 'page')
    return step['text']


def clerk(item, roll, question, result):
    header = item['header']
    check(item['url'] == 'https://clerk.house.gov/Votes/2023' + str(roll)
          and header[0] == f'# Roll Call {roll} | Bill Number: H. R. 2494'
          and header[1].startswith('May 17, 2023, ') and header[1].endswith('118th Congress, 1st Session')
          and header[2] == 'Vote Question: ' + question and header[-1] == 'Status: ' + result, 'Clerk')


def verify(p):
    eh = p['eh']
    check('Rules Committee Print 118–4' in record(p['substitute'], 19)
          and 'part A of House Report 118–59' in record(p['scope'], 19)
          and eh['url'] == 'https://www.govinfo.gov/content/pkg/BILLS-118hr2494eh/html/BILLS-118hr2494eh.htm'
          and eh['version'] == '[H.R. 2494 Engrossed in House (EH)]'
          and eh['stamp'] == 'Passed the House of Representatives May 17, 2023.', 'version')
    start = record(p['start'], 19).replace('‘', chr(96)).replace('’', "'").replace('—', '--')
    for heading in ['Assault of law enforcement officer', 'In general', 'Circumstances', 'Definitions']:
        start = start.replace(heading.upper() + '.--', heading + '.--')
    check(start == eh['section2'] and 'Section 237(a)(2)' in start
          and 'convicted of, who admits having committed, or who admits committing acts' in start
          and 'is deportable.' in start, 'deportability text')
    first, second = p['edits']
    for number, edit, name, opening, last, status, disposition in [
        (1, first, 'BOEBERT', 25, 26, 'Agreed to', 'agreed to'),
        (2, second, 'CORREA', 26, 27, 'Failed', 'rejected')]:
        roll = 222 + number
        clerk(edit['clerk'], roll, 'On Agreeing to the Amendment', status)
        heading = record(edit['designation'], 19)
        question = record(edit['question'], opening)
        check(edit['no'] == number and f'AMENDMENT NO. {number} OFFERED' in heading and name in heading
              and edit['clerk']['header'][3].endswith(f'Part A Amendment No. {number}')
              and f'vote on amendment No. {number}, printed in part A of House Report 118–59' in question
              and name in question and question.endswith(f'[Roll No. {roll}]')
              and record(edit['outcome'], last) == f'So the amendment was {disposition}.', 'edit identity')
    check(record(first['offer'], 19) == 'Add at the end of the bill the following: ' + eh['section3']
          and 'On an annual basis' in eh['section3']
          and record(second['offer'], 20) == 'Page 1, beginning on line 12, strike ‘‘convicted of,’’ and all that follows through the end of line 14 and insert ‘‘convicted of’’.',
          'offered edits')
    returned = record(p['reported'], 27)
    question = record(p['question'], 27)
    check('(H.R. 2494)' in returned and 'House Resolution 398' in returned
          and 'substitute, as amended. The amendment was agreed to.' in returned
          and 'ordered to be engrossed' in question and 'question is on passage of the bill' in question
          and question.endswith('[Roll No. 225]') and record(p['outcome'], 27) == 'So the bill was passed.', 'passage')
    clerk(p['clerk'], 225, 'On Passage', 'Passed')
    check(p == packet(), 'source drift')
    return Decision('Immigration', 'officer assault deportability', '2023225', '118hr2494', '2023-05-17',
                    'passage', 'On Passage', 'EH', 'Passed', p['clerk']['url'], p['outcome']['url'],
                    eh['url'], '§2, proposed INA §237(a)(2)(G)', eh['section2'],
                    'The text includes specified admissions as well as convictions. Deportability alone does not establish actual removal.',
                    p['start']['url'])


def reviewed():
    rows = catalog()
    proof = packet()
    a = verify(proof)
    b = rows['202523']
    check(proof['s5']['url'] == b.limitation_source and 'Section 236(c)' in proof['s5']['text']
          and 'is inadmissible under paragraph' in b.wording and 'is charged with, is arrested for' in b.wording
          and 'assault of a law enforcement officer' in b.wording and 'shall issue a detainer' in b.wording,
          'separate custody mechanism')
    check((b.digest(), a.digest()) == REVIEW, 'renew pair review')
    rows[a.roll] = a
    return rows, {tuple(sorted(REVIEW)): 'same topic, separate proposals and episodes'}


@dataclass(frozen=True)
class FixtureBinding:
    owner: str
    roll: str
    digest: str


def fixture_eligibility(owner, bindings, trusted):
    """Model an exact source join only. Never infer a direction or initiative."""
    if owner not in ('fixture-A', 'fixture-B') or len(bindings) != 2:
        return 'unknown'
    rows, reviews = reviewed()
    matched = []
    for entry in bindings:
        if type(entry) is not FixtureBinding or entry.owner != owner:
            return 'unknown'
        decision = rows.get(entry.roll)
        if not decision or trusted.get((owner, entry.roll)) != entry.digest or decision.digest() != entry.digest:
            return 'unknown'
        matched.append(decision)
    return pair(*matched, rows, reviews)


if __name__ == '__main__':
    rows, reviews = reviewed()
    selected = [rows[k] for k in ('2023225', '202523')]
    print(json.dumps(dict(decisions=[d.roll for d in selected], relationship=pair(*selected, rows, reviews),
                          member_support=None, initiative=None, reader_evaluation=None), sort_keys=True))
