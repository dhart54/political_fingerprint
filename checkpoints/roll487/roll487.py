"""Validate the recorded substitute separately from presentation and status identifiers."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'part-a'))
import part_a
from house_index import AMEND, HouseQuestion
from triage import require, pinned, baseline, CLERK

ROLL = '2024487'
Q = HouseQuestion(118, 2, 487, '118hr7198', AMEND, '118hr7198 offered B1')
OPEN = {'2023150', '2023575', ROLL, '2026174'}


def scope():
    return json.loads(pinned(HERE/'scope.ndjson',
        'd3cb44b83e8dd76916f82c41dc5370b1b348fbfa7b032d308754ace0c273a6d1'))


def proof():
    return json.loads(pinned(HERE/'proof.json',
        '191b031701897301f932f42d10bcf44b48a9e5b6188a0428b5832356c16ee458'))


def load(directory):
    previous = part_a.verify(*part_a.load(directory))
    parts = part_a.overnight.resolve
    presentation = parts.crosswalk.previous
    packages = presentation.prior
    pending = packages.four.load(directory)[0]['pending']
    resolved = {k for k,v in parts.run(directory)['audit'].items() if v['question']}
    groups = [set(packages.four.CASES), set(packages.CASES), set(presentation.CASES),
              set(parts.crosswalk.CASES), resolved, {'202375'}, {part_a.ROLL}]
    done = set().union(*groups)
    rows, _ = baseline(directory)
    require(previous['action'] == 'house:119:2:29' and done <= pending.keys()
            and len(done) == sum(map(len,groups)) and pending.keys()-done == OPEN
            and len(rows)-len(OPEN) == 51 and rows[ROLL] == scope(), 'partition drift')
    return rows[ROLL], json.loads(pinned(directory/'clerk.json',CLERK))[ROLL], proof()


def verify(row, h, p):
    require(row == scope() and row['measure'] == Q.measure and row['question'] == Q.question
            and row['offered'] == row['recorded'] == '2024-12-05' and h == dict(
                amendment_author='Velazquez of New York Part B Amendment No. 1',
                amendment_num_raw=row['clerk_order'], official_question=Q.question,
                official_xml_measure='H R 7198', page=Q.index(), roll_key='118-2:487',
                url=row['xml'], xml_sha256=row['xml_sha']), 'header')
    require('further amendment printed in part B' in p['rule']['text']
            and 'Committee on the Judiciary, printed in the bill is adopted' in p['opening']['text']
            and 'PART A—TEXT OF AMENDMENT TO H.R. 5349' in p['adjacent']['text']
            and 'PART B—TEXT OF AMENDMENT TO H.R. 7198 MADE IN ORDER 1.' in p['part']['text']
            and 'OF NEW YORK OR HER DESIGNEE' in p['part']['text'], 'authority')
    name = 'VELA´ ZQUEZ'
    require(f'AMENDMENT NO. 1 OFFERED BY MS. {name}' in p['designation']['text']
            and f'Ms. {name}. Mr. Speaker, I have an amendment at the desk.' in p['designation']['text']
            and f'offered by the gentlewoman from New York (Ms. {name})' in p['resume']['text'],
            'personal presentation')
    text = p['offer']['text']
    require(text == p['print']['text']+' '+p['continuation']['text']
            and text.startswith('Strike all after the enacting clause and insert the following:')
            and 'SEC. 2. TRAINING ON COMPLIANCE' in text
            and 'SEC. 2. INITIAL REGULATORY FLEXIBILITY ANALYSIS.' in p['base']['text'], 'substitute')
    require('The yeas and nays were ordered.' in p['delay']['text']
            and 'further proceedings will be postponed.' in p['delay']['text']
            and 'unfinished business is the vote on amendment No. 1 to the bill, H.R. 7198' in p['resume']['text']
            and 'printed in part B of House Report 118–791' in p['resume']['text']
            and 'The Clerk redesignated the amendment.' in p['resume']['text']
            and 'yeas 199, nays 204' in p['decision']['text']
            and p['decision']['text'].endswith('[Roll No. 487]')
            and p['result']['text'] == 'So the amendment was rejected.'
            and all(f'Roll No. {n}' in p['digest']['text'] for n in (487,488,489)), 'disposition')
    require(p == proof(), 'source drift')
    return dict(action=Q.key, parent=Q.measure, stage='floor', clerkOrder=row['clerk_order'],
                report='118-791', part='B', printed='1', recorded=row['recorded'], question=Q.question,
                voteSources=[Q.index(),row['xml']], authority=p['rule']['url'], printing=p['print']['url'],
                scope='individual-amendment',
                offer=dict(action=Q.key, stage='offered', date=row['offered'], page='H6391',
                           source=p['offer']['url'], text=text),
                decision=dict(action=Q.key, stage='recorded', body='House', page='H6397', resultPage='H6398',
                              source=p['decision']['url'], resultSource=p['result']['url'], result='rejected'))

def replacement(row, header, p):
    pin = verify(row, header, p)
    require('the bill is adopted and the bill, as amended, is considered read.' in p['opening']['text']
            and p['opening']['url'] == p['base']['url']
            and 'the further amendment' in p['rule']['text']
            and 'Not less frequently than once every 4 years' in pin['offer']['text']
            and 'Section 612 of title 5' in pin['offer']['text']
            and pin['decision']['result'] == 'rejected', 'replacement boundary')
    from hashlib import sha256
    digest = p['digest']['text']
    start = digest.index('Rejected: ')
    excerpt = digest[start:digest.index(' Pages ', start)]
    require(sha256(excerpt.encode()).hexdigest() ==
            '7dcb9637e8f006435f40c4775decfcf0f1fda3a9404eb42f27209705763edcb8'
            and excerpt.endswith('199 ayes to 204 noes, Roll No. 487).'), 'digest result')
    return dict(action=Q.key, parent=Q.measure, at=row['offered'], stage='before-offer',
                operation='replace', version='H.Res. 1602 Judiciary substitute',
                wording=p['base']['text'], source=p['base']['url'], locator='House starting text, H6379',
                digestSource=p['digest']['url'], digestResult=excerpt,
                stageSource=p['rule']['url'], preceding=p['opening']['text'],
                chronology=sha256(json.dumps(p,sort_keys=True).encode()).hexdigest())


if __name__ == '__main__':
    inputs = load(Path(sys.argv[1]))
    pin = verify(*inputs)
    output = """// Generated by checkpoints/roll487/roll487.py from pinned public excerpts.
function freeze(value) {
  if (value && typeof value === "object") {
    Object.values(value).forEach(freeze);
    Object.freeze(value);
  }
  return value;
}
const receipt = freeze(""" + json.dumps(pin, indent=2) + """);
export default receipt;
export const replacement = freeze({ ...""" + json.dumps(replacement(*inputs), indent=2) + """,
  offer: receipt.offer, decision: receipt.decision });
"""
    target = HERE.parents[1]/'frontend/lib/roll487Offer.mjs'
    if sys.argv[2:] == ['--write']:
        target.write_text(output)
    require(target.read_text() == output, 'projection drift')
    print(json.dumps(dict(frozen=55, matched=52, unresolved=sorted(OPEN-{ROLL}), presenter="Velázquez", sponsor="held", action=pin['action'], formal_id='held')))
