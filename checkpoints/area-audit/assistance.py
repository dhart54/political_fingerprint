"""Two reviewed comparisons only. Inputs are public legislative excerpts."""
import json
import sys
from pathlib import Path
from independence import Decision, HERE, check, pair, read, sha256

A, B, C = '2023304', '2023305', '2024148'
SCOPE = 'f96f5e743a961a1c95244f0669c3d9e81cc5f41bf8ede12cfe1c2cc9c41b3dcf'
PROOF = 'd3cb4ee894088242ac16e7aa215195bc9bac914eb5293708e71adc189a4e75ab'
INDEX = '0421ed1dd84b43a0f7e4899072d896074ca2e78c8159c5e7f92fac1091890a81'
# Reviewed scope of the operative sentence, independent of the recorded result.
CASES = {
    A: ('22', 'H3512', 'Notwithstanding any provision of this or any other Act, no Federal funds may be made available to provide security assistance to Ukraine.',
        'Purpose restriction. USAI is not named. Only direct security assistance is compared.', 'origin'),
    B: ('23', 'H3514', 'Page 385, beginning line 3, strike section 750.',
        'The target requires a feasibility study. It does not allocate USAI funds.', 'study'),
    C: ('2', 'H2604', 'Each dollar amount in this Act is hereby reduced to $0.',
        'All dollar amounts in this supplemental bill, including its new USAI allocation. No separate program vote.', 'account')
}


def packet():
    check(sha256((HERE/'assistance-scope.md').read_bytes()).hexdigest() == SCOPE, 'scope')
    return read('assistance.json', PROOF)


def discovery(data):
    check(sha256(data).hexdigest() == INDEX, 'snapshot')
    rows = [json.loads(line) for line in data.splitlines()]
    selected = [x for x in rows if x['roll'] in CASES]
    check(len(selected) == len(CASES) and {x['roll'] for x in selected} == CASES.keys(), 'selection')
    return {x['roll']: x for x in selected}


def decisions(p, rows=None):
    check(p == packet(), 'unreviewed excerpt or source')
    out = {}
    for r, (number, page, sentence, caveat, ref) in CASES.items():
        episode, bill, date, report, part = (
            ('supplemental', '8035', '2024-04-20', '466', 'B') if r == C else
            ('authorization', '2670', '2023-07-13', '142', None))
        base, rec = p[episode], p[r]
        header = rec['clerk']['header']
        q = 'On Agreeing to the Amendment'
        if rows is not None:
            expected = dict(roll=r, measure='118hr'+bill, recorded=date, offered=date,
                            printed=number, part=part, report='118-'+report, page=page,
                            descriptor=header[3].removeprefix('Amendment Author: '), question=q)
            check(all(rows[r].get(k) == v for k, v in expected.items()), 'discovery identity')
        check(rec['clerk']['url'] == 'https://clerk.house.gov/Votes/'+r and
              header[0] == f'# Roll Call {r[-3:]} | Bill Number: H. R. {bill}' and
              header[2] == 'Vote Question: '+q and header[-1] == 'Status: Failed', 'header')
        for key in ('offer', 'question'):
            s = rec[key]['text']
            check(f'amendment No. {number}' in s and 'House Report 118–'+report in s
                  and ('part B' in s) == bool(part) and date in rec[key]['url'], key)
        check(all(rec[k]['text'].endswith(sentence) for k in ('print', 'offer')), 'operative text')
        check(rec['question']['text'].endswith('[Roll No. '+r[-3:]+']') and
              rec['result']['after'] == '[Roll No. '+r[-3:]+']' and
              rec['result']['text'] == 'So the amendment was rejected.', 'outcome')
        check('H.R. '+bill in base['opening']['text'] and
              base['priorResult']['text'] == rec['result']['text'], 'floor context')
        out[r] = Decision('Ukraine assistance', episode, r, '118hr'+bill, date, 'amendment',
                          q, 'offered in Committee of the Whole', 'rejected', rec['clerk']['url'],
                          rec['result']['url'], rec['offer']['url'], page+' No. '+number,
                          sentence, caveat, base[ref]['url'])
    return out


# Manual provision review under SCOPE + PROOF. No keyword or roll-number classifier.
REVIEW = {
    A: ('eec4e5aa67e8985a7fca3ea2cbdbce0ff20b3ce9f9b2fc4a823692e48650fe32', 'bar direct funding'),
    B: ('ce56c4239a337c5093a04d1568a17b29dcfc025ec6433106d5cc8d7851243932', 'remove study'),
    C: ('269f1362cd0116f40a2b0688cb084aa0d64f14934ad29d918e78c54bc4a1238b', 'zero new allocation'),
}


def compare(p, rows=None):
    catalog = decisions(p, rows)
    check({r: d.digest() for r, d in catalog.items()} == {r: v[0] for r, v in REVIEW.items()}, 'changed decision')
    reviews = {tuple(sorted((REVIEW[r][0], REVIEW[C][0]))): 'same topic, separate proposals and episodes'
               for r in (A, B)}
    results = {}
    for r in (A, B):
        separate = pair(catalog[r], catalog[C], catalog, reviews)
        check(separate == 'independent', 'episode not established')
        effects = [REVIEW[k][1] for k in (r, C)]
        shared = effects == ['bar direct funding', 'zero new allocation']
        check(shared or effects == ['remove study', 'zero new allocation'], 'unreviewed effects')
        results[r+' + '+C] = dict(episodes=separate, shared_direct_funding_restriction=shared, effects=effects,
                                  limitations=[catalog[k].limitation for k in (r, C)],
                                  outcomes=[catalog[k].result for k in (r, C)], member_support='unknown')
    return results


if __name__ == '__main__':
    print(json.dumps(compare(packet(), discovery(Path(sys.argv[1]).read_bytes())), indent=2))
