"""All generated records use test identities and fabricated evidence. No real rows."""
from hashlib import sha256
from copy import deepcopy
import json
import unittest
import health
from manifest import Authority, FROZEN, FIELDS, validate, reopen


def encode(doc):
    return json.dumps(doc,sort_keys=True,separators=(',',':')).encode()


def fixture(owner='fixture-A'):
    rows, verified = [], {}
    edition = 'synthetic-v1'
    for i in range(245):
        held = i >= 242
        linked = i < (40 if owner=='fixture-A' else 38)
        action = 'house:119:2:'+str(i-241) if held else 'house:118:1:'+str(i+1)
        row = dict(profile=owner,action=action,measure=None if held else '118hr99999',
                   question=None if held else 'passage',stage=None if held else 'house-passed',
                   areas=None if held else ['health'],proof=dict.fromkeys(FIELDS),
                   state='held' if held else 'linked' if linked else 'reviewed-not-linked')
        rows.append(row)
        if held:
            continue
        for field in ['source']+(['reader'] if linked else [])+(['change','outcome','role'] if i==0 else []):
            key = (edition,owner,action,row['measure'],row['question'],row['stage'],field)
            verified[key] = ('synthetic '+' '.join(key)).encode()
            row['proof'][field] = sha256(verified[key]).hexdigest()
    return dict(profile=owner,edition=edition,questions=rows), verified


def authority(doc):
    return Authority(doc['profile'],sha256(encode(doc)).hexdigest(),synthetic=True)


class Manifest(unittest.TestCase):
    def setUp(self):
        self.doc,self.safe = fixture()

    def test_independent(self):
        for owner,target in [('fixture-A',40),('fixture-B',38)]:
            doc, safe = fixture(owner)
            data, auth = encode(doc),authority(doc)
            rows = validate(data,auth)['questions']
            self.assertEqual(sum(r['state']=='linked' for r in rows),target)
            self.assertEqual(sum(r['state']=='held' for r in rows),3)
            for field in FIELDS:
                self.assertTrue(reopen(data,auth,rows[0]['action'],field,safe))
            self.assertIsNone(reopen(data,auth,rows[1]['action'],'role',safe))
            self.assertIsNone(reopen(data,auth,rows[-1]['action'],'source',safe))

    def test_digest_or_profile_swap(self):
        doc, other = fixture('fixture-B')
        original = encode(self.doc)
        for data, auth in [(original+b' ',authority(self.doc)),(encode(doc),authority(self.doc)),
            (original,Authority('fixture-B',sha256(original).hexdigest(),True)),
            (original,Authority('F000477',sha256(original).hexdigest()))]:
            with self.assertRaises(ValueError):
                validate(data,auth)
        self.assertIsNone(reopen(original,authority(self.doc),'house:118:1:1','role',other))

    def test_reject_even_with_recomputed_hash(self):
        for edit in [dict(profile='fixture-B'),dict(action='house:118:1:2'),dict(stage='enrolled'),
                     dict(stage='senate-passed'),dict(measure='119hr99999'),dict(areas=['unlisted']),
                     dict(state='held'),dict(ballot='forbidden'),dict(action='house:118:1:725')]:
            doc = deepcopy(self.doc)
            doc['questions'][0].update(edit)
            with self.assertRaises(ValueError):
                validate(encode(doc),authority(doc))

    def test_nested_and_duplicate_fields(self):
        self.doc['questions'][0]['proof']['member_choice']='forbidden'
        with self.assertRaisesRegex(ValueError,'schema'):
            validate(encode(self.doc),authority(self.doc))
        data = b'{"profile":"fixture-A","profile":"fixture-A"}'
        with self.assertRaisesRegex(ValueError,'duplicate'):
            validate(data,Authority('fixture-A',sha256(data).hexdigest(),True))

    def test_missing_row_or_wrong_edition(self):
        for doc in [dict(self.doc,edition=FROZEN),dict(self.doc,questions=self.doc['questions'][:-1])]:
            with self.assertRaises(ValueError):
                validate(encode(doc),authority(doc))

    def test_partition(self):
        for i, change in [(-1,dict(action='house:119:2:4')),(0,dict(state='reviewed-not-linked'))]:
            doc = deepcopy(self.doc)
            doc['questions'][i].update(change)
            if i==0:
                doc['questions'][i]['proof']['reader']=None
            with self.assertRaisesRegex(ValueError,'partition'):
                validate(encode(doc),authority(doc))

    def test_wrong_field_or_missing_evidence(self):
        data, auth = encode(self.doc),authority(self.doc)
        key = next(k for k in self.safe if k[-1]=='change')
        self.safe[key]=self.safe[key[:-1]+('outcome',)]
        self.assertIsNone(reopen(data,auth,key[2],'change',self.safe))
        self.assertIsNone(reopen(data,auth,key[2],'change',{}))
        self.assertTrue(reopen(data,auth,key[2],'outcome',self.safe))


class Health(unittest.TestCase):
    def test_substitute(self):
        self.assertEqual(health.compare(health.packet())['instruction_sha256'],
                         'f657a596820e74febdba5ef1240fc174a1c1d651ac135ddda796e46bf0cce0b8')

    def test_wrong_action_or_version(self):
        for key, field, value in [('clerk','header',[]),('floor','passage',['Roll no. 150']),
                                  ('rule','deemed','reported bill'),('eh','version','Public Law 119-44'),
                                  ('print','cover','Rules Committee Print 119-5')]:
            p=health.packet()
            p[key][field]=value
            with self.assertRaises(ValueError):
                health.compare(p)

    def test_changed_title_or_wording(self):
        p=health.packet()
        p['report']['partA'][0]='At the end of title I, add the following:'
        with self.assertRaisesRegex(ValueError,'further amendments'):
            health.compare(p)
        p=health.packet()
        p['print']['page3'][6]='11 (B) in subparagraph (D), by retaining'
        with self.assertRaisesRegex(ValueError,'replacement'):
            health.compare(p)
