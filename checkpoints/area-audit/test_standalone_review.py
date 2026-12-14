"""Private editorial export only, no network or viewer input. From area-audit:
python -B test_standalone_review.py OWNER [--votes STRIPPED SHA] [--role RECEIPT SHA]
Use the exact stripped packet from test_issue_review_card. A role receipt
is JSON {sponsor,clause}, as in example(). Each item has the same key,
session, day, version and issue. The sponsor item adds owner, role, source.
The clause adds locator, source, paraphrase. Pins cover canonical reviewed
metadata, not GPO file bytes. Never transfer an attribution to another stage.
Keep emitted sheets and real input files off branch.
"""
import argparse
import json
import unittest
from hashlib import sha256
from pathlib import Path

import test_issue_review_card as prior
from test_reader_dependencies import require, unique

FRAME='26147adb4048d10f1013bb6934580b781425cc8511a9e1ca75dd8ddcc4efe284'
# Independent, externally reviewed sponsorship and scope metadata.
PINS={'F000477': ('e62c2bc7eba248dce84277d4d83a1c71f74ee7bdafd0e362036c065f1eeb7f99', 'f1e00a4a20e77d2213baea179a41a0e2356914a7662e27f7c72b2c58b9567360'), 'M001184': ('fbd5c457a9d902a8589f47c0ef68f45cc2b7ebe775676a27bcaefd730ad9828c', 'babcf5d00dbeae4597aa9f25bc37e86b00cc45918b2420597a8af85b0c9696f4')}
LOCATOR='§1(a)–(c)'


def urls(key):
    package='BILLS-'+key+'ih'
    return ('https://www.govinfo.gov/app/details/'+package,
            'https://www.govinfo.gov/content/pkg/'+package+'/html/'+package+'.htm')


def admit(owner,receipt,pins):
    """Do not lose a valid role if only the separate scope record is absent."""
    require(owner in (prior.F,prior.M),'owner')
    if receipt is None:
        return None,None
    require(type(receipt)==dict and set(receipt)=={'sponsor','clause'},'receipt')
    a,c=receipt['sponsor'],receipt['clause']
    if a is None:
        return None,None
    fields={'issue','key','session','day','version'}
    require(type(a)==dict and set(a)==fields|{'owner','role','source'} and
            a['owner']==owner and a['issue']=='Immigration' and a['version']=='IH'
            and a['role']=='primary sponsor' and a['key'] in prior.PRIMARY[owner]
            and prior.digest(a)==pins[owner][0] and
            a['source']==urls(a['key'])[0],'unverified sponsor')
    if c is not None:
        require(type(c)==dict and set(c)==fields|{'locator','paraphrase','source'}
                and all(c[k]==a[k] for k in fields)
                and c['source']==urls(a['key'])[1] and c['locator']==LOCATOR
                and prior.digest(c)==pins[owner][1],'unverified clause')
    return a,c


def build(owner,packet=None,receipt=None):
    require(sha256(Path(prior.__file__).read_bytes()).hexdigest()==
            'c8cd69433c858587a654d64722a3ae1bf0489c524db10d4f6dd8767b5c1a67b0','adapter')
    rows=prior.cases()
    require(prior.digest(rows)==FRAME,'question edition')
    result=prior.review(owner,rows,packet)
    role,clause=admit(owner,receipt,PINS)
    return dict(result,role_screen=dict(primary=role,scope=clause),
                questions={'what came before the House':list(rows),
                           'where is there a participation record':result['participation_review'],
                           'what did this member introduce':role['key'] if role else None,
                           'what change was proposed':clause['locator'] if clause else None,
                           'what took effect':None})


def sheet(data):
    name={prior.F:'Valerie Foushee',prior.M:'Thomas Massie'}[data['owner']]
    role=data['role_screen']['primary']
    clause=data['role_screen']['scope']
    admitted=data['participation_review']
    lines=[f'# {name} · Immigration','', 'Private review · three House questions, two episodes and a separate introduction check.','',
           '**What does the vote-only view omit?**']
    if role:
        lines.append(f"[H.R. {role['key'][5:]}]({role['source']}) · {role['key'][:3]}th Congress, session {role['session']}. "
                     f"{name} was the primary sponsor at House introduction on {role['day']}.")
        if clause:
            lines.append(f"[Introduced text, {clause['locator']}]({clause['source']}) · {clause['paraphrase']}")
        else:
            lines.append('The proposal’s terms remain unverified here.')
    else:
        lines.append('An exact primary sponsorship receipt is unavailable here. Other activity is unknown.')
    lines.extend(['','**What can the roll record establish?**'])
    for k,label in [(prior.OTHER,'S. 5 · Roll 23'),(prior.ALT,'H.R. 2494 · Roll 224'),
                    (prior.FINAL,'H.R. 2494 · Roll 225')]:
        row=data['context'][k]
        owner_fact=('Participation confirmed' if k in admitted.get(row['episode'],[]) else
                    'Attribution withheld ('+data['receipt_state'][k]+')')
        if k==prior.OTHER:
            fact=f"House passage. [§2]({row['sources'][1]}) links custody to both inadmissibility and offense criteria."
        elif k==prior.ALT:
            fact='The proposed conviction wording failed. Exact numbered base lines unavailable.'
        else:
            fact='The amended package passed the House.'
        lines.append(f"- [{label}]({row['clerk']}) · {owner_fact}. {fact}")
    lines.extend(['','**What remains open?**',
                  'Sponsorship cannot establish a position on S. 5. These records establish no individual vote direction, enactment or implementation.'])
    return '\n'.join(lines)


def example(owner):
    # Synthetic contract exercise only. No personal position or real receipt.
    key=prior.PRIMARY[owner][-1]
    base=dict(issue='Immigration',session=1,key=key,version='IH',day=key[:3]+'-fixture')
    return dict(sponsor=dict(base,owner=owner,role='primary sponsor',source=urls(key)[0]),
                clause=dict(base,locator=LOCATOR,source=urls(key)[1],paraphrase='Synthetic clause.'))


class Test(unittest.TestCase):
    def test_role(self):
        for owner,peer in [(prior.F,prior.M),(prior.M,prior.F)]:
            r=example(owner)
            pins={owner:tuple(prior.digest(x) for x in r.values())}
            self.assertEqual(admit(owner,r,pins),tuple(r.values()))
            self.assertEqual(admit(owner,dict(r,clause=None),pins),(r['sponsor'],None))
            self.assertEqual(admit(owner,dict(r,sponsor=None),pins),(None,None))
            with self.assertRaises(ValueError): build(owner,receipt=r)
            other=('118' if owner==prior.F else '119')+r['sponsor']['key'][3:]
            for patch in [dict(owner=peer),dict(role='cosponsor'),dict(issue='Health'),
                          dict(session=2),dict(day='other'),dict(version='EH'),
                          dict(key=other,source=urls(other)[0])]:
                with self.assertRaises(ValueError):
                    admit(owner,dict(r,sponsor=dict(r['sponsor'],**patch)),pins)
            for patch in [dict(source=urls(other)[1]),dict(locator='§2'),dict(paraphrase='different')]:
                with self.assertRaises(ValueError):
                    admit(owner,dict(r,clause=dict(r['clause'],**patch)),pins)

    def test_independence(self):
        for owner in (prior.F,prior.M):
            data=build(owner)
            self.assertFalse(data['participation_review'])
            self.assertIsNone(data['questions']['what did this member introduce'])
            self.assertNotIn('primary sponsor at House',sheet(data))
            row=dict(data['requests'][prior.OTHER],state='ambiguous',raw=prior.XML23)
            for state in ('missing','ambiguous','nonvoting','substantive'):
                packet=dict(owner=owner,frame=FRAME,rows=[dict(row,state=state)])
                trial=build(owner,packet)
                self.assertEqual(bool(trial['participation_review']),state=='substantive')
                self.assertEqual(trial['role_screen'],data['role_screen'])
                self.assertIsNone(trial['headline'])
                self.assertIsNone(trial['rank'])


def load(pair):
    return json.loads(prior.roles.catalog.load(Path(pair[0]),pair[1]),object_pairs_hook=unique) if pair else None


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('owner',choices=[prior.F,prior.M])
    for name in ('votes','role'):
        parser.add_argument('--'+name,nargs=2)
    args=parser.parse_args()
    print(sheet(build(args.owner,load(args.votes),load(args.role))))
