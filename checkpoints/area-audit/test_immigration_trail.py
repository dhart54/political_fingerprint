"""Private source snapshot: python -B test_immigration_trail.py [223|224|225]
One retained Immigration episode. The House print tests carryover, never
replaces the proposal. No member inputs or inferred sponsorship.
"""
from hashlib import sha256
from pathlib import Path
import json
import sys
import unittest
from copy import deepcopy
import second_episode as source

PIN='e51edef19e45a21323c49b2482f1d271451024ebf649885513c556143f488d20'
need=source.check
CLAUSE='convicted of, who admits having committed, or who admits committing acts which constitute the essential elements of,'


def typography(s):
    # Preserve numerals, statutory references, punctuation and the case of
    # every subdivision marker. Allow only observed display conventions.
    s=s.replace('‘','`').replace('’',"'").replace('—','--')
    for a,b in [('ASSAULT OF LAW ENFORCEMENT OFFICER.--','Assault of law enforcement officer.--'),
                ('IN GENERAL.--','In general.--'),('CIRCUMSTANCES.--','Circumstances.--'),
                ('DEFINITIONS.--','Definitions.--')]:
        s=s.replace(a,b)
    return s


def carry(p):
    first,second=p['edits']
    start=p['start']['text']
    end=p['eh']['section2']
    report=p['eh']['section3']
    need(typography(start)==typography(end) and start.count(CLAUSE)==end.count(CLAUSE)==1,
         'unresolved section 2 difference')
    need(first['offer']['text']=='Add at the end of the bill the following: '+report and
         'during the previous year under section 237(a)(2)(G)' in report and
         'Section 237(a)(2)' in start and '‘‘(G)' in start,'report or cross-reference')
    need('insert ‘‘convicted of’’' in second['offer']['text'],'other offer')
    return dict(section2='Same wording after heading case, quote and dash normalization.',
                section2_normalized_sha256=sha256(typography(start).encode()).hexdigest(),
                section3='Exact offered addition in the retained House print. Its count is limited to the prior year under the new subparagraph.')


def snapshot(request=(223,224,225)):
    need(sha256(Path(source.__file__).read_bytes()).hexdigest()==PIN,'verifier edition')
    p=source.packet()
    case=source.verify(p)
    trace=carry(p)
    keys=sorted(set(request))
    need(keys and set(keys)<={223,224,225},'unbound roll')
    records=[]
    for n in keys:
        row=p if n==225 else p['edits'][n-223]
        fact=dict(id=f'house:118:1:{n}',question=row['clerk']['header'][2],
                  clerk=row['clerk']['url'],recorded_question=row['question']['url'],
                  decision=row['outcome'])
        if n==225:
            fact.update(stage='Passage of the package',bridge=p['reported'],
                        limit='Passage does not prove enactment, removals or delivery of reports.')
        else:
            need('prevailed by voice vote' in row['question']['text'],'prior voice stage')
            fact.update(stage=f'House Report 118-59 Part A amendment {n-222}',offer=row['offer'],
                        preliminary='Voice indication followed by recorded decision on this same amendment.',
                        limit=('Reporting proposal only.' if n==223 else
                               'Numbered base lines unavailable. Do not reconstruct the full deletion.'))
        records.append(fact)
    return dict(measure=case.measure,day=case.day,source_packet=source.PROOF,
                selected_questions=records,episode_count=1,recorded_decisions=len(records),
                comparison_context=dict(before=p['start']['url'],after=p['eh']['url'],
                                        retained_clause=CLAUSE,**trace),
                finding='House-stage wording and dispositions only.',
                repeated_sponsorship='Withheld. Require distinct dated introductions with authenticated primary sponsor IDs and independently compared operative texts.',
                owner_participation=None,personal_position=None)


class Trail(unittest.TestCase):
    def test_full_and_subset(self):
        r=snapshot((223,224,225,224))
        self.assertEqual((r['episode_count'],r['recorded_decisions']),(1,3))
        self.assertEqual(snapshot((224,224))['recorded_decisions'],1)
        self.assertIsNone(r['owner_participation'])
        self.assertTrue(r['repeated_sponsorship'].startswith('Withheld'))
        self.assertRaises(ValueError,snapshot,(226,))
        self.assertNotIn('offer',r['selected_questions'][-1])

    def test_false_carryover(self):
        for field,a,b in [('section2','who admits','who denies'),('section2','(ii)','(II)'),
                          ('section3','previous year','current year'),('section3','237','236')]:
            p=deepcopy(source.packet())
            p['eh'][field]=p['eh'][field].replace(a,b)
            self.assertRaises(ValueError,carry,p)
        p=deepcopy(source.packet())
        p['edits'].reverse()
        self.assertRaises(ValueError,carry,p)


if __name__=='__main__':
    print(json.dumps(snapshot(tuple(map(int,sys.argv[1:])) or (223,224,225)),indent=2,ensure_ascii=False))
