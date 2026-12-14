"""Mark-free source audit only. python -B -m unittest test_section_scope
Held out from the last two examples, not unseen by the operator.
No admission without separately adjudicated provision and limit.
"""
import json
import unittest
from dataclasses import dataclass, replace
from hashlib import sha256
from xml.etree import ElementTree
from independence import HERE, catalog, check, read
import oversight

DESIGN = """Held out from the prior dual-link examples only. Fixed before this replay.
Health H.R.3123 §2 -> veterans benefit routing.
Justice H.R.3019 §2 -> government oversight inspection mandate.
Immigration S.5 §2 -> public safety offense-based custody conditions.
Infrastructure H.R.4553 Roll 233 -> dedicated health spending.
Pass only an explicit operative duty, condition or recipient in exact question-stage text. No title, possible use, role, later version or parent inheritance. Require independent issue-specific adjudication of that same provision and limitation for final admission. No borrowing earlier comprehension checks. A single action key regardless of links. Compare target keyword in short title against operative support. Negatives: oversight means inspection happened, offense creates criminal penalty, generic spending implies earmark, swapped action or wrong stage. Preserve holds.
"""


@dataclass(frozen=True)
class Link:
    action: str
    stage: str
    lens: str
    locator: str
    body: str
    limit: str
    supported: bool


def pinned(path, digest):
    raw = path.read_bytes()
    check(sha256(raw).hexdigest()==digest,'source drift')
    return raw


def cases():
    check(sha256(DESIGN.encode()).hexdigest()=='dccbbbacddc2632ec1578ea19162871231cf601a07afd3f725eaf505826c2cff','design')
    docs = HERE.parents[1]/'docs'
    health = docs/'editorial/shared_candidates/house_119_health_20260916/generated'
    actions = json.loads(pinned(health/'shared_action_core.json',
        'ca7859adbc775e0844bb17aadcf0b25a392b2ccfa1590c8f9ae86e92147880e3'))['actions']
    key = 'house:119:2:50'
    a, = [r for r in actions if r['action_id']==key]
    src, = [t for t in a['operative_meaning_source_identities'] if t['source_id']=='govinfo:hr3123eh']
    check((a['exact_action_identity'],a['action_date'],a['exact_question'],a['chamber_outcome'],
           src['source_id'],src['text_version'])==(key,'2026-02-02',
           'On Motion to Suspend the Rules and Pass, as Amended','Passed','govinfo:hr3123eh','EH'),'passage')
    # Independent XML, not a byte-equivalence assertion about the candidate capture.
    h = '8598c6f2bdfbafe70cd764fdb3ae04baf139037864b0f43658e9fdc76d39ddaa'
    path, = docs.rglob(h+'_BILLS-119hr3123eh.xml')
    bill = ElementTree.fromstring(pinned(path,h))
    clean = lambda e:' '.join(' '.join(e.itertext()).split())
    check(bill.get('bill-stage')=='Engrossed-in-House' and bill.findtext('.//legis-num')=='H. R. 3123'
          and clean(bill.find('.//attestation')).startswith('Passed the House of Representatives February 2, 2026.'),'stamp')
    sec, = [clean(e) for e in bill.findall('./legis-body/section') if e.findtext('enum')=='2.']
    check(sha256(sec.encode()).hexdigest()=='15e1f02fbe5696f847549ff85a3a6197a108a553dc7bfea63f2a841a86a3d9c9'
          and 'one-year period' in sec and 'unless the estate will escheat' in sec,'payment')
    j = oversight.verify(oversight.packet())
    s = catalog()['202523']
    check(j.digest()==oversight.REVIEW[1] and s.digest()=='4effa4aaec539a718eddc0491d1d395fadd6b699ecf220e8b710616a4c92e4ce','anchors')
    check('shall conduct periodic inspections' in j.wording and 'does not include' in j.wording,'inspection')
    check('assault of a law enforcement officer' in s.wording and 'is inadmissible under' in s.wording
          and 'shall issue a detainer' in s.wording,'detainer')
    q = json.loads(pinned(HERE.parent/'eight/proof.json',
        'b0ba7a35fe4709be3642d546d5481165eb79a475517b7b01c34fda4225711235'))['2025233']
    row = json.loads(pinned(HERE.parent/'accounts/audit.json',
        'e94940bce51c21cb996d3aefc24ae4230892110bc5cc5e68327e10b11ee0c468'))[2]
    check(row['roll']=='2025233' and row['operative_line_match']=='held_no_numbered_print'
          and q['printed']=='29' and q['result']=='rejected' and q['offer_page']=='H3817','offer')
    return [
        Link(key,'EH','veterans benefits','HR3123 §2',sec,'Award before death, unpaid pension, priority and estate exceptions. Effective for deaths on or after enactment.',True),
        Link('house:118:2:220',j.stage,'government oversight',j.locator,j.wording,'Excludes residential re-entry centers. No completed inspection established by this duty.',True),
        Link('house:119:1:23',s.stage,'public safety',s.locator,s.wording,'Listed inadmissibility plus offense condition. Custody provision, no new criminal penalty established.',True),
        Link('house:119:1:233','offered','dedicated health spending','HR4553 No. 29 H3817',q['offered_sha256'],'Numbered line unverified. No dedicated health allocation established.',False)]


def disposition(item, frozen, independent):
    if frozen.get(item.action)!=item or not item.supported:
        return 'held'
    return 'reviewed' if item in independent else 'pending'


class Scope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items=cases()
        cls.index={r.action:r for r in cls.items}

    def test_boundaries(self):
        self.assertEqual(len(self.index),4)
        self.assertEqual([disposition(x,self.index,set()) for x in self.items],['pending']*3+['held'])
        title=read('s5.json','aa6a7a6aef754eb537b5a8eb509b59bd7b01fa43e83af2699a61e61c9504adaf')['clerk']['header'][3]
        self.assertEqual(title,'Laken Riley Act')
        self.assertNotIn('assault',title.lower())
        self.assertIn('assault',self.items[2].body)

    def test_synthetic_review_only(self):
        a,b,c,d=self.items
        fake={a,d}
        self.assertEqual([disposition(x,self.index,fake) for x in self.items],['reviewed','pending','pending','held'])
        for bad in [replace(a,stage='ENR'),replace(a,action=b.action),replace(a,body=a.body[:-1]),
                    replace(b,lens='completed inspection'),replace(c,lens='criminal penalty'),
                    replace(d,supported=True),replace(c,limit='')]:
            self.assertEqual(disposition(bad,self.index,{bad}),'held')
        self.assertEqual(len({x.action for x in self.items+self.items}),4)
