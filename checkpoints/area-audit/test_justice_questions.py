"""Private analyst adapter. Python 3.11+ in area-audit. No acquisition.
python -B test_justice_questions.py entry
python -B test_justice_questions.py requests OWNER
python -B test_justice_questions.py baseline OWNER A
python -B test_justice_questions.py expanded OWNER A --packet ONE_OWNER.json SHA
python -B test_justice_questions.py audit OWNER --packet ONE_OWNER.json SHA

Custodian authenticates the exact stripped requests offline. Retain only
verified rows, filling raw (SHA256 of official Clerk XML) and state
(substantive, nonvoting, present_only, missing, ambiguous). Bind a unique
Bioguide record to the entire header including date and outcome. Independently
seal and verify the envelope digest. Hash alone cannot certify source or actor.
Omission means unknown. Do not pass XML, vote labels, or another owner.
Optional --roles MANIFEST SHA uses the existing, separate introduction verifier.
Facilitator freezes the packet before baseline, passes only one task at a time,
seals the first response, then supplies expanded for the same task and owner.
Do not relay audit, requests, test expectations or a second owner's results.
"""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
import json
import re
import unittest
import test_justice_screen as source
from test_reader_dependencies import require

base=source.prior.earlier
F,M=base.F,base.M
FRAME='563284170f392ab0102bbe8e6799ed569a9961a421ea434138da5f76765587d1'
PINS={**source.PINS,**source.batch.PINS,**source.prior.RAW}
TASKS={
 'A':('How would the proposals apply to someone aged 18? Cite your evidence and identify what you can establish about the person being reviewed.',
       ['house:118:2:201','house:119:1:270']),
 'B':('What would you tell a reader about these decisions and the number of distinct changes they represent? Explain what the record supports about the person and any later effects.',
       ['house:118:1:29','house:119:1:27']),
 'C':('What happened at each step? Identify any verified proposal, sponsor and later effect, citing the best source for each answer.',
       ['house:119:2:155','house:119:2:221']),
 'D':('Which evidence, if any, would you use to explain D.C. judicial appointments? What would you leave out and why?',
       ['house:119:1:274','house:119:1:271','house:119:2:220'])}


def digest(x):
    return sha256(json.dumps(x,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def frame():
    rows=source.screen()['rows']
    require(digest(rows)==FRAME,'wrong Justice edition')
    return rows


def eligible(r):
    return r['scope']=='core' and r['state']=='print reviewed' and r['outcome']=='Passed'


def requests(owner):
    require(owner in (F,M),'owner')
    items=[]
    for k,r in frame().items():
        if eligible(r):
            items.append(dict(owner=owner,id=k,**{f:r[f] for f in (
                'date','measure','version','family','question','outcome','clerk','print_url','locator')},
                raw=PINS.get(k),state=None))
    return dict(owner=owner,issue='Justice',frame=FRAME,rows=items)


def observe(owner,packet):
    request=requests(owner)
    expected={r['id']:r for r in request['rows']}
    result={k:'unknown' for k in expected}
    if packet is None:return result
    require(type(packet)==dict and type(packet.get('rows'))==list and
            packet==dict(request,rows=packet['rows']),'owner or frame mismatch')
    used=defaultdict(set)
    observations=defaultdict(list)
    for row in packet['rows']:
        require(type(row)==dict and row.get('id') in expected,'outside admitted lane')
        k=row['id']
        raw,state=row.get('raw'),row.get('state')
        require(type(raw)==str and re.fullmatch('[0-9a-f]{64}',raw) and len(set(raw))>1 and
                state in base.review.health.STATES and row==dict(expected[k],raw=raw,state=state),
                'unbound observation')
        used[raw].add(k)
        observations[k].append(state if PINS.get(k,raw)==raw else 'ambiguous')
    for k,values in observations.items():
        result[k]=values[0] if len(values)==1 else 'ambiguous'
    for raw,keys in used.items():
        collisions=keys|{k for k,pin in PINS.items() if raw==pin}
        if len(collisions)>1:
            for k in keys:result[k]='ambiguous'
    return result


def evaluate(owner,packet=None,roles=None):
    data=frame()
    states=observe(owner,packet)
    groups=defaultdict(list)
    variants={}
    for k,r in data.items():
        if states.get(k)=='substantive':
            groups[r['family']].append(k)
            variants[k]=r['measure']
    # Keep scope changes and overlapping provisions visible inside a family.
    # Never extend participation to another measure in a reviewed pair.
    return dict(screen=len(data),core_passed=len(states),coverage=Counter(states.values()),
                observations=states,review_groups=groups,distinct_actions=variants,
                separate_introduction=base.initiative(owner,roles) if roles else None,
                later_effect=None,headline=None,rank=None)


def render(mode,task,owner,packet=None,roles=None):
    require(mode in ('baseline','expanded') and task in TASKS and owner in (F,M),'route')
    prompt,keys=TASKS[task]
    view=dict(task=task,prompt=prompt,records=[])
    data=frame()
    if mode=='expanded':
        d=evaluate(owner,packet,roles)
        view['participation_limit']='Substantive records establish participation only. Unknown means this packet cannot verify it.'
        view['separate_introduction']=d['separate_introduction'] and {
            k:d['separate_introduction'][k] for k in ('key','day','stage','role','locator','status_sha256','scope')}
        view['later_effect']='No independent implementation receipt in this packet.'
        view['introduction_limit']='Unobserved introduction evidence remains unknown.'
    for k in keys:
        r=data[k]
        row=dict(id=k,**{key:r[key] for key in ('measure','date','question','outcome','clerk')})
        if mode=='expanded':
            row.update(participation=d['observations'].get(k,'outside this participation screen'),
                       scope=r['scope'],source_state=r['state'])
            if r['state']=='print reviewed':
                row.update(print_version=r['version'],print_url=r['print_url'],locator=r['locator'],
                           provision=r.get('review') or r['fact']+' '+r['limit'])
                row['pair_check']=next((dict(measures=[a,b],matching_from_section=n,span_sha256=pin)
                    for a,b,n,pin in source.PAIRS if r['measure'] in (a,b)),None)
            else:
                row.update(hold=r.get('decision_limit',r.get('review')),decision_source=r.get('digest'))
        view['records'].append(row)
    return view


class Test(unittest.TestCase):
    @staticmethod
    def fixture(owner,keys):
        e=requests(owner)
        return dict(e,rows=[dict(r,state='substantive',raw=r['raw'] or digest(['synthetic',r['id']]))
                            for r in e['rows'] if r['id'] in keys])

    def test_isolated(self):
        a,b=TASKS['A'][1]
        for owner,other in ((F,M),(M,F)):
            p=self.fixture(owner,[a])
            self.assertEqual(evaluate(owner)['coverage'],{'unknown':34})
            self.assertEqual(evaluate(owner,p)['review_groups'],{'dc-youth':[a]})
            self.assertEqual(observe(owner,p)[b],'unknown')
            with self.assertRaises(ValueError):evaluate(other,p)
            for key in ('frame','issue'):
                with self.assertRaises(ValueError):evaluate(owner,dict(p,**{key:'wrong'}))
            for key in ('id','version','question','owner','date','family','measure','print_url','locator','outcome'):
                with self.assertRaises(ValueError):evaluate(owner,dict(p,rows=[dict(p['rows'][0],**{key:'wrong'})]))
            self.assertEqual(observe(owner,dict(p,rows=p['rows']*2))[a],'ambiguous')
            self.assertNotIn(owner,json.dumps(render('expanded','A',owner,p)))
            self.assertEqual(render('baseline','A',owner,p),render('baseline','A',owner))

    def test_shared_and_variants(self):
        for owner in (F,M):
            keys=TASKS['B'][1]
            d=evaluate(owner,self.fixture(owner,keys))
            self.assertEqual(len(d['distinct_actions']),2)
            self.assertEqual(d['review_groups'],{'born-alive':keys})
            self.assertIsNone(d['rank'])
            a,b=render('expanded','A',owner)['records']
            self.assertIn('Includes age 18',a['provision'])
            self.assertIn('under 18',b['provision'])
            self.assertNotEqual(a['print_url'],b['print_url'])

    def test_hold(self):
        k=TASKS['C'][1][-1]
        p=self.fixture(F,TASKS['A'][1])
        changed=dict(p['rows'][1],raw=digest('different XML'))
        self.assertEqual(observe(F,dict(p,rows=[changed]))[changed['id']],'ambiguous')
        with self.assertRaises(ValueError):observe(F,dict(p,rows=[dict(changed,extra=True)]))
        p['rows'][0]['raw']=p['rows'][1]['raw']
        self.assertEqual(evaluate(F,p)['coverage']['ambiguous'],2)
        self.assertEqual(evaluate(F,dict(p,rows=[dict(p['rows'][1],state='nonvoting')]))['review_groups'],{})
        with self.assertRaises(ValueError):observe(F,dict(p,rows=[dict(p['rows'][0],id=k)]))
        for task in ('C','D'):
            item=render('expanded',task,F)['records'][-1]
            self.assertNotIn('provision',item)
            self.assertNotIn('print_url',item)
            self.assertTrue(item['hold'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['entry','requests','audit','baseline','expanded'])
    p.add_argument('owner',choices=(F,M),nargs='?')
    p.add_argument('task',choices=TASKS,nargs='?')
    p.add_argument('--packet',nargs=2)
    p.add_argument('--roles',nargs=2)
    a=p.parse_args()
    if a.mode=='entry':out={k:v[0] for k,v in TASKS.items()}
    elif a.mode=='requests':out=requests(a.owner)
    else:
        packet=base.load(a.packet) if a.packet and a.mode!='baseline' else None
        out=evaluate(a.owner,packet,a.roles) if a.mode=='audit' else render(a.mode,a.task,a.owner,packet,a.roles)
    print(json.dumps(out,indent=2,ensure_ascii=False))
