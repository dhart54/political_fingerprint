"""Recover only public source contracts. No application of patches or snapshot parsing."""
from hashlib import sha256
from pathlib import Path
import json
import re
import subprocess

HERE = Path(__file__).resolve().parent
F, M = 'F000477', 'M001184'
E, H, J, I = 'Education', 'Health', 'Justice/Public Safety', 'Immigration'


def check(ok, why):
    if not ok:
        raise ValueError(why)


def read(name, digest):
    data = (HERE/name).read_bytes()
    check(sha256(data).hexdigest() == digest, name)
    return json.loads(data)


def source_lines(name, pattern):
    # Select declarations from source code only. Never load snapshot JSON.
    return subprocess.check_output(['grep', '-E', pattern,
        HERE.parent / ('2026-12-13-' + name + '.patch')], text=True)


def declarations(name, variable, fields):
    # Only listed source metadata reaches the parser.
    path = HERE.parent / ('2026-12-13-' + name + '.patch')
    with subprocess.Popen(['grep', '-E', r'^\+const '+variable+' *=', path],
                          stdout=subprocess.PIPE) as selected:
        safe = subprocess.check_output(['grep', '-oE', '"('+fields+')":"[^"]+"'],
                                       stdin=selected.stdout, text=True)
    items = [line.split('":', 1) for line in safe.splitlines()]
    return [(key[1:], json.loads(val)) for key, val in items]


def documents():
    spec = read('design.json', 'a732c6cd244625d04efc92f97edde661a7932b92ef410e70eb6f3bbb58a39880')
    inventory = {(m, a): set() for m in spec['profiles'] for a in spec['areas']}
    stages = {key: set() for key in inventory}
    index = source_lines('four-area-reader', r"^\+  const id='F000477', rep=reviewedRep|^\+    \['(Education|Health|Justice / Public Safety|Immigration)',")
    check("id='F000477'" in index, 'index owner')
    for area, ids in re.findall(r"\['([^']+)',.*?,'([0-9 ]+)',", index):
        inventory[F, area.replace(' / ', '/')].update(ids.split())
    check([len(inventory[F, area]) for area in spec['areas']] == [4,2,3,3], 'index')
    fields = 'member|clerk|text|stage|locator|question|text_sha|roll'
    for area, name, var, names, size in [
        (J, 'justice-stage', 'conditionPins', 'bill|'+fields+'|outcome|xml_sha', 11),
        (I, 'four-area-reader', 'pin', fields+'|result|clerk_sha', 10)]:
        values = declarations(name, var, names)
        pin = {J:'8f8fac2e79443b24fb1f69f69121a48333aa9d59800154fffdaf6e24c39ff668',
               I:'b66ffeb8771c0c2ffd2c83ae2ac14b058428c9ba51088152495d4d36bcfef462'}[area]
        check(sha256(json.dumps(values).encode()).hexdigest() == pin, 'changed public declaration')
        if area == I:
            check(values.pop(0) == ('member', F), 'immigration owner')
        check(len(values) == size*(10 if area == J else 2), 'control size')
        for offset in range(0, len(values), size):
            x = dict(values[offset:offset+size])
            key, roll = (x['member'], area), x['roll']
            check(len(x) == size and x['clerk'] == 'https://clerk.house.gov/Votes/'+roll
                  and x['text'].startswith('https://www.govinfo.gov/content/pkg/')
                  and x['stage'] and x['locator'] and x['question'] in ('On Passage','On Agreeing to the Amendment')
                  and x.get('outcome',x.get('result')) in ('Passed','Failed')
                  and all(re.fullmatch('[0-9a-f]{64}', h) for h in
                          (x['text_sha'], x.get('xml_sha', x.get('clerk_sha')))), 'source pair')
            inventory[key].add(roll)
            check(roll not in stages[key], 'duplicate certification')
            stages[key].add(roll)
    native = source_lines('native-source-links', r"^\+(M=\[|for n in \['7733'|   urls=F if m=|    s='#overview-evidence article')")
    check("urls=F if m=='F000477' else M" in native and "label=='Immigration'" in native
          and "label=='Health'" in native and "['7733','6789']" in native
          and '/Votes/2023209' in native and '118-HR2640-M001184-Amdt-6' in native, 'native paths')
    inventory[M,I].add('2023209')
    history = read('../../frontend/tests/renewal-sources.json',
                   'e908d5c140fcfc75a4831ec5ec13026a5354378db6ae91413780a18c11f427f1')
    check({x['house'] for x in history} == inventory[F,H], 'later history')
    observations = read('../role-controls/observations.json',
                        'c606ca9debbe43fecc076b8338050ba0a6e0a59ba2cf8cf2399369e2fe20e4ca')
    check(all(observations[k]['document'] == 'IH' for k in ['119hr7733','119hr6789']), 'IH')
    queue = [json.loads(line) for line in (HERE.parent/'role-controls/queue.ndjson').read_text().splitlines()]
    check({x['measure'] for x in queue if x['stage']=='IH' and x['identity']=='unresolved'
           and x['reader']=='withhold'} == {'119hr7733','119hr6789'}, 'introduction holds')
    committee = [json.loads(line) for line in (HERE.parent/'role-ledger/controls.ndjson').read_text().splitlines()]
    check(any(x['measure']=='118hr2640' and x['stage']=='Judiciary 115787 ANS #6'
              and x['hold']=='docket label only, PDF not rechecked' for x in committee), 'committee hold')
    return inventory, stages


def lines(rows, start):
    result = ''
    for index, row in enumerate(rows, start):
        number, text = row.split(' ',1)
        check(number == str(index), 'line order')
        result += text[:-1] if text.endswith('-') else text+' '
    return result.strip().replace('‘‘', chr(96)*2).replace('’’', "''")


def verify(p):
    check(p['clerk']['url'] == 'https://clerk.house.gov/Votes/202523'
          and p['clerk']['header'] == ['# Roll Call 23 | Bill Number: S. 5',
            'Jan 22, 2025, 05:01 PM | 119th Congress, 1st Session', 'Vote Question: On Passage',
            'Laken Riley Act','Status: Passed'], 'passage')
    pdf, es, prior = p['floor'], p['senate'], p['control']
    check(p['schedule']['entry'] == 'S. 5 | Laken Riley Act'
          and pdf['url'] == 'https://docs.house.gov/billsthisweek/20250120/s5_es.pdf'
          and pdf['stamp'] == 'Passed the Senate January 20, 2025.'
          and pdf['identity'] == '119TH CONGRESS 1ST SESSION S. 5'
          and es['version'] == '[S. 5 Engrossed in Senate (ES)]'
          and es['url'].endswith('/BILLS-119s5es/html/BILLS-119s5es.htm'), 'version')
    check(p['rule']['url'].endswith('/BILLS-119hres53eh/html/BILLS-119hres53eh.htm')
          and p['report']['url'].endswith('/CRPT-119hrpt1/html/CRPT-119hrpt1.htm')
          and 'bill (S. 5)' in p['rule']['section2'] and 'one motion to commit' in p['rule']['section2']
          and 'S. 5, the Laken Riley Act, under a closed rule.' in p['report']['rule'], 'rule')
    check(prior['version'] == '[H.R. 29 Engrossed in House (EH)]'
          and prior['url'].endswith('/BILLS-119hr29eh/html/BILLS-119hr29eh.htm')
          and es['title'] == prior['title'] and es['trigger'] != prior['trigger']
          and 'assault of a law enforcement officer' not in prior['trigger']
          and 'assault of a law enforcement officer' in es['trigger']
          and 'death or serious bodily injury to another person' in es['trigger'], 'same-title control')
    check(lines(pdf['page2'],13) == es['trigger'], 'conditions')
    check(lines(pdf['page3'],6).replace('DETAINER.—','Detainer.--') == es['detainer'], 'detainer')
    return '202523'


def reviewed_totals():
    # Use only the published aggregate register paragraph. No area allocation.
    paragraph = subprocess.check_output(['grep','^Register: ',HERE.parent/'2026-12-13-profile-coverage.md'], text=True)
    check('242 reviewed questions' in paragraph and
          '40 linked + 202 reviewed not linked + 3 holds + 1,704 unjoined = 1,949' in paragraph and
          'Massie: 38 + 204 + 3 + 1,704 = 1,949' in paragraph, 'register')
    return {who:dict(house=1949, reviewed=242, expanded_route_links=linked,
                     reviewed_without_link=242-linked, held=3, unjoined=1704)
            for who, linked in [(F,40),(M,38)]}


def report():
    inventory, stages = documents()
    recovered = verify(read('s5.json','aa6a7a6aef754eb537b5a8eb509b59bd7b01fa43e83af2699a61e61c9504adaf'))
    check(recovered in inventory[F,I] and recovered not in stages[F,I], 'gap scope')
    cells = []
    for (who, area), ids in inventory.items():
        bound = stages[who,area]
        check(bound <= ids, 'orphan receipt')
        extra = {recovered} & ids if area == I else set()
        # All counts are positive evidence only. An empty cell is not evidence of absence.
        cells.append(dict(profile=who, area=area, reviewed_denominator=None,
            house_references=len(ids) or None, prior_clerk_and_text_stage=len(bound) or None,
            house_outcome_supported=len(bound | extra) or None,
            independently_compared_change=len(extra) or None,
            later_stage_sources=3 if (who,area)==(F,H) else None,
            role_controls_held={(F,H):2,(M,I):1}.get((who,area)),
            sponsor_id_verified=None, cosponsor_id_verified=None, presentation_verified=None,
            integrated_reader_verified=None))
    return dict(cutoff='2026-12-09', historical_release='frozen-reader@7e6706fd5d7cd9236084c1ecad40a6fdf1f800b8',
                aggregate_only=reviewed_totals(), code_subset=cells,
                independent_source_delta=dict(area=I, roll=recovered,
                                              scope='Section 2 conditions and detainer only'))


if __name__ == '__main__':
    print(json.dumps(report(), indent=2))
