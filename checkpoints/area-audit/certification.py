"""Bounded manual Justice comparison, with offline source and stage checks."""
from dataclasses import replace
import json
import material
from independence import HERE, check, pair, read, sha256


def packet():
    check(sha256((HERE/'certification-scope.md').read_bytes()).hexdigest() ==
          'e01f3afe993595fe64bbe30a0581d8d630d71e6008620db477799ff8d40a186f', 'scope')
    return read('certification.json', '252c0b41b2e5faccbd7bf957a8cff584d3fc05c9c71dde1c79ac7e08b6f488b9')


def compare(p):
    m = material.packet()
    passages = material.verify(m)
    amendments = []
    for base, k, roll, number, speaker, instruction in [
        (passages[0], 'early', '2023236', '3', 'Pettersen', 'At the end of the bill, add'),
        (passages[1], 'late', '202532', '2', 'Trahan', 'Page 23, strike lines 13 through 16')
    ]:
        x = p[k]
        header = x['header']
        h = header['header']
        question = 'On Agreeing to the Amendment'
        check(header['url'] == 'https://clerk.house.gov/Votes/'+roll and
              h[0] == '# Roll Call '+roll[4:]+' | Bill Number: H. R. '+base.measure[5:]
              and h[2] == 'Vote Question: '+question and speaker in h[3]
              and h[3].endswith('Amendment No. '+number) and h[-1] == 'Status: Failed', 'Clerk')
        offer = x['offer']['text']
        resume = x.get('resume', x['question'])['text']
        check('Amendment No. '+number+' Offered by' in offer and
              'amendment No. '+number in resume and speaker.upper() in resume
              and x['question']['text'].endswith('[Roll No. '+roll[4:]+']')
              and x['result']['text'] == 'So the amendment was rejected.', 'recorded question')
        check(x['start']['text'] == m[k]['timing'], 'applicability at passage')
        clause = offer[offer.index(instruction):]
        check('Secretary of Health and Human Services' in clause and 'Attorney General' in clause
              and clause.endswith('will lead to a reduction in overdose deaths.'), 'condition')
        if k == 'early':
            check('substitute' in x['rule']['text'] and 'shall be considered as adopted' in x['rule']['text']
                  and 'shall not take effect until' in clause and 'each certify' in clause, 'added condition')
            limit = 'Added §7 leaves §6(a) in place. No resolution of their interaction assumed.'
        else:
            check(x['print']['text'].endswith(clause) and 'as the designee' in offer
                  and 'take effect on the date' in clause and 'certify jointly in the Federal Register' in clause
                  and 'Page 23, line 14' in x['correction']['text'], 'replacement')
            limit = 'Replacement requires joint publication. A forecast does not measure actual deaths.'
        amendments.append(replace(base, roll=roll, kind='amendment', question=question,
            stage='offered', result='rejected', clerk=header['url'], disposition=x['result']['url'],
            source=x['offer']['url'], locator='Amendment No. '+number, wording=clause,
            limitation=limit, limitation_source=x['start']['url']))
    check(p == packet(), 'source drift')
    a, b = amendments
    passage = passages[1]
    catalog = {x.roll: x for x in (a, b, passage)}
    # Both controls inherit the independently reviewed HALT episode from material.verify.
    check(pair(a, b, catalog, {}) == 'related legislative episode', 'recurrence')
    check(pair(b, passage, catalog, {}) == 'same measure' and passage.kind == 'passage'
          and passage.result == 'Passed', 'near miss')
    return dict(amendments=[a.roll, b.roll], shared_condition=True, independent_proposals=False,
                decisions=[a.result, b.result], limits=[a.limitation, b.limitation],
                passage=passage.roll, passage_is_condition_vote=False, member_support='unknown')


if __name__ == '__main__':
    print(json.dumps(compare(packet()), indent=2))
