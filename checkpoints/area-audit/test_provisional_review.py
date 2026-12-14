"""Private prospective review, run in checkpoints/area-audit.
python -B test_provisional_review.py seal OWNER RUN NEW_FILE
python -B test_provisional_review.py check OWNER RUN FILE EXTERNAL_SHA
python -B test_provisional_review.py packet OWNER RUN FILE EXTERNAL_SHA 151|32|role

Seal each run separately and retain its printed SHA externally before assessment.
Files are exclusive-create and private. Do not commit files, hashes or answers.
Packets expose source evidence without incumbent labels or scoring.
The candidate issue mapping is not an independent finding-level review.
"""
import os
import sys
import json
import unittest
from pathlib import Path
from hashlib import sha256
import test_prospective_health as base
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'role-inventory'))
try:
    import test_health_receipt as role
finally:
    sys.path.pop(0)
from test_offline_pairs import export

need=base.need


def provisional(owner,run):
    for mod,pin in ((base,'80fcb8497d4b6c3f57043f2398aecdc911bb3437f0b308029259a769de6c202c'),
                    (role,'9a0ac373874c4a10d0607f7a361e99e3219a067b0755c3ec66798e92356726f5')):
        base.inv.pinned(Path(mod.__file__),pin)
    original=base.record(base.freeze(),owner,run)
    outside=None
    if owner==role.s.INDEX[0]:
        outside=role.introduction()
        need(outside['owner']==owner and outside['scope']=='outside frozen 115','role scope')
    return base.encode(dict(original_sha256=sha256(original).hexdigest(),input=json.loads(original),
                            outside_introduction=outside))


def seal(path,data):
    pin=base.create(path,data)
    os.chmod(path,0o400)
    base.check(path,pin,data)
    return pin


def verified(owner,run,path,pin):
    raw=provisional(owner,run)
    base.check(path,pin,raw)
    return json.loads(raw)


def verify_sources(scope,health,justice):
    need(base.digest(scope)==base.SCOPE_PIN,'frozen scope')
    docs={}
    for uid in (base.AUTH,base.CONDITION):
        row=scope['questions'][uid]
        spec=scope['alternatives'][uid]
        need(row['alternative']==base.digest(spec) and
             all(row[k]==spec[k] for k in ('episode','day','question','stage')),'scope mismatch')
        if uid==base.AUTH:
            pair=[health[k] for k in ('action','caveat')]
            need(len(spec['sources'])==len(pair) and all(
                d['access']=='offline' and {k:d[k] for k in ref}==ref and
                base.catalog.gate.excerpt_pin(d['excerpt'])==ref['excerpt_sha256']
                for d,ref in zip(pair,spec['sources'])),'Health evidence mismatch')
            need(pair[0]['event']==uid and pair[0]['date']==row['day'] and
                 pair[1]['event']=='PL119-44' and pair[1]['date']>row['day'],'authorization stage')
            docs['151']=pair
        else:
            need(set(justice)=={x['stage'] for x in spec['sources']},'incomplete floor chain')
            chain=[]
            for ref in spec['sources']:
                d=justice[ref['stage']]
                need(d['id']==uid and d['stage']==ref['stage'] and d['original_link_only']==ref['url']
                     and d['label']==ref['locator'] and sha256(d['excerpt'].encode()).hexdigest()==ref['excerpt_sha256']
                     and d['archive_sha256']==spec['source_pin'],'floor evidence mismatch')
                chain.append(dict(ref,excerpt=d['excerpt']))
            docs['32']=chain
    return docs


def evaluate(data):
    original=data['input']
    owner=original['owner']
    scope=original['source_frame']
    need(base.digest(original)==data['original_sha256'] and original['owner_ledger'] is None
         and original['eligibility'] is None,'unexpected prior decision')
    docs=verify_sources(scope,export('Health'),base.justice.documents(*base.justice.sources()))
    separate=data['outside_introduction']
    if separate is not None:
        need(owner==role.s.INDEX[0] and separate==role.introduction(),'unsupported introduction')
        docs['role']=[{k:separate[k] for k in ('key','stage','day','url','locator','heading','excerpt',
                         'span','metadata','metadata_field','metadata_label','identity_basis','receipt')}]
    review={}
    for key,uid in [('151',base.AUTH),('32',base.CONDITION)]:
        a=scope['alternatives'][uid]
        review[key]=dict(action=uid,source_context='reviewable',scope='candidate mapping only',
                         material_question=a['review'],limit=a['limit'],
                         withheld=scope['questions'][uid]['holds'])
    result=dict(scope=base.SCOPE_PIN,questions=len(scope['questions']),review=review,
                remaining_unassessed=len(scope['questions'])-len(review),
                outside_role='introduction_only' if separate else 'unknown',
                owner_participation=None,lead_selection='withheld',comparison=None)
    return result,docs


def packet(docs,key):
    need(key in ('151','32','role'),'unknown control')
    return dict(task='What does this record establish, which stage does it concern, and what remains unproven?',
                availability='retained' if key in docs else 'unknown',sources=docs.get(key,[]))


class Gate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=[json.loads(provisional(o,'trial')) for o in (role.s.F,role.s.M)]

    def test_separation(self):
        a,b=self.d
        x,p=evaluate(a)
        y,q=evaluate(b)
        self.assertEqual(x['review'],y['review'])
        self.assertEqual(x['questions'],115)
        self.assertEqual(x['remaining_unassessed'],113)
        self.assertEqual(x['lead_selection'],y['lead_selection'])
        self.assertIsNone(x['comparison'])
        self.assertEqual(packet(q,'role')['availability'],'unknown')
        self.assertEqual(packet(p,'role')['sources'][0]['stage'],'IH')
        self.assertEqual(packet(p,'151'),packet(q,'151'))
        self.assertEqual(packet(p,'32'),packet(q,'32'))
        with self.assertRaises(ValueError): evaluate(dict(b,outside_introduction=a['outside_introduction']))
        x2,_=evaluate(dict(a,outside_introduction=None))
        self.assertEqual(x2,y)

    def test_negative(self):
        d=self.d[0]['input']['source_frame']
        pair=export('Health')
        chain=base.justice.documents(*base.justice.sources())
        for field,value in [('date','2025-06-04'),('excerpt','funds delivered'),('event',base.AUTH)]:
            with self.assertRaises(ValueError):
                verify_sources(d,dict(pair,caveat={**pair['caveat'],field:value}),chain)
        for bad in [dict(chain,offer=chain['base']),dict(chain,decision=chain['resume']),
                    {k:v for k,v in chain.items() if k!='print'}]:
            with self.assertRaises(ValueError): verify_sources(d,pair,bad)

    def test_files(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/'trial'
            raw=base.encode(self.d[0])
            pin=seal(f,raw)
            self.assertEqual(verified(role.s.F,'trial',f,pin),self.d[0])
            with self.assertRaises(FileExistsError): seal(f,raw)
            for owner,run in [(role.s.M,'trial'),(role.s.F,'changed')]:
                with self.assertRaises(ValueError): verified(owner,run,f,pin)


if __name__=='__main__':
    args=sys.argv[1:]
    if len(args)==4 and args[0]=='seal':
        print(seal(Path(args[3]),provisional(*args[1:3])))
    elif (len(args)==5 and args[0]=='check') or (len(args)==6 and args[0]=='packet'):
        result,docs=evaluate(verified(args[1],args[2],Path(args[3]),args[4]))
        print(json.dumps(result if args[0]=='check' else packet(docs,args[5]),sort_keys=True))
    else:
        sys.exit(__doc__)
