"""Generate only clause references and bounded official extracts. No fragment URLs."""
import json
from pathlib import Path
import sys

import house_passage as house
import passage

TARGET = Path(__file__).resolve().parents[2] / 'frontend/lib/passageExcerpts.mjs'


def entries():
    packets = house.load()
    for key in house.CASES:
        house.verify(key, packets[key])
    base, later = passage.load()
    passage.passage(base, later)
    eh = house.health.packet()['eh']
    senate = base['senate']

    def pin(roll, measure, date, version, source, section, *paragraphs):
        return dict(action='house:119:1:' + str(roll), roll=roll, measure=measure,
                    date=date, version=version, source=source, section=section, paragraphs=paragraphs)

    edu = packets['83']['eh']
    justice = packets['33']['eh']
    return [
        pin(83, 'hr1048', '2025-03-27', 'EH', edu['url'], '§2(a) · proposed §117(a)(1)', edu['body']),
        pin(151, 'hr2483', '2025-06-04', 'EH', eh['url'], '§103(a)(1)(B) · change to §392A(a)(2)(D)',
            eh['instruction']),
        pin(33, 'hr27', '2025-02-06', 'EH', justice['url'], '§2 · Schedule I, proposed (e)(1)',
            justice['body']),
        pin(23, 's5', '2025-01-22', 'ES', senate['url'], '§2 · conditions (1)(E) and detainer (3)',
            senate['trigger'], senate['detainer']),
        pin(23, 's5', '2025-01-22', 'ES', base['floor']['url'], '§2 · pp. 2–3',
            '\n'.join(base['floor']['page2']), '\n'.join(base['floor']['page3'])),
    ]


def justice_limits(pin, doc):
    # Use only the 119th House text. The 118th bill has identical §2 wording.
    from material import provision, packet
    house.check(doc == packet()['late'], 'Justice source drift')
    body = provision(doc, 119, 27, 'February 6, 2025', 5)
    house.check(pin['action'] == 'house:119:1:33' and pin['measure'] == 'hr27'
                and pin['version'] == 'EH' and pin['date'] == '2025-02-06'
                and pin['source'] == doc['url'] and len(pin['paragraphs']) == 1
                and body.startswith(pin['paragraphs'][0] + ' ``(2)'), 'passage scope')
    exceptions = body.index('``(3) A substance')
    listing = body.index('``(4)(A) The Attorney General', exceptions)
    return dict(pin, section='House text · §2 (e)(1), (3)–(4) and §7(a)',
                paragraphs=(*pin['paragraphs'], body[exceptions:listing].rstrip(), body[listing:], doc['timing']))


def health_limits(pin, proof):
    import renewal
    comparison = renewal.compare(proof)
    eh = proof['later']
    house.check(pin['action'] == 'house:119:1:151' and pin['measure'] == 'hr2483'
                and pin['version'] == 'EH' and pin['date'] == '2025-06-04'
                and pin['source'] == eh['url'] and proof == renewal.packet()
                and pin['paragraphs'] == (house.health.packet()['eh']['instruction'],), 'health scope')
    amount = comparison['annual_authorization_usd']
    start, end = comparison['fiscal_years_inclusive']['119hr2483eh']
    house.check(f"inserting ``${amount:,} for each of fiscal years {start} through {end}''."
                in eh['authorization'], 'annual amount and period')
    return dict(pin, section='House text · §103(a)(1)(B) and §103(c)',
                paragraphs=(*pin['paragraphs'], eh['authorization']),
                authorization=f'For overdose prevention, §103(c) would authorize ${amount:,} each fiscal '
                f'year from {start} through {end}. This clause alone does not show whether Congress '
                'appropriated funds, agencies spent them or people received services.')


def later_events(pin):
    """Each event has its own date and citation. Never compute a deadline from another event."""
    import oversight
    import renewal
    if pin['action'] == 'house:119:1:151':
        proof = renewal.packet()
        house.check(pin['date'] == '2025-06-04' and pin['version'] == 'EH'
                    and pin['measure'] == 'hr2483' and pin['source'] == proof['later']['url'] and
                    proof['law']['bill'] == 'NOTE: Dec. 1, 2025 -  [H.R. 2483]', 'health enactment')
        return [dict(stage='enactment', date='2025-12-01', url=proof['law']['url'],
                     label='Public Law 119-44', detail='Section 103(c) kept that annual authorization for FY2026–30.')]
    if pin['action'] == 'house:118:2:220':
        a = oversight.inspection_packet()['agency']
        vote = oversight.verify(oversight.packet())
        house.check(pin['source'] == vote.source and pin['date'] == vote.day
                    and pin['version'] == vote.stage and pin['question'] == vote.question
                    and pin['measure'] == 'hr3019'
                    and pin['law'] == oversight.packet()['law']['url']
                    and pin['report'] == a['url'] and pin['release'] == a['announcement'], 'oversight sources')
        return [
            dict(stage='enactment', date='2024-07-25', url=pin['law'], label='Public Law 118-71',
                 detail='The act takes effect 90 days after specific funding becomes available to DOJ and its '
                        'inspector general. The effective date is unverified.'),
            dict(stage='visit', date='2025-06-02', through='2025-06-05', url=pin['report'],
                 agency='DOJ OIG', facility='USP Canaan', label='On-site inspection',
                 detail='DOJ’s inspector general inspected USP Canaan. The statutory completion date is unverified.'),
            dict(stage='release', date='2026-05-21', url=pin['release'], agency='DOJ OIG',
                 facility='USP Canaan', label='Report release',
                 detail='DOJ announced the Canaan report. This date cannot establish deadline compliance.'),
        ]
    return []


def reader_entries():
    import oversight
    # Preserve the narrower, separately frozen independence comparisons.
    import material
    import renewal
    result = entries()
    for index, pin in enumerate(result):
        if pin['roll'] == 33:
            result[index] = justice_limits(pin, material.packet()['late'])
        elif pin['roll'] == 151:
            result[index] = health_limits(pin, renewal.packet())
    result.append(oversight.inspection(oversight.inspection_packet()))
    for pin in result:
        events = later_events(pin)
        if events:
            pin['events'] = events
    return result


if __name__ == '__main__':
    body = json.dumps(reader_entries(), ensure_ascii=False, indent=2)
    source = ('// Generated by checkpoints/area-audit/locators.py from verified excerpts.\n'
              'export default Object.freeze(' + body + '.map(pin => {\n'
              '  if (pin.events) { pin.events.forEach(Object.freeze); Object.freeze(pin.events); }\n'
              '  Object.freeze(pin.paragraphs);\n  return Object.freeze(pin);\n}));\n')
    if sys.argv[1:] == ['--write']:
        TARGET.write_text(source)
    house.check(source == TARGET.read_text(), 'locator drift')
    print('Verified 5 actions, 6 whole-document references, no remote fragments.')
