"""At-offer comparisons. Do not derive a later bill or legal effect."""
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'parts'))
import resolve as parts
from audit import inventory, sha256
from triage import pinned, require

DIGEST = '94435b83a8ed53ce53595d33843e879f759a11ab14fd01612746afb2a55aa32c'


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def disjoint(pages, ranges, low, high):
    return not any(low <= p <= high for p in pages) and all(
        a <= b and (b < low or a > high) for a, b in ranges)


def check_sequence(f, extracts=None):
    events = f['events']
    require([e['order'] for e in events] == [0, 1, 2, 3], 'FAA sequence')
    if extracts is not None:
        require([inventory(x) for x in extracts] == [e['scan'] for e in events], 'FAA extracts')
    seen = {1}
    for e in events:
        i, scan = e['order'], e['scan']
        require(e['result'].endswith('The en bloc amendments were agreed to.' if i
                                     else 'The amendment was agreed to.'), 'prior disposition')
        if i:
            numbers = e['designation'].split('amendment Nos. ')[1].split(' printed')[0]
            ids = list(map(int, re.findall(r'\d+', numbers)))
            require(f'en bloc No. {i}' in e['designation'] and ids == scan['headings']
                    and len(ids) == len(set(ids)) and not seen.intersection(ids), 'package sequence')
            seen.update(ids)
        else:
            require('AMENDMENT NO. 1 OFFERED' in e['designation'], 'first offer')
        require(not scan['references'] and disjoint(scan['pages'], scan['ranges'], 518, 520),
                'target touched')
    require(len(seen) == 56 and 10 not in seen and 'Page 521, line 2' in f['page521']
            and 'Subtitle B' in f['neighbor'] and 'At the end of subtitle A of title V' in f['append'],
            'boundary')


def faa(f, source, pin, extracts=None):
    check_sequence(f, extracts)
    section = source['reference']['text']
    require(pin['parent'] == '118hr3935' and 'Print 118–11, shall be considered as adopted' in source['base']
            and f['start'].startswith('10 SEC. 546.') and '10 SEC. 547.' in f['end']
            and 'CPRT-118HPRT52887.pdf#page=518' in f['print']
            and 'up to 150 additional hours' in section and 'up to 150 additional hours' in f['start']
            and 'restricted privileges' in section and 'approved training' in section
            and 'six-degrees of freedom' in section and '100 hours' in section
            and pin['offer']['text'] == 'Strike section 546 (and redesignate the subsequent section accordingly).',
            'FAA version')
    return dict(operation='delete', version='118-11', source=f['print'],
                locator='Section 546, pp. 518–520', wording=section,
                stageSource=source['baseSource'], preceding=f['orderSource'])


def nunn(n, source, pin):
    pages = list(map(int, re.findall(r'Page (\d+)', n['partD'])))
    require(pin['parent'] == '118hr8038' and 'Part D' in source['base'] and 'part E' in source['instruction']
            and pages == [26, 26, 28, 39, 41, 57, 90, 143, 168, 180, 180, 182, 183] and disjoint(pages, [], 171, 177)
            and '17 SEC. 3.' in n['start'] and '4 SEC. 4.' in n['end']
            and 'DIVISION N' in n['division'] and n['section'].startswith('SEC. 3.')
            and n['next'].startswith('SEC. 4.') and '180 days' in n['section']
            and 'every 2 years thereafter, the President' in n['section']
            and 'EXEMPTIONS' in n['section'] and 'WAIVER' in n['section'], 'Division N version')
    require('No. 1 printed in part E' in n['prior'] and 'At the end of division C' in n['prior']
            and 'division n' not in n['prior'].lower() and n['disposition'].endswith('was agreed to.')
            and 'NO. 2 OFFERED' in n['nextOffer'] and 'Committee rose' in n['after'], 'prior offer')
    require(pin['offer']['text'].startswith('At the appropriate place in section 3 of division N, insert')
            and all(x in pin['offer']['text'] for x in ('30 days', 'Secretary of the Treasury',
                    'briefing', 'more than $5,000,000', 'blocked by the United States', 'licenses')),
            'insertion')
    return dict(operation='insert', version='118-466-D', source=n['source'],
                locator='Division N, section 3, H2583–84', wording=n['section'],
                stageSource=source['baseSource'], preceding=n['priorSource'])


EXCEPTION = 'b5901b9d3ac3c4f8a77a1eddc497d52af5c97bee5f9c7abc34a46df68930f5a1'


def exception(g, source, pin):
    require(pin['action'] == 'house:118:1:260' and pin['parent'] == '118hr277'
            and pin['printed'] == '11' and pin['part'] == 'A' and pin['report'] == '118-108'
            and pin['decision']['result'] == 'rejected' and pin['decision']['stage'] == 'recorded'
            and g['clerk'] == source['clerk'] and g['header'][:5] == source['header']
            and g['header'][5:] == ['Aye: 213', 'No: 221', 'present: 0', 'not voting: 5']
            and 'ayes 213, noes 221, not voting 5' in source['tally'], 'rejected roll')
    require('RULES COMMITTEE PRINT 118–6 TEXT OF H.R. 277' in g['title']
            and 'Print 118–6 shall be considered as adopted' in g['base']
            and 'part A of House Report 118–108' in g['order']
            and '§ 801. Congressional review' in g['section']
            and '21 a joint resolution of approval described in section 802 or' in g['lines4']
            and '23 resolution of approval described in section 802' in g['lines4']
            and '10 ‘‘(b)(1) A major rule shall not take effect' in g['lines5']
            and '21 not take effect.' in g['lines5'], 'numbered base')
    require([e['number'] for e in g['events']] == list(range(1, 11)), 'preceding order')
    for e in g['events']:
        i = e['number']
        end = 'will be postponed.' if i in (4, 9, 10) else 'The amendment was agreed to.'
        require(e['designation'].startswith(f'AMENDMENT NO. {i} OFFERED')
                and e['disposition'].endswith(end), 'prior disposition')
        # The one earlier page 4 insertion follows line 7, outside (a)(3).
        pages = re.findall(r'\bPage (\d+)', e['text'])
        require('5' not in pages and ('4' not in pages or
                (i == 6 and pages == ['4'] and e['text'].startswith('Page 4, insert after line 7 '))),
                'overlapping instruction')
    require('§ 808.' in g['events'][7]['text'] and source['designation'].startswith(g['next'])
            and 'failure to vote' in source['offer'] and 'failed to vote on passage' in source['offer']
            and source['offer'] == source['printed'] == pin['offer']['text']
            and 'insert after line 21' in source['offer'] and '70 session days or legislative days' in source['offer']
            and 'not pass a joint resolution' in source['digest'], 'offer versus digest')
    require('shall be deemed not to be approved and such rule shall not take effect' in g['wording']
            and 'one 90-calendar-day period' in g['wording'] and '‘‘(b)(1)' in g['wording'],
            'retain deadline and temporary exception')
    return dict(operation='exception', version='118-6', source=g['print'],
                locator='Proposed § 801, pp. 4–5', wording=g['wording'],
                stageSource=g['source'], preceding=g['orderSource'])


def build(directory, extracts=None):
    require(parts.run(directory)['matched'] == 49, 'prior coverage')
    cross = parts.crosswalk
    old, _, rows, proof = cross.load(directory)
    row = next(r for r in rows if r['roll'] == '2023341')
    f, holds = cross.resolve(row, proof['2023341'], old['packages'])
    require(holds and f['decision']['result'] == 'agreed to', 'FAA tally remains held')
    _, rows, records = parts.load(directory)
    row = next(r for r in rows if r['roll'] == '2024144')
    _, n = parts.resolve(row, records['2024144'])
    require(n and n['decision']['result'] == 'agreed to', 'Nunn decision')
    e = json.loads(pinned(HERE/'evidence.json', DIGEST))
    changes = [faa(e['faa'], proof['2023341'], f, extracts), nunn(e['nunn'], records['2024144'], n)]
    _, rows, packets = cross.previous.load(directory)
    row = next(r for r in rows if r['roll'] == '2023260')
    g = cross.previous.verify(row, packets['2023260'])
    e['green'] = json.loads(pinned(HERE/'exception.json', EXCEPTION))
    changes.append(exception(e['green'], packets['2023260'], g))
    return [dict(action=p['action'], parent=p['parent'], at=p['offer']['date'], stage='before-offer',
                 chronology=fingerprint(e[k]), offer=p['offer'], decision=p['decision'], **change)
            for k, p, change in zip(['faa','nunn','green'], [f,n,g], changes, strict=True)]


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('directory', type=Path)
    parser.add_argument('--extracts', type=Path)
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    data = build(args.directory, json.loads(args.extracts.read_text()) if args.extracts else None)
    out = """// Generated by checkpoints/changes/compile_change.py after verified stage replay.
function freeze(value) {
  if (value && typeof value === "object") {
    Object.values(value).forEach(freeze);
    Object.freeze(value);
  }
  return value;
}
export default freeze(""" + json.dumps(data, indent=2) + ');\n'
    path = HERE.parents[1]/'frontend/lib/offerChanges.mjs'
    if args.write:
        path.write_text(out)
    require(path.read_text() == out, 'projection drift')
    print(fingerprint(data))
