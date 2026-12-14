"""Bounded Justice extension using three existing official endpoints."""
from independence import Decision, HERE, catalog, check, pair, read, sha256

REVIEW = ('9cc041c492e65a567f1c493866068a6f619512f9f92795cc3e75ac202b74ebe2', '24468c00b39266981cd1056620d36d7f101eb2e1afbb6d8deeca2ce0ce2bb24c')


def packet():
    check(sha256((HERE/'justice-scope.md').read_bytes()).hexdigest() ==
          'd07d114cb74affb0036c85d46844451b0cde0697e78be8cefa1afaddbdec4ec7', 'selection')
    return read('hr3019.json', 'a4211594169062091e8bccbb9f2e01fc76917956bd2850dced9e3ba300a015f7')


def verify(p):
    c, eh, law = p['clerk'], p['eh'], p['law']
    question = 'On Motion to Suspend the Rules and Pass, as Amended'
    check(c['url'] == 'https://clerk.house.gov/Votes/2024220' and c['header'] == [
        '# Roll Call 220 | Bill Number: H. R. 3019', 'May 21, 2024, 07:05 PM | 118th Congress, 2nd Session',
        'Vote Question: ' + question, 'Federal Prison Oversight Act', 'Status: Passed'], 'question')
    check(eh['url'] == 'https://www.govinfo.gov/content/pkg/BILLS-118hr3019eh/html/BILLS-118hr3019eh.htm'
          and eh['version'] == '[H.R. 3019 Engrossed in House (EH)]'
          and eh['stamp'] == 'Passed the House of Representatives May 21, 2024.'
          and 'Section 413 of title 5' in eh['section'] and 'Department of Justice' in eh['inspector']
          and 'shall conduct periodic inspections of covered facilities' in eh['duty']
          and 'does not include' in eh['scope'] and 'may be announced or unannounced' in eh['notice'], 'House')
    check(law['url'] == 'https://www.govinfo.gov/content/pkg/PLAW-118publ71/html/PLAW-118publ71.htm'
          and law['version'] == 'Public Law 118-71' and '[H.R. 3019]' in law['bill']
          and 'May 21, considered and passed House.' in law['history']
          and 'Approved July 25, 2024.' in law['history'] and eh['section'].endswith(law['section']), 'law')
    fields = ['bureau', 'scope', 'inspector', 'duty', 'notice']
    for key in fields:
        check(eh[key].replace('post- incarceration', 'post-incarceration') == law[key], key)
    check(p == packet(), 'extract drift')
    return Decision('Justice/Public Safety', 'federal prison inspections', '2024220', '118hr3019',
                    '2024-05-21', 'suspension-passage', question, 'EH', 'Passed', c['url'], c['url'],
                    eh['url'], '§2(a), 5 USC §413(e)(1)(B),(C),(E) and (2)(A)(i),(iii)',
                    '\n'.join(eh[k] for k in fields).replace('post- incarceration', 'post-incarceration'),
                    'Post-incarceration residential re-entry centers are excluded. Inspections may be announced or unannounced.',
                    eh['url'])


def relationship():
    rows = catalog()
    a, b = rows['202533'], verify(packet())
    check((a.digest(), b.digest()) == REVIEW and 'schedule I' in a.wording, 'renew review')
    rows[b.roll] = b
    return pair(a, b, rows, {tuple(sorted(REVIEW)): 'same topic, separate proposals and episodes'})


if __name__ == '__main__':
    print('Justice/Public Safety 202533 and 2024220:', relationship())


def inspection_packet():
    return read('inspection.json', '5554dd1311376069a44d8059fbafa1344a67db58e92db09f14f096ac27df9917')


def inspection(p):
    import re
    original = packet()
    vote = verify(original)
    for key in ('schedule', 'risk', 'report', 'response', 'effective'):
        text = re.sub(r'<<NOTE: .*?>> |\[\[Page 138 STAT\. \d+\]\] ', '', p['law'][key])
        check(text == p['house'][key], key)
    h, a = p['house'], p['agency']
    check('Higher risk facilities shall receive more frequent inspections' in h['schedule']
          and '18 months after the date of enactment' in h['risk']
          and 'shall establish methodology and protocols' in h['risk']
          and '6 months after the completion' in h['report']
          and 'group of inspections' in h['report']
          and '60 days after the date on which the Inspector General issues' in h['response']
          and '90 days after the date on which appropriations are made available' in h['effective']
          and 'for the specific purpose' in h['effective'], 'deadline anchors')
    check('June 2, and Thursday, June 5, 2025' in a['visit']
          and 'Office of the Inspector General (OIG) conducted an unannounced' in a['visit']
          and 'Penitentiary (USP) Canaan' in a['visit'] and a['heading'].endswith('Penitentiary Canaan')
          and 'consistent with the Federal Prison Oversight Act' in a['basis']
          and a['report'] == 'Report No. 26-055 May 2026' and a['release'] == 'May 21, 2026'
          and p == inspection_packet(), 'agency and source binding')
    return dict(action='house:118:2:220', roll=220, measure='hr3019', date=vote.day,
                version=vote.stage, question=vote.question, source=vote.source,
                section='House text · §2(a)–(b), selected clauses',
                paragraphs=[original['eh'][key] for key in ('scope', 'duty')] +
                           [h[key] for key in ('schedule', 'report', 'response', 'effective')],
                law=original['law']['url'], report=a['url'], release=a['announcement'])
