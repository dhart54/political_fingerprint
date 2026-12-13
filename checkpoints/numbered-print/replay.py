"""Fixed, mark-free H.R. 4665 RH calibration from three existing Part D receipts."""
from hashlib import sha256
import json
from pathlib import Path
import re
from numbered import Sheets, Print, require

HERE = Path(__file__).resolve().parent
SPEC = Print(118, 4665, 'RH', 2024, 146)
SCOPE = {'463': '10', '464': '13', '465': '15'}
# These locations and expected base amounts are independent of the proposed deltas.
TARGETS = {
    (22, 8): (2908000, ((22, 3), ('COMMISSION ON SECURITY AND COOPERATION IN',
                'EUROPE', 'SALARIES AND EXPENSES'), (22, 11), 'CONGRESSIONAL-EXECUTIVE COMMISSION ON THE')),
    (24, 8): (1214808000, ((24, 2), ('UNITED STATES AGENCY FOR INTERNATIONAL',
                'DEVELOPMENT', 'FUNDS APPROPRIATED TO THE PRESIDENT', 'OPERATING EXPENSES'),
                (25, 16), 'CAPITAL INVESTMENT FUND')),
    (25, 21): (230599000, ((25, 16), ('CAPITAL INVESTMENT FUND',),
                (26, 3), 'OFFICE OF INSPECTOR GENERAL')),
    (296, 17): (0, ((296, 15), ('TITLE IX—ADDITIONAL GENERAL PROVISION',
                'SPENDING REDUCTION ACCOUNT'), (296, 18), 'This Act may be cited as the ‘‘Department of State,')),
}


def pinned(path, digest):
    data = (HERE / path).read_bytes()
    require(sha256(data).hexdigest() == digest, path)
    return data


def inputs():
    pages = pinned('sheets.json', '4afc859c348b0c6716e17ee8fc2aad17e0617f24cd0b568e5c8be24f10d478fb')
    accepted = pinned('../hr4665/accepted.ndjson',
                      '97e43e98fc548a587b60e4399fdcc2bf049121c6e6c78809f79c28b0cb1ade06')
    return json.loads(pages), {r['clerk']['roll']: r for r in map(json.loads, accepted.splitlines())}


def instructions(body):
    pattern = (r"Page (\d+), line (\d+), after the (first |second )?dollar amount, "
               r"insert " + chr(96)*2 + r"\((reduced|increased) by \$([\d,]+)\)''\.")
    matches = list(re.finditer(pattern, body))
    require(matches and ' '.join(m[0] for m in matches) == body, 'unparsed instruction')
    for match in matches:
        page, line, ordinal, verb, dollars = match.groups()
        yield ((int(page), int(line)), {None: None, 'first ': 1, 'second ': 2}[ordinal],
               int(dollars.replace(',', '')) * (-1 if verb == 'reduced' else 1))


def replay(packet, receipts):
    sheets = Sheets(SPEC, packet)
    require('part C' in packet['rule7'] and 'shall be considered as adopted' in packet['rule7'],
            'stage rule')
    changes = list(instructions(packet['partC']))
    rows = []
    for roll, number in SCOPE.items():
        r = receipts[roll]
        require(r['clerk']['measure'] == '118hr4665' and r['clerk']['roll'] == roll
                and r['printed']['part'] == 'D' and r['floor']['citation'] == 'part D of House Report 118-216'
                and r['floor']['number'] == r['printed']['number'] == number, 'identity')
        text = packet['partD'][number]
        require(sha256(text.encode()).hexdigest() == r['printed']['text_sha256']
                == r['floor']['text_sha256'], 'stage text')
        for loc, ordinal, delta in instructions(text):
            require(loc in TARGETS, 'unknown account')
            expected, span = TARGETS[loc]
            result = sheets.account(span, loc, ordinal)
            require(result['reported_dollars'] == expected, 'reported amount')
            prior = []
            for other, token, value in changes:
                if other == loc and sheets.account(span, loc, token)['ordinal'] == result['ordinal']:
                    prior.append(value)
            rows.append(dict(roll='2023'+roll, part_d=number, record=r['floor']['page'],
                             part_c_deltas=prior, proposed_delta=delta, **result))
    return dict(print_id='118hr4665rh', fiscal_year=SPEC.year, operative_balance=None,
                reader_change=False, legs=rows)


if __name__ == '__main__':
    print(json.dumps(replay(*inputs()), indent=2))
