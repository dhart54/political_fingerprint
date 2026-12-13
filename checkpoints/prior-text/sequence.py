"""Reconcile the observed morning sequence. Do not certify an operative balance."""
import base64
from hashlib import sha256
import io
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'numbered-print'))
import replay as numbered
from numbered import require

DAY = '2023-09-28'
BLOCK = [1, 2, 3, 4, 5, 6, 12, 19, 21, 24, 32, 33, 34, 35, 37, 52]
SCOPE = {438: 463, 439: 464, 440: 465}


def inputs():
    data = (HERE / 'floor.json').read_bytes()
    require(sha256(data).hexdigest() == '21864fc5038def911662482183210aa77a39dafb6e7030d181e0b11c2a81bc65', 'floor')
    archive = base64.b64decode((HERE.parent/'bootstrap/official-status-two-bills.zip.base64').read_bytes())
    require(sha256(archive).hexdigest() == '8de5db30eb29e083773f77a0505120e05f5adfc9e0277ff759deed94ff84d331', 'archive')
    xml = ZipFile(io.BytesIO(archive)).read('BILLSTATUS-118hr4665.xml')
    require(sha256(xml).hexdigest() == 'b3eebfcfed04598f67fddec497292d071c385cf385cf6bd338c20ad0a1eac02a', 'bill')
    return json.loads(data), ElementTree.fromstring(xml).find('bill'), *numbered.inputs()


def timeline(floor, bill, receipts):
    actions = {(a.findtext('actionDate'), a.findtext('actionTime')): a.findtext('text')
               for a in bill.findall('actions/item')}
    require(actions['2023-09-26', '20:16:47'] == 'Rule H. Res. 723 passed House.'
            and 'H. Res. 723' in actions[DAY, '09:05:01']
            and 'unfinished business' in actions[DAY, '14:47:44']
            and 'further consideration' in actions[DAY, '16:51:41'], 'sitting')
    events = []
    group = sorted(bill.findall('amendments/amendment'), key=lambda x: int(x.findtext('number')))
    require([int(a.findtext('number')) for a in group] == list(range(436, 486)), 'status inventory')
    require(len(floor['offers']) == 37, 'Record inventory')
    prior = '09:05:01'
    failures = []
    for i, a in enumerate(group):
        number = int(a.findtext('number'))
        times = {x.findtext('actionTime') for x in a.findall('actions/actions/item')
                 if x.findtext('actionCode') == '71000' and x.findtext('actionDate') == DAY
                 and x.findtext('actionTime')}
        require(len(times) == 1, 'offer time')
        start = times.pop()
        if i >= 38:
            require(start > '17:06:18', 'extra earlier offer')
            continue
        end = a.findtext('latestAction/actionTime')
        require(a.findtext('latestAction/actionDate') == DAY and prior < start < '14:47:44'
                and start < end, 'event ordering')
        description = a.findtext('description')
        disposition = a.findtext('latestAction/text')
        if i == 0:
            n, act, page = BLOCK, 'agreed', 'H4758'
            for label in [floor['bloc'], description]:
                require(list(map(int, re.findall(r'\d+', label.split('Nos. ')[1].split(' printed')[0]))) == BLOCK,
                        'en bloc membership')
            require(floor['blocResult'] == 'The en bloc amendments were agreed to.', 'en bloc decision')
        else:
            n, act, page = floor['offers'][i-1]
            require(description.startswith(f'An amendment numbered {n} printed in Part D of House Report 118-216'),
                    'printed identity')
        event = dict(id=number, part_d=n, offer=start, page=page, disposition=act)
        if act == 'postponed':
            require(end > '16:51:41' and 'recorded vote' in disposition, 'postponement')
            prior = start
            if end <= '17:06:18':
                roll = 462 if number == 437 else SCOPE[number]
                require('Failed by recorded vote' in disposition and f'(Roll no. {roll})' in disposition, 'result')
                failures.append((end, roll))
                if roll != 462:
                    r = receipts[str(roll)]
                    require(r['recorded']['result'] == 'rejected' and r['floor']['page'] == page
                            and r['amendment_inherited'] == f'118hamdt{number}', 'Record result')
        else:
            require((act == 'agreed' and 'Agreed to by voice vote' in disposition)
                    or (act == 'withdrawn' and 'was withdrawn' in disposition), 'decision')
            event['decision_time'] = end
            prior = end
        events.append(event)
    require([roll for _, roll in sorted(failures)] == [462, 463, 464, 465], 'recorded order')
    return events, sorted(failures)


def reconstruct(floor, bill, packet, receipts):
    events, failures = timeline(floor, bill, receipts)
    texts = {e['number']: e for e in floor['texts']}
    required = set(BLOCK) | {e['part_d'] for e in events[1:] if e['disposition'] == 'agreed'}
    require(len(texts) == len(floor['texts']) == 25 and set(texts) == required, 'missing adopted text')
    holds = sorted(n for n, t in texts.items() if t['record'] != t['report'])
    require(holds == [19, 37, 56, 59], 'unreviewed discrepancy')
    legs = numbered.replay(packet, receipts)['legs']
    require('part C of House Report 118-216' in floor['deemed'], 'adoption')
    detail = {}
    for leg in legs:
        page, line = leg['page_line']
        edits = [n for n, t in texts.items() if f'Page {page}, line {line}' in t['anchors']]
        require(edits == ([12] if page == 24 else []), 'unexpected same-line adoption')
        base = leg['reported_dollars']
        clause = f'${base:,}' + ''.join(
            f" ({'reduced' if d < 0 else 'increased'} by ${abs(d):,})" for d in leg['part_c_deltas'])
        require(clause in floor['read'][list(numbered.TARGETS).index((page, line))].replace('[[Page H4728]] ', ''),
                'as read')
        deltas = []
        if edits:
            op = texts[12]['instruction']
            require(sha256(op.encode()).hexdigest() == texts[12]['record']
                    and op.startswith('Page 24, line 8, after the first dollar amount, insert '), 'insertion')
            match = re.fullmatch(r".*insert " + chr(96)*2 +
                                 r"(\(increased by \$([0-9,]+)\) \(reduced by \$([0-9,]+)\))''\.", op)
            require(match is not None, 'paired insertion')
            deltas = [int(match[2].replace(',', '')), -int(match[3].replace(',', ''))]
            clause += ' ' + match[1]
        detail[str(page)] = dict(line=line, reported=base, deemed=leg['part_c_deltas'], bloc=deltas,
                                 reconstructed_token=clause, observed_subtotal=base+sum(leg['part_c_deltas']+deltas),
                                 operative_at_question=None)
    return dict(events=events, rejected_status_times=failures, distinct_tokens=detail,
                upstream_holds=holds, unresolved_roll_462_identity=True, later_print_used=False,
                complete_sequence_certified=False)


if __name__ == '__main__':
    print(json.dumps(reconstruct(*inputs()), indent=2))
