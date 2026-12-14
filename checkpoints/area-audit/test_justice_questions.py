"""Private analyst adapter. Python 3.11+ in area-audit. No acquisition.
python -B test_justice_questions.py entry
python -B test_justice_questions.py requests OWNER
python -B test_justice_questions.py baseline OWNER A
python -B test_justice_questions.py expanded OWNER A --packet ONE_OWNER.json SHA
python -B test_justice_questions.py audit OWNER --packet ONE_OWNER.json SHA

Use --profile retained for both requests and replay of the custodian archive.
The default local profile accepts only its 14 pins. Omit unpinned requests.
Rebuild envelopes after the Roll 128 correction. Never transplant hashes.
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
FRAME='d005928636d20a26463bbb20ad187afa6ce1afafd316c25a86c59c92520bf4d5'
PINS={**source.PINS,**source.batch.PINS,**source.prior.RAW}
# Separate custodian-certified source edition. No inferred byte equivalence.
RETAINED={("house:"+k):v for k,v in (line.split() for line in '''118:1:119 421eef49d001347175dadc8b7c5d03c0639a9627ea3e55e1cfe0948bef796236
118:1:188 b3b9b58894a0aaaa7f83455061e24869113153c46808a2563a0e448065d45dc3
118:1:29 2e3d90f46f1e844f5b40504a0b2d68f22b0e451a15c9481d650ca81c1472ec06
118:1:643 b727a815cf9f51001d25070a66402c8cfe2419ab4655c423da05f24a490ac141
118:2:106 fd34decfafe57489da2d7fdf083aa7fc91671fd30e2ea1cf4e6cdc25869d5b03
118:2:14 2f92aabd013b7d145a127fd7e725c790cd635c73c2b6b952ca10a3cfbbbff107
118:2:196 69cfdf20144a7f358ae0e39d0d4012b8b75943c3584951cef7f49646c986d8fc
118:2:201 329e399b7694e36d5d580362fccde293a05d1e1997149f4f2b68448aaa3d09ac
118:2:215 ecc425cb2d0cfa3be511d35c333f8757b673141ba36131cbf3c17cb956937028
118:2:25 689fe37b600768607e96b44b9e95e4f4c189337fa7cdb1db9527fbb61029b9d3
118:2:361 7fe02db2f335bbb2e0494360a37de2194fd78e30990cf16f2de174acd7999b05
118:2:362 fc6cfe5f7a8e45737cb980d2139a83a2256b0c19131030e728a75dffe719f68e
118:2:413 4a2b0b0e190801b4864c08d6aee8aff0a487193d659f68165a69efb9a0fadd1b
118:2:454 501bb364a6e76bedc8946e9412886988400859f3533dfb12a6c9ad85f141fdee
119:1:162 42f4d86205d8c6df1ef9d5b1e542d18435d396f49b538c4a0d51647309271c4a
119:1:27 4cd5e200b815f41aad77eae3954ee236bbf61f879f7f3a34186dd349bcf60c22
119:1:270 7e8747e1c87db65e17972d5957f981664a8d4984d1f6dc1e0c80a9e7071f1199
119:1:271 bfa8ec65e40d70b2e5fc0ffb4ac1a4c5a56571f9692c055cb92e08de52991739
119:1:274 6d50a4540e1f8cac60bc38789cbac7d584516e67cc393a5b52fef4ab3efb8463
119:1:275 34b710637af9a0dfaf8118790dde0ba50f2b0661660398eb5c04aed81748ff98
119:1:289 7d330596d2bfe26470bc500b75a249603e7147244b4dd7cf71f274b33f94a585
119:1:298 4d9f6b087f1834857108167183f9f5e914e8f6a4ea6770227b41bb324ddec3e2
119:1:299 1d2f685b06de6af58b7b9aef7c07c1b4f78ffc368eb9a9a939adf077e0e7445a
119:1:351 f91d4bd2cee00084c6bf32c7575f89e7b30b311df279b3d08d64d537f8fc3b13
119:1:42 f39f232fc7f39cb5bd8425c8c159efe45e67b0836d8dff740aa55b1a115abf99
119:2:157 2990efc2b789d33eb6f824f1f071e3ff602effd64fb01a276f9c11ee449d57de
119:2:169 9e90aa30b9036c3e18c903129e6c6a35ab131a0b40b48666754f8d7f840bc14a
119:2:171 3ddf57d28b95c50c37a89f751224bab66d427a8b5507cf1a6ae957ba528006ce
119:2:285 42721feb5356b7a793a0802fca7bbd78223c56bd10da88b78b76c78700591407
119:2:301 a5a200672c932a56b46d0ee0ad361cfa26d920f7a34924dff7df05dcf585b374
119:2:309 74cafef635b8eaab740820528a9d9993165a2b635e5aa92998473096403504f1
119:2:310 2de9a3d27362568686150e35a49cc0aa18bc34c756147f3536c12623f35927b7
119:2:328 42d6ed26dbb2da94167ea2c765b8a36da33d6a180c928ec7f2f8f283e100e6c0
119:2:329 28cf04a4f444e95dbce63b68c561cdc54877e4252341b36b1e17941efa2e7387'''.splitlines())}
ORIGIN=dict(index='08a5d9ff185920666814bbcbcc908561fcc21a8333ae5bebf3e10ba2ab836474',
            report='cb633142c5fe6f1644f7f73661e6f1565eacdc5d7df1a274a1e905d5a54f19c3')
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


def requests(owner,profile='local'):
    require(profile in ('local','retained'),'source edition')
    pins=PINS if profile=='local' else RETAINED
    require(owner in (F,M),'owner')
    items=[]
    for k,r in frame().items():
        if eligible(r):
            items.append(dict(owner=owner,id=k,**{f:r[f] for f in (
                'date','measure','version','family','question','outcome','clerk','print_url','locator')},
                raw=pins.get(k),state=None))
    return dict(owner=owner,issue='Justice',frame=FRAME,profile=profile,origin=ORIGIN.copy() if profile=='retained' else None,rows=items)


def observe(owner,packet,profile='local'):
    request=requests(owner,profile)
    pins=PINS if profile=='local' else RETAINED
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
        require(k in pins and raw==pins[k],'wrong or missing source edition')
        used[raw].add(k)
        observations[k].append(state)
    for k,values in observations.items():
        result[k]=values[0] if len(values)==1 else 'ambiguous'
    for raw,keys in used.items():
        collisions=keys|{k for k,pin in pins.items() if raw==pin}
        if len(collisions)>1:
            for k in keys:result[k]='ambiguous'
    return result


def evaluate(owner,packet=None,roles=None,profile='local'):
    data=frame()
    states=observe(owner,packet,profile)
    groups=defaultdict(list)
    variants={}
    for k,r in data.items():
        if states.get(k)=='substantive':
            groups[r['family']].append(k)
            variants[k]=r['measure']
    # Keep scope changes and overlapping provisions visible inside a family.
    # Never extend participation to another measure in a reviewed pair.
    return dict(profile=profile,screen=len(data),core_passed=len(states),coverage=Counter(states.values()),
                observations=states,review_groups=groups,distinct_actions=variants,
                separate_introduction=base.initiative(owner,roles) if roles else None,
                later_effect=None,headline=None,rank=None)


def render(mode,task,owner,packet=None,roles=None,profile='local'):
    require(mode in ('baseline','expanded') and task in TASKS and owner in (F,M),'route')
    prompt,keys=TASKS[task]
    view=dict(task=task,prompt=prompt,records=[])
    data=frame()
    if mode=='expanded':
        d=evaluate(owner,packet,roles,profile)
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
        e=requests(owner,'retained')
        return dict(e,rows=[dict(r,state='substantive',raw=r['raw'])
                            for r in e['rows'] if r['id'] in keys])

    @staticmethod
    def observe(*args):return observe(*args,profile='retained')
    @staticmethod
    def evaluate(*args):return evaluate(*args,profile='retained')
    @staticmethod
    def render(*args):return render(*args,profile='retained')

    def test_versions(self):
        self.assertEqual(set(RETAINED),{k for k,r in frame().items() if eligible(r)})
        self.assertEqual(len(set(RETAINED.values())),34)
        self.assertEqual(len(PINS.keys()&RETAINED.keys()),14)
        self.assertFalse(set(PINS.values())&set(RETAINED.values()))
        k=next(iter(PINS))
        packet=self.fixture(F,[k])
        with self.assertRaises(ValueError):observe(F,packet)
        for change in (dict(origin=None),dict(frame='0'*64),dict(profile='local'),
                       dict(rows=[dict(packet['rows'][0],raw=PINS[k])])):
            with self.assertRaises(ValueError):self.observe(F,dict(packet,**change))
        new=requests(F)
        new['rows']=[dict(r,state='substantive') for r in new['rows'] if r['id']==k]
        self.assertEqual(observe(F,new)[k],'substantive')
        with self.assertRaises(ValueError):self.observe(F,new)

    def test_isolated(self):
        a,b=TASKS['A'][1]
        for owner,other in ((F,M),(M,F)):
            p=self.fixture(owner,[a])
            self.assertEqual(self.evaluate(owner)['coverage'],{'unknown':34})
            self.assertEqual(self.evaluate(owner,p)['review_groups'],{'dc-youth':[a]})
            self.assertEqual(self.observe(owner,p)[b],'unknown')
            with self.assertRaises(ValueError):self.evaluate(other,p)
            for key in ('frame','issue'):
                with self.assertRaises(ValueError):self.evaluate(owner,dict(p,**{key:'wrong'}))
            for key in ('id','version','question','owner','date','family','measure','print_url','locator','outcome'):
                with self.assertRaises(ValueError):self.evaluate(owner,dict(p,rows=[dict(p['rows'][0],**{key:'wrong'})]))
            self.assertEqual(self.observe(owner,dict(p,rows=p['rows']*2))[a],'ambiguous')
            self.assertNotIn(owner,json.dumps(self.render('expanded','A',owner,p)))
            self.assertEqual(self.render('baseline','A',owner,p),self.render('baseline','A',owner))

    def test_shared_and_variants(self):
        for owner in (F,M):
            keys=TASKS['B'][1]
            d=self.evaluate(owner,self.fixture(owner,keys))
            self.assertEqual(len(d['distinct_actions']),2)
            self.assertEqual(d['review_groups'],{'born-alive':keys})
            self.assertIsNone(d['rank'])
            a,b=self.render('expanded','A',owner)['records']
            self.assertIn('Includes age 18',a['provision'])
            self.assertIn('under 18',b['provision'])
            self.assertNotEqual(a['print_url'],b['print_url'])

    def test_hold(self):
        k=TASKS['C'][1][-1]
        p=self.fixture(F,TASKS['A'][1])
        changed=dict(p['rows'][1],raw=digest('different XML'))
        with self.assertRaises(ValueError):self.observe(F,dict(p,rows=[changed]))
        with self.assertRaises(ValueError):self.observe(F,dict(p,rows=[dict(changed,extra=True)]))
        p['rows'][0]['raw']=p['rows'][1]['raw']
        with self.assertRaises(ValueError):self.evaluate(F,p)
        self.assertEqual(self.evaluate(F,dict(p,rows=[dict(p['rows'][1],state='nonvoting')]))['review_groups'],{})
        with self.assertRaises(ValueError):self.observe(F,dict(p,rows=[dict(p['rows'][0],id=k)]))
        for task in ('C','D'):
            item=self.render('expanded',task,F)['records'][-1]
            self.assertNotIn('provision',item)
            self.assertNotIn('print_url',item)
            self.assertTrue(item['hold'])


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('mode',choices=['entry','requests','audit','baseline','expanded'])
    p.add_argument('owner',choices=(F,M),nargs='?')
    p.add_argument('task',choices=TASKS,nargs='?')
    p.add_argument('--profile',choices=['local','retained'],default='local')
    p.add_argument('--packet',nargs=2)
    p.add_argument('--roles',nargs=2)
    a=p.parse_args()
    if a.mode=='entry':out={k:v[0] for k,v in TASKS.items()}
    elif a.mode=='requests':out=requests(a.owner,a.profile)
    else:
        packet=base.load(a.packet) if a.packet and a.mode!='baseline' else None
        out=evaluate(a.owner,packet,a.roles,a.profile) if a.mode=='audit' else render(a.mode,a.task,a.owner,packet,a.roles,a.profile)
    print(json.dumps(out,indent=2,ensure_ascii=False))
