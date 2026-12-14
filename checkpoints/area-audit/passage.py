"""Replay only actor-free S. 5 sources, independent of coverage summaries."""
from area_audit import check, read, verify


def load():
    return (read('s5.json', 'aa6a7a6aef754eb537b5a8eb509b59bd7b01fa43e83af2699a61e61c9504adaf'),
            read('s5-passage.json', '444a7ea689d514faf56dc65b502630dfddb9a42bf6c5acd102735e1a5fd6e682'))


def custody_scope(es):
    check('is inadmissible under paragraph (6)(A), (6)(C), or (7) of section 212(a); and '
          '``(ii) is charged with, is arrested for, is convicted of, admits having committed, or admits'
          in es['trigger'], 'two conditions')
    check(es['detainer'].endswith('shall issue a detainer for an alien described in paragraph (1)(E) and, '
          'if the alien is not otherwise detained by Federal, State, or local officials, '
          "shall effectively and expeditiously take custody of the alien.''."), 'conditional custody')


def passage(base, proof):
    custody_scope(base['senate'])
    check(verify(base) == '202523', 'passage')
    for key, page in [('call', 17), ('delay', 24), ('question', 25), ('result', 26), ('message', 29)]:
        day, chamber = ('23', 'senate') if key == 'message' else ('22', 'house')
        issue = 'CREC-2025-01-' + day
        check(proof[key]['url'] == f'https://www.govinfo.gov/content/pkg/{issue}/pdf/{issue}-{chamber}.pdf#page={page}', key)
    check('House Resolution 53, I call up the bill (S. 5)' in proof['call']['text']
          and 'The text of the bill is as follows: S. 5' in proof['call']['text'], 'call')
    delay = proof['delay']['text']
    question = proof['question']['text']
    check('was read the third time' in delay and 'question is on passage' in delay
          and 'further proceedings on this question will be postponed' in delay
          and 'unfinished business is the vote on passage of the bill (S. 5)' in question
          and question.endswith('[Roll No. 23]') and proof['result']['text'] == 'So the bill was passed.'
          and 'House has passed the following bill, without amendment: S. 5.' in proof['message']['text'],
          'disposition')
    check(proof['enrolled']['version'] == '[S. 5 Enrolled Bill (ENR)]'
          and proof['enrolled']['url'] == base['senate']['url'].replace('119s5es', '119s5enr')
          and proof['law']['version'] == 'Public Law 119-1'
          and proof['law']['url'] == 'https://www.govinfo.gov/content/pkg/PLAW-119publ1/html/PLAW-119publ1.htm'
          and proof['law']['approval'] == 'Approved January 29, 2025.'
          and 'Jan. 22, considered and passed House.' in proof['law']['history'], 'later versions')
    for field in ('trigger', 'detainer'):
        record = proof['call'][field].replace('‘‘', chr(96)*2).replace('’’', "''").replace('DETAINER.—', 'Detainer.--')
        check(record == base['senate'][field] == proof['enrolled'][field] == proof['law'][field], field)


if __name__ == '__main__':
    passage(*load())
    print('Roll 23 passed without amendment. Two section 2 passages match through Public Law 119-1.')
