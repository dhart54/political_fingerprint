"""One House package, one bounded provision, no profile joins."""
import json
from independence import Decision, HERE, catalog, check, pair, read, sha256

REVIEW = ('94f15a79540c23533478ef7aa64b424b33fe491d58306b6e89e238c8040d4c40', 'b149cb2cd32024f7b06aaea61f6b5cc05d2f57868a134c027781642bcf4e4c56')


def packet():
    check(sha256((HERE/'health-reform-scope.md').read_bytes()).hexdigest() ==
          '0fca518f02f955a89fd6075799d2cebe9cfb8c83caee5dc78a99f7d7ab554943', 'scope')
    return read('hr6703.json', '75ce5b7da599fba947abdd5c2612eed7cc570fbc4f593aea4ed57490fccbd8e3')


def record(step, page):
    issue = 'CREC-2025-12-17'
    check(step['url'] == f'https://www.govinfo.gov/content/pkg/{issue}/pdf/{issue}-house.pdf#page={page}', 'page')
    return step['text']


def clerk(item, number, time, question, result):
    check(item['url'] == 'https://clerk.house.gov/Votes/2025' + str(number) and item['header'] == [
        f'# Roll Call {number} | Bill Number: H. R. 6703',
        f'Dec 17, 2025, {time} PM | 119th Congress, 1st Session',
        'Vote Question: ' + question, 'Lower Health Care Premiums for All Americans Act',
        'Status: ' + result], 'Clerk question')


def section(p):
    eh = p['eh']
    check(p['rule']['url'].endswith('/BILLS-119hres953eh/html/BILLS-119hres953eh.htm')
          and 'bill (H.R. 6703)' in p['rule']['text'] and 'one motion to recommit.' in p['rule']['text']
          and 'House Resolution 953, I call up the bill (H.R. 6703)' in record(p['opening'], 12),
          'floor authority')
    check(eh['version'] == '[H.R. 6703 Engrossed in House (EH)]'
          and eh['url'] == 'https://www.govinfo.gov/content/pkg/BILLS-119hr6703eh/html/BILLS-119hr6703eh.htm'
          and eh['stamp'] == 'Passed the House of Representatives December 17, 2025.'
          and eh['prior'] in p['opening']['text'] and eh['next'].startswith('SEC. 103.'), 'EH')
    body = record(p['floor'], 13).replace('‘‘', chr(96)*2).replace('’’', "''")
    body = body.replace('(a) IN GENERAL.—', '(a) In General.--').replace(
        '(b) EFFECT ON OTHER LAWS.—', '(b) Effect on Other Laws.--')
    check(body == eh['section'] and body.startswith('SEC. 102.') and 'Section 733(b)(1)' in body
          and 'a self-insured group health plan' in body and 'in excess of a predetermined level' in body
          and 'Section 514(b)' in body and 'preempt State laws insofar as' in body
          and 'risk of excess or unexpected health plan claims losses' in body, 'complete section')
    return body


def verify(p):
    body = section(p)
    r = p['recommit']
    clerk(r['clerk'], 348, '06:21', 'On Motion to Recommit', 'Failed')
    clerk(p['clerk'], 349, '06:27', 'On Passage', 'Passed')
    order = record(p['ordered'], 33)
    material = record(p['material'], 33)
    check('ordered to be engrossed' in order and order.endswith(
          'moves to recommit the bill H.R. 6703 to the Committee on Energy and Commerce.')
          and 'with instructions' not in order
          and material.startswith('The material previously referred to') and 'with instructions' in material
          and 'Section 36B(c)(1)(E)' in material
          and 'further proceedings on this question will be postponed' in record(p['delay'], 33),
          'separate printed material')
    motion = record(r['question'], 62)
    check('motion to recommit on the bill (H.R. 6703)' in motion and motion.endswith('[Roll No. 348]')
          and record(r['result'], 63) == 'So the motion to recommit was rejected.', 'recommit')
    question = record(p['question'], 63)
    check('question is on the passage of the bill.' in question and question.endswith('[Roll No. 349]')
          and record(p['result'], 63) == 'So the bill was passed.', 'package passage')
    later = p['later']
    check(later['clerk']['url'] == 'https://clerk.house.gov/Votes/202611'
          and later['clerk']['header'][0] == '# Roll Call 11 | Bill Number: H. R. 1834'
          and later['clerk']['header'][2:] == ['Vote Question: On Passage', 'Status: Passed']
          and later['url'].endswith('/BILLS-119hr1834eh/xhtml/BILLS-119hr1834eh.html')
          and later['stamp'] == 'Passed the House of Representatives January 8, 2026.'
          and 'section 36B(b)(3)(A)' in later['section'] and 'section 36B(c)(1)' in later['section']
          and 'before January 1, 2029' in later['section'], 'separate later bill')
    check(p == packet(), 'extract drift')
    return Decision('Health', 'group health plan insurance', '2025349', '119hr6703', '2025-12-17',
                    'passage', 'On Passage', 'EH', 'Passed', p['clerk']['url'], p['result']['url'],
                    p['eh']['url'], '§102(a)–(b), ERISA §§733(b)(1) and 514(b)', body,
                    'Package passage. The exclusion applies to specified stop-loss policies. State-law preemption is qualified.',
                    p['floor']['url'])


def audit():
    rows = catalog()
    a, b = rows['2025151'], verify(packet())
    check((a.digest(), b.digest()) == REVIEW and 'Section 392A' in a.wording, 'renew review')
    rows[b.roll] = b
    review = {tuple(sorted(REVIEW)): 'same topic, separate proposals and episodes'}
    return dict(rolls=[a.roll, b.roll], relationship=pair(a, b, rows, review),
                unit='House bill passage', separate_section_vote=False,
                common_mechanism_established=False, member_pattern=None, initiative=None)


if __name__ == '__main__':
    print(json.dumps(audit(), sort_keys=True))
