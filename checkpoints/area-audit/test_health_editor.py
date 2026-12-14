"""Direction-free Health editorial worksheet, stdout only. Run separately:
 python -B test_health_editor.py F000477
 python -B test_health_editor.py M001184
Default replays the pinned provisional recipe, never a historical roster.
To verify an existing seal instead append RUN PRIVATE_FILE EXTERNAL_SHA.
Review each sheet independently before checking overlap. Keep outputs private.
This is a closed diagnostic. It accepts no free-form owner or approval fields.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import unittest

import test_review_boundary as boundary

gate = boundary.view.gate
b = gate.base
F,M = gate.role.s.F,gate.role.s.M
A,C = b.AUTH,b.CONDITION
INTRO = boundary.INTRO
PASS = ('final_passage','suspension_and_passage')


def lane(stage):
    if stage in PASS:
        return 'passage'
    return 'amendment' if stage=='amendment' else 'other'


def options(cards, include_roles, purpose):
    """Set-valued source review only. Never break ties by novelty, party or peer."""
    b.need(purpose in ('context','offered_text','enacted'),'review purpose')
    seen={}
    for row in cards:
        key=row['key']
        b.need(seen.setdefault(key,row)==row,'conflicting copy')
    prompts=[]
    actions=[]
    for key,r in sorted(seen.items()):
        if r['lane']=='primary':
            if include_roles and r['actor']=='introduction only' and purpose=='context':
                actions.append(key)
        elif purpose=='context' or ('offer' if purpose=='offered_text' else 'public_law') in r['documents']:
            prompts.append(key)
    return dict(legislative_context=prompts,role_fact_only=actions)


def audit(owner, data):
    b.inv.pinned(Path(boundary.__file__),'51ed7610ec2fee50f520d558982456921fcfd32b158153dc3f4502de9ce400e2')
    b.inv.pinned(Path(gate.__file__),'1265bb15bf293457fb917e84c7b4a559ede195ba32e3ebed49f5c50de36606d9')
    original=data['input']
    b.need(owner in (F,M) and original['owner']==owner and
           b.encode(data)==gate.provisional(owner,original['run']),'different provisional input')
    review,docs=gate.evaluate(data)
    scope=original['source_frame']
    b.need(review['owner_participation'] is None and original['eligibility'] is None
           and set(scope['alternatives'])=={A,C},'re-review changed evidence')
    questions=scope['questions']
    cards=[]
    for key in sorted(scope['alternatives']):
        q=questions[key]
        r=boundary.audit(key,'Health',q['stage'],owner)
        need=r['required']
        b.need(not r['member_headline'] and r['actor_receipt']=='withheld'
               and need['question_capture_sha256']==q['raw_sha256']
               and need['frame_sha256']==b.SCOPE_PIN and need['question']==key,'changed owner or stage')
        documents={d.get('kind',d['stage']):d['locator'] for d in docs[key.split(':')[-1]]}
        cards.append(dict(key=key,lane=lane(q['stage']),date=q['day'],episode=q['episode'],
                          fact=boundary.view.FACT[key],limit=r['limit'],actor=r['actor_receipt'],
                          documents=documents,receipt=need,review=r['source_actions']))
    addition=data['outside_introduction']
    if addition:
        r=boundary.audit(INTRO,'Health','IH',owner)
        b.need(r['actor_receipt']=='introduction only' and not r['member_headline']
               and addition['key']==INTRO and addition['role']=='primary_sponsor'
               and addition['owner']==owner and addition['stage']=='IH'
               and INTRO not in scope['formal']['opportunities'],'outside introduction')
        cards.append(dict(key=INTRO,lane='primary',date=addition['day'],episode=INTRO,
                          fact='Primary sponsorship at House introduction and referral to Judiciary.',
                          limit='Outside the roll frame. The opening paragraph cannot establish policy terms or passage.',
                          actor=r['actor_receipt'],documents={'IH':addition['locator']},
                          receipt=addition['receipt'],review=[addition['url']]))
    b.need('$505,579,000' in scope['alternatives'][A]['limit'] and
           'FY2026–30' in scope['alternatives'][A]['limit'],'authorization range')
    unassessed={k:lane(q['stage']) for k,q in questions.items() if k not in scope['alternatives']}
    b.need(len(unassessed)==review['remaining_unassessed'] and
           len({c['episode'] for c in cards})==len(cards),'repeated episode requires consolidation')
    return dict(owner=owner,frame=b.SCOPE_PIN,window=scope['window'],scope=scope['denominator'],
                unassessed=unassessed,formal=dict(Counter(scope['formal']['opportunities'].values())),
                cards=cards,plans={purpose:{kind:options(cards,include,purpose)
                     for kind,include in [('common',False),('independent',True)]}
                     for purpose in ('context','offered_text','enacted')},
                score=None,lead=None,decision='Insufficient evidence for a member lead')


def sheet(result):
    counts=Counter(result['unassessed'].values())
    lines=[f"# Health editorial review · {result['owner']}",'',
        f"Prospective · {' through '.join(result['window'])} · frame `{result['frame']}`",
        '',f"**{result['decision']}.** No score or implied ordering.",
        'The common baseline is shared question metadata. It does not certify that both people voted.',
        'Keep a common topic if each record independently earns it. Neither overlap nor difference changes admission.',
        '', '## What can be reviewed', '',
        '| Review question | Shared rolls only | Independent record |',
        '|---|---|---|']
    for purpose,prompt in [('context','What did the chamber or a verified sponsor do?'),
                           ('offered_text','Which proposed condition can I inspect as offered?'),
                           ('enacted','Which case also has an enacted provision here?')]:
        cells=[]
        for mode in ('common','independent'):
            plan=result['plans'][purpose][mode]
            text=', '.join(plan['legislative_context'])+' (chamber context)'
            if plan['role_fact_only']:
                text+=' + '+', '.join(plan['role_fact_only'])+' (introduction only)'
            cells.append(text)
        lines.append('| '+' | '.join([prompt,*cells])+' |')
    if not result['plans']['context']['independent']['role_fact_only']:
        lines.extend(['','Separate Health introduction evidence is unknown in this packet. No inference about initiative follows.'])
    lines.extend(['','## Source checks'])
    for card in result['cards']:
        lines.extend(['',f"### {card['key']} · {card['lane']} · {card['date']}",
                      card['fact'],card['limit'] if card['key']!=A else
                      '§103(c) authorizes $505,579,000 per year for FY2026–30. This pair alone does not prove appropriation, delivery or identical House text.',f"Actor evidence — {card['actor']}."])
        if card['lane']=='primary':
            lines.append('For a substantive alternative, review the operative IH section and its Health relevance in a newly sealed role-inclusive scope.')
        else:
            lines.append('Required owner receipt — '+result['owner']+' · '+card['receipt']['source']+
                        ' · '+card['receipt']['stage']+' · capture `'+card['receipt']['question_capture_sha256']+'`.')
        lines.extend('- '+x for x in card['review'])
    lines.extend(['','## Unscored coverage','',
        '115 questions across 84 mapped episodes and 83 bills. The two checks above cover one passage and one amendment.',
        f"Remaining unassessed — {counts['passage']} passage including suspension, {counts['amendment']} amendments, {counts['other']} other stages.",
        'All 115 lack owner participation receipts in this frame. These are overlapping gaps.',
        f"Primary and cosponsor review across the same 83 bills — {result['formal']['file_unavailable']} unavailable, {result['formal']['post_cutoff_only']} later only.",
        'Outside roles are additional evidence only. Unavailable receipts leave participation unknown.',
        '', '## Editorial decision',
        'Keep the chamber facts as context. A documented introduction can answer who introduced a bill. Neither establishes a Health position.',
        'Smallest change for a participation sidebar — one authenticated, direction-free receipt for this owner on the 2025 Roll 32 amendment, matched to the capture above, plus a Health relevance sign-off. '
        'That admits an interaction with the certification proposal only. Passage of H.R. 27 cannot supply it. '
        'A separate Roll 151 receipt would instead support participation on the package, without attributing the authorization provision to a member. '
        'Use the exact amendment for a question about the proposed condition. Use the statute for the authorization window. '
        'A directional claim or a lead over the remaining alternatives still requires separate evidence and approval.'])
    return '\n'.join(lines)


def replay(owner):
    return json.loads(gate.provisional(owner,'source-replay'))


class Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs={o:replay(o) for o in (F,M)}
        cls.results={o:audit(o,d) for o,d in cls.inputs.items()}

    def test_limits(self):
        for r in self.results.values():
            self.assertEqual(Counter(r['unassessed'].values()),dict(passage=79,amendment=24,other=10))
            self.assertEqual(r['formal'],dict(file_unavailable=82,post_cutoff_only=1))
            self.assertIsNone(r['lead'])
            self.assertIsNone(r['score'])
            self.assertIn('Insufficient evidence',sheet(r))

    def test_selection(self):
        for o,r in self.results.items():
            broad,strict=r['plans']['context'],r['plans']['offered_text']
            self.assertEqual(broad['common']['legislative_context'],sorted([A,C]))
            self.assertEqual(broad['independent']['legislative_context'],sorted([A,C]))
            self.assertEqual(broad['independent']['role_fact_only'],[INTRO] if o==F else [])
            self.assertEqual(r['plans']['enacted']['independent'],dict(legislative_context=[A],role_fact_only=[]))
            self.assertEqual(strict['common'],strict['independent'])
            self.assertEqual(strict['independent'],dict(legislative_context=[C],role_fact_only=[]))
            cards=r['cards']
            self.assertEqual(options(cards[::-1]+cards,True,'context'),broad['independent'])
            for purpose,plans in r['plans'].items():
                self.assertEqual(options(cards[:2],True,purpose),plans['common'])
            with self.assertRaises(ValueError):
                options(cards+[dict(cards[0],episode='neighbor')],True,'context')

    def test_isolation(self):
        with self.assertRaises(ValueError):
            audit(M,self.inputs[F])
        with self.assertRaises(ValueError):
            audit(M,dict(self.inputs[M],outside_introduction=self.inputs[F]['outside_introduction']))
        with self.assertRaises(ValueError):
            audit(F,dict(self.inputs[F],outside_introduction=None))
        self.assertEqual(self.results[M]['cards'],self.results[F]['cards'][:2])


if __name__=='__main__':
    owner,*args=sys.argv[1:]
    b.need(len(args) in (0,3),'owner [run private_file external_sha]')
    data=gate.verified(owner,args[0],Path(args[1]),args[2]) if args else replay(owner)
    print('Verified supplied seal' if args else 'Source replay only · no private seal supplied')
    print(sheet(audit(owner,data)))
