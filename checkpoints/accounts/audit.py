"""Offline FY2026 audit. The unpaginated RH clauses cannot certify printed lines."""
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SCOPE = ('2025231', '2025232', '2025233', '2025234')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(name, digest):
    data = (HERE / name).read_bytes()
    require(sha256(data).hexdigest() == digest, name)
    return data


def inputs():
    packet = json.loads(read('passages.json',
        '671d19ddf54f15a5c03872dd47c48af69c18e53b190d80e5e78e6657249b3232'))
    actions = read('../eight/actions.ndjson',
        'c3b1a2bdf07c4a54b7af0188bf48c47f1006033e87417a29a62f89fc4faaa64c')
    proof = json.loads(read('../eight/proof.json',
        'b0ba7a35fe4709be3642d546d5481165eb79a475517b7b01c34fda4225711235'))
    return packet, {r['roll']: r for r in map(json.loads, actions.splitlines())}, proof


def instruction(page_line, direction, dollars, opening, closing):
    page, line = page_line
    return (f'Page {page}, line {line}, after the dollar amount, insert '
            f'{opening}({direction} by ${dollars:,}){closing}.')


def audit(packet, actions, proof):
    require(packet['reported'] == 'https://www.govinfo.gov/content/pkg/BILLS-119hr4553rh/html/BILLS-119hr4553rh.htm'
            and packet['identity'].startswith('[H.R. 4553 Reported in House (RH)]')
            and '[Report No. 119-213]' in packet['identity']
            and 'fiscal year ending September 30, 2026' in packet['identity'], 'bill version')
    require(packet['destination'] == 'spending reduction account Sec. 512. $0.', 'destination')
    rows = []
    for i, roll in enumerate(SCOPE):
        r, p, e = actions[roll], proof[roll], packet['entries'][i]
        require(r['measure'] == '119hr4553' and r['roll'] == p['roll'] == roll
                and r['printed'] == p['printed'] == str(27+i)
                and r['report'] == p['report'] == '119-232'
                and r['recorded_date'] == r['offer_date'] == '2025-09-03'
                and r['recorded_result'] == p['result'] == 'rejected'
                and r['report_to_offer'] == p['report_to_offer'] == 'exact', 'action')
        require(e['summary'].startswith(r['printed'] + '. ')
                and e['summary'].endswith('to the SRA.'), 'report number or offset')
        heading = e['heading']
        if i == 0:
            require('Title 17 loan program' in e['summary']
                    and heading == 'Title 17 Innovative Technology Loan Guarantee Program'
                    and 'necessary administrative expenses of the ' + heading in e['clause'], 'Title 17')
        else:
            require('for the ' + heading + ' and transfers' in e['summary']
                    and e['clause'].startswith('For expenses necessary for the ' + heading + ' '), 'account')
        amounts = re.findall(r'\$([\d,]*\d)', e['clause'])
        require(len(amounts) == 1, 'ambiguous clause')
        legs = [(p['reduce_at'], 'reduced'), (p['increase_at'], 'increased')]
        # Construct each publication independently. Do not strip quotation marks.
        def body(left, right):
            return ' '.join(instruction(loc, verb, p['dollars'], left, right) for loc, verb in legs)
        require(body('“', '”') == e['amendment'], 'House report instructions')
        require(sha256(body(chr(96)*2, "''").encode()).hexdigest()
                == p['offered_sha256'] == p['printed_sha256'], 'Record instructions')
        rows.append(dict(roll=roll, printed=r['printed'], fiscal_year=2026, reported_heading=heading,
                         reported_clause_dollars=int(amounts[0].replace(',', '')),
                         reduction_at=p['reduce_at'], proposed_reduction=p['dollars'],
                         increase_at=p['increase_at'], proposed_sra_increase=p['dollars'],
                         report_target='SRA', reported_destination='Spending reduction account, Sec. 512',
                         disposition=r['recorded_result'], operative_line_match='held_no_numbered_print',
                         reader_context=False))
    return rows


if __name__ == '__main__':
    print(json.dumps(audit(*inputs()), indent=2))
