"""House question corroboration and PHSA 392A(e) stage comparison.

Run python -B -m unittest test_suspension test_renewal and python -B renewal.py.
Digest pins selected extracts only. HTML whitespace is joined across lines.
The numbered 2023 suspension print p.4 lines 18–23 and 2025 Rules Committee
Print 119–4 p.5 lines 1–6 must each match their own House-engrossed §103(c).
Compare the latter with 139 Stat. 671 separately. An authorization is not
evidence of an appropriation or disbursement. No member fields are needed.
"""
import json
from area_audit import check, lines, read
import suspension as s


def packet():
    return read('renewal.json', 'eaa3c3ba6449d820817fceda39dea53af7a0fdcb0dbfd16f5d77c8cc69dbb0c7')


def corroborate(clerk, receipt):
    check(receipt['roll'] == '2023715' and receipt['stage'] == '118hr4531eh'
          and receipt['date'] == '2023-12-12' and receipt['result'] == 'Passed'
          and receipt['question'] == 'Suspend rules and pass as amended', 'Record identity')
    check(clerk['url'] == 'https://clerk.house.gov/Votes/' + receipt['roll'] and clerk['header'] == [
        '# Roll Call 715 | Bill Number: H. R. 4531',
        'Dec 12, 2023, 02:29 PM | 118th Congress, 1st Session',
        'Vote Question: On Motion to Suspend the Rules and Pass, as Amended',
        'Status: ' + receipt['result']], 'Clerk identity')
    return clerk['url']


def compare(p):
    early = s.read('suspension.json', s.PACKET)
    url = corroborate(p['clerk'], s.audit(early))
    later = s.health.packet()
    receipt = s.health.compare(later)
    eh, law = p['later'], p['law']
    check(receipt['roll'] == '2025151' and receipt['stage'] == '119hr2483eh'
          and eh['url'] == later['eh']['url'] and eh['heading'] == later['eh']['section']
          and early['engrossed']['section'].startswith(eh['heading'] + ' (a)')
          and p['earlier']['url'] == early['engrossed']['url'], 'bill and section')
    title = 'for Patients and Communities Reauthorization Act'
    check(p['earlier']['short_title'].endswith("Support " + title + "''.")
          and eh['short_title'].endswith("SUPPORT " + title + " of 2025''."), 'short titles')
    printed = p['print']
    check(printed['url'] == later['print']['url'] and len(printed['page5']) == 6, 'print')
    body = lines(printed['page5'], 1).replace('AUTHORIZATION OF APPROPRIATIONS.—',
        'Authorization of Appropriations.--').replace('280b–1', '280b-1')
    check(body == eh['authorization'], 'later print')
    old = '(c) ' + early['engrossed']['section'].split(' (c) ', 1)[1]
    check('Section 392A(e)' in old and '$505,579,000 for each of fiscal years 2024 through 2028' in old
          and old.replace('2024 through 2028', '2026 through 2030') == body, 'authorization window')
    check(law['url'] == 'https://www.govinfo.gov/content/pkg/PLAW-119publ44/html/PLAW-119publ44.htm'
          and law['version'] == '[119th Congress Public Law 44]'
          and law['bill'] == 'NOTE: Dec. 1, 2025 -  [H.R. 2483]'
          and law['page'] == '[[Page 139 STAT. 671]]' and law['heading'] == eh['heading']
          and law['authorization'] == body.replace('(c) ', '(c) <<NOTE: Time periods.>>  ')
          .replace('--Section', '-- Section'), 'law and parent bill')
    return {'clerk': url, 'locator': '§103(c), PHSA §392A(e)', 'annual_authorization_usd': 505579000,
            'fiscal_years_inclusive': {'118hr4531eh': [2024, 2028], '119hr2483eh': [2026, 2030],
                                       '119publ44': [2026, 2030]}}


if __name__ == '__main__':
    print(json.dumps(compare(packet()), sort_keys=True))
