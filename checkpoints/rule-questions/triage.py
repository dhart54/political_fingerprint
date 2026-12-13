"""Replay official question links, never ballot or formal role fields."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
PRIOR = {
    'hr1/questions': 'f0368b6e2a6b96aa4ce93d136bbcd21a6d267cfb42bf90e32b72325bd7e95ca5',
    'eight/actions': 'c3b1a2bdf07c4a54b7af0188bf48c47f1006033e87417a29a62f89fc4faaa64c',
    'record-questions/questions': 'cbddd19d2d701d474074077bea92552a4581c1f92b431434498287e9478764d6',
    'paired-questions/questions': 'c3cd613dcb4a47e92e09785ee903d1a2ac5e2259e165b040eb929d5cc648e575',
    'hr7567-offers/questions': '12c0bf4161315c3709bda61ddebeeb28c716e7a7ddbafb2a2a71bd89c17ebbff',
}
QUEUE = '0421ed1dd84b43a0f7e4899072d896074ca2e78c8159c5e7f92fac1091890a81'
CLERK = 'd45908f0bd93782e736cbd082ccb95958815d8cf39d8e533c88a580f526e3829'
PROOF = '2d4c33509411a39b45f380ed5e0bc066ca92b46c721592ffccf3a2b40c8e0e43'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def pinned(path, digest):
    data = path.read_bytes()
    require(sha256(data).hexdigest() == digest, 'digest ' + path.name)
    return data


def bind(r, c):
    key, measure = r['roll'], r['measure']
    year, number = key[:4], key[4:]
    require(c['roll_key'] == measure[:3] + '-' + r['session'] + ':' + number
            and measure == measure[:3] + c['official_xml_measure'].replace(' ', '').lower()
            and c['official_question'] == r['question']
            and c['amendment_num_raw'] == r['clerk_order']
            and c['amendment_author'] == r['descriptor'], 'question identity')
    require(c['page'] == 'https://clerk.house.gov/Votes/' + key
            and c['url'] == r['xml'] == f'https://clerk.house.gov/evs/{year}/roll{int(number):03d}.xml'
            and c['xml_sha256'] == r['xml_sha'], 'source identity')


def family(r):
    flags = set(r['flags'])
    if 'hres' in r['measure']:
        return 'resolution amendment'
    if 'en-bloc' in flags:
        return 'en bloc'
    if flags & {'substitute', 'modified'}:
        return 'changed text'
    if 'roll-conflict' in flags:
        return 'multiple or missing roll links'
    if flags & {'printed-conflict', 'sequence-conflict', 'missing-printed-key'}:
        return 'printed identity'
    if 'missing-text-page' in flags:
        return 'offer location'
    require(flags & {'sponsor-check', 'presenter-check'}, 'unclassified')
    return 'presentation'


def baseline(directory):
    data = pinned(directory/'out/next.ndjson', QUEUE)
    headers = json.loads(pinned(directory/'clerk.json', CLERK))
    rows = [r for r in map(json.loads, data.splitlines()) if r['route'] == 'reconcile']
    by_roll = {r['roll']: r for r in rows}
    require(len(rows) == len(by_roll) == 55, 'partition')
    for key, row in by_roll.items():
        bind(row, headers[key])
    prior = Counter()
    for name, digest in PRIOR.items():
        for x in map(json.loads, pinned(HERE.parent/(name + '.ndjson'), digest).splitlines()):
            frozen = x.get('frozen', x)
            key = frozen['roll']
            r = by_roll[key]
            require(frozen.get('amendment', frozen.get('amendment_inherited',
                    frozen.get('amendment_id_inherited'))) == r['amendment']
                    and frozen['question'] == r['question'], 'prior action')
            prior[key] += 1
    require(len(prior) == 33 and prior - Counter(prior.keys()) == Counter({'2025247': 1}), 'overlap')
    return by_roll, prior


def normalize(text):
    return ' '.join(text.split()).replace('’', "'")


def verify(r, p):
    require((r['roll'], r['measure'], r['question'], r['descriptor'], r['offered'], r['recorded'], r['page'])
            == ('2023206', '118hres383', 'On Agreeing to the Amendment', 'Roy of Texas Amendment',
                '2023-05-10', '2023-05-10', 'H2192'), 'wrong action')
    for c, (num, time, question) in zip(p['clerk'], [
        (205, '05:50', 'On Ordering the Previous Question'),
        (206, '05:59', r['question']),
        (207, '06:17', 'On Agreeing to the Resolution'),
        (209, '04:19', 'On Passage'),
    ], strict=True):
        measure, day = ('H. R. 2', 11) if num == 209 else ('H. Res. 383', 10)
        header = [f'# Roll Call {num} | Bill Number: {measure}',
                  f'May {day}, 2023, {time} PM | 118th Congress, 1st Session', 'Vote Question: ' + question]
        if num == 206:
            header.append('Amendment Author: ' + r['descriptor'])
        header.append('Status: Agreed to' if num == 206 else 'Status: Passed')
        require(c['url'] == f'https://clerk.house.gov/Votes/2023{num}' and c['header'] == header, 'Clerk stage')
    rec, digest = p['record'], p['digest']
    base = 'https://www.govinfo.gov/content/pkg/'
    day = 'CREC-2023-05-10'
    require(rec['url'] == f'{base}{day}/pdf/{day}-pt1-PgH2183-7.pdf'
            and digest['url'] == f'{base}{day}/html/{day}-pt1-PgD435.htm', 'Record URLs')
    require('question is on the amendment offered by the gentleman from Texas (Mr. ROY).' in rec['H2193']
            and 'A recorded vote was ordered.' in rec['H2193'] and rec['H2193'].endswith('[Roll No. 206]')
            and rec['H2194'] == 'So the amendment was agreed to.'
            and 'question is on the resolution, as amended.' in rec['resumed']
            and rec['resumed'].endswith('[Roll No. 207]'), 'Record stages')
    require(digest['D436'].startswith('H. Res. 383, as amended,')
            and 'Roll No. 207, after agreeing to the Roy amendment by a recorded vote of 236 ayes to 190 noes, Roll No. 206, after the previous question was ordered' in digest['D436']
            and digest['D436'].endswith('Roll No. 205.'), 'procedural bridge')
    rh, eh, bill = p['reported'], p['adopted'], p['engrossed']
    for doc, package in [(rh, '118hres383rh'), (eh, '118hres383eh'), (bill, '118hr2eh')]:
        require(doc['url'] == f'{base}BILLS-{package}/html/BILLS-{package}.htm', 'wrong version')
    one = normalize(eh['section1']).removeprefix('Resolved, ')
    three = normalize(eh['section3']).replace(chr(96)*2 + 'Amend section', 'Amend section').removesuffix("''.")
    require('The bill shall be considered as read.' in rh['section1']
            and 'section 3' not in rh['section1'] and 'bill (H.R. 2)' in one
            and 'The amendment specified in section 3 of this resolution shall be considered as adopted.' in one,
            'deemed adoption')
    lead = 'Strike the first section after the resolving clause and insert the following: '
    require(rec['H2192'].startswith('AMENDMENT OFFERED BY MR. ROY ') and
            normalize(rec['H2192']).endswith(lead + '‘‘' + one + "'' Add at the end the following: ‘‘" + three),
            'offered text')
    require(three.endswith('Amend section 123 of division A to read as follows: ' + bill['A123']
            + ' In title VIII of division B, redesignate section 815 as section 816.'
            + ' In title VIII of division B, insert after section 814 the following: ' + bill['B815'])
            and 'Congress shall commission a report' in bill['A123']
            and 'whether there should be a designation' in bill['A123']
            and 'It is the sense of Congress' in bill['B815']
            and bill['next'] == 'SEC. 816. REPEALING REGULATIONS.'
            and bill['stamp'] == 'Passed the House of Representatives May 11, 2023.', 'bill scope')
    return r['roll']


def replay(directory):
    rows, prior = baseline(directory)
    key = verify(rows['2023206'], json.loads(pinned(HERE/'roy.json', PROOF)))
    require(key not in prior, 'already counted')
    pending = {k: family(r) for k, r in rows.items() if k not in prior and k != key}
    require(len(prior) + 1 + len(pending) == len(rows), 'coverage')
    return dict(frozen=len(rows), previous=len(prior), new_question=key, unresolved=len(pending),
                remaining=dict(Counter(pending.values())), pending=pending,
                stage='amendment to resolution', resolution_adoption='2023207', bill_passage='2023209',
                inherited=rows[key]['amendment'], flags_preserved=rows[key]['flags'], formal_role=None)


if __name__ == '__main__':
    print(json.dumps(replay(Path(sys.argv[1])), sort_keys=True))
