"""Private lookup, Python 3.11+. No census file, profile or mark inputs.
python -B test_amendment_eligibility.py house:118:1:259 [print|offer|voice|question|decision]
python -B test_amendment_eligibility.py --summary
Use Guard.lookup with all observed constraints when joining a preview.
Only inspect() can retrieve text. Never resolve by parent, label or next roll.
"""
import json
from pathlib import Path
import re
import sys
import unittest

import test_shared_amendments as shared
from test_shared_amendments import join, check, retained, existing

HEAD='63866805d7c4a6c375088d6cbfc50d2c4738c24d'
SHARED='baa14b9037ba6e87869d9b2078c3e2910ece135559229683268638fab55d32db'
INVENTORY='671913c08f1ee5e7ce82350aa73d9949ea99d1f3b317d417b749be0282f624a7'
STAGE='recorded_amendment'
FIELDS=('measure','date','question','version','result')
MESSAGES={
    'local':'Local evidence is available for the listed stages only.',
    'archive_only':'The recorded outcome is corroborated. Amendment wording is unavailable offline.',
    'held':'The question is indexed. Its recorded outcome remains unverified.',
    'unmatched':'No exact receipt in this catalog. The outcome is unknown.',
    'wrong_stage':'This request does not identify a recorded amendment decision.',
    'identity_conflict':'The requested details conflict with the exact action.',
    'outside_scope':'Outside the retained House sessions or roll range.',
}


def build():
    check(join.pin(Path(shared.__file__).read_bytes())==SHARED,'shared edition')
    inventory=retained.inventory()
    check(existing.digest(inventory)==INVENTORY,'archive edition')
    screen=shared.route()
    rows={}
    for item in screen('Evidence')['open']:
        uid=item['id']
        detail=screen('Evidence',uid)
        local={k:v['control'] for k,v in detail['sources'].items() if v['state']=='local'}
        result=cite=None
        if 'decision' in local:
            d=screen('Evidence',uid,local['decision'])
            text=d['excerpt']['result']
            match=re.fullmatch(r'So the amendment was (agreed to|rejected)\.',text)
            result=match[1] if match else text
            check(result in ('rejected','agreed to') and d['id']==uid and
                  d['decision_date']==detail['date'] and d['stage']=='decision','bad disposition')
            cite=(d['original_link_only'],d['locator'])
        check(uid not in rows and (result or not local),'ambiguous local route')
        rows[uid]=dict(measure=detail['parent'],date=detail['date'],question=detail['question'],
                       version=detail['version'],result=result,cite=cite,local=local)
    for lane in ('hr4665','stage-verifier'):
        for line in retained.read(lane+'/accepted.ndjson').splitlines():
            a=json.loads(line)
            k=a.get('roll') or a['frozen']['roll']
            e=inventory[k]
            uid=e['id']
            q=a.get('recorded') or a['question']
            src=a['sources']['record_url']
            part,report=re.fullmatch(r'part ([A-Z]) of House Report (\d+-\d+)',q['citation']).groups()
            check(uid not in rows and e['lane']==lane and q['result']==e['result']
                  and q['roll']==uid.split(':')[-1] and '/CREC-'+e['date']+'/' in src,
                  'archive conflict')
            rows[uid]=dict(measure=e['measure'],date=e['date'],question=e['question'],
                           version=report+' '+part+q['number'],result=e['result'],
                           cite=(src,q['result_page']),local={})
    for e in inventory.values():
        check(all(e[f]==rows[e['id']][f] for f in ('measure','date','question','result')),
              'cross-lane conflict')
    check(len(rows)==49 and all(r['question']==join.six.QUESTION for r in rows.values()),
          'unexpected coverage')
    return rows,screen


class Guard:
    def __init__(self):
        self._rows,self._screen=build()

    def lookup(self,uid,*,stage=STAGE,**observed):
        check(set(observed)<=set(FIELDS),'unexpected constraint')
        def reply(state,row=None):
            row=row or {}
            local=list(row.get('local',{}))
            missing=[s for s in shared.ORDER if s not in local]
            needs=['review_operative_text_and_scope','independent_owner_role_receipt',
                   'same_edition_selection_and_editorial_permission']
            if 'print' in missing or 'offer' in missing:
                needs.insert(0,'authenticate_missing_text')
            if not row.get('result'):
                needs.insert(0,'verify_recorded_decision')
            return dict(state=state,explanation=MESSAGES[state],
                        id=uid if row else None,
                        facts={f:row[f] for f in FIELDS} if row else None,
                        decision_citation=row.get('cite'),local=local,unavailable_locally=missing,
                        chamber_outcome_eligible=bool(row.get('result')),
                        text_review_ready=bool(row.get('result') and {'print','offer'}<=set(local)),
                        personal_vote=None,role=None,policy_inference=False,profile_eligible=False,
                        required_before_profile_review=needs)
        m=re.fullmatch(r'house:(118|119):([12]):([1-9][0-9]{0,2})',uid if type(uid) is str else '')
        if not m or int(m[3])>join.gate.WIDTH[(int(m[1])-118)*2+int(m[2])-1]:
            return reply('outside_scope')
        if stage!=STAGE or observed.get('question',join.six.QUESTION)!=join.six.QUESTION:
            return reply('wrong_stage')
        row=self._rows.get(uid)
        if row is None:
            # Known rule, passage or concurrence controls are different instruments.
            from test_question_admission import CONTROL
            return reply('wrong_stage' if uid in CONTROL else 'unmatched')
        if any(v is None or row[f]!=v for f,v in observed.items()):
            return reply('identity_conflict')
        if not row['result']:
            return reply('held',row)
        return reply('local' if row['local'] else 'archive_only',row)

    def inspect(self,uid,source,**constraints):
        check(source in shared.ORDER,'unsupported source type')
        view=self.lookup(uid,**constraints)
        if source not in view['local']:
            message=view['explanation']
            if view['state']=='local':
                message=self._screen('Evidence',uid)['sources'][source]['reason']
            return dict(state=view['state'],source=source,document=None,reason=message)
        control=self._rows[uid]['local'][source]
        doc=self._screen('Evidence',uid,control)
        check(doc['id']==uid and doc['stage']==source and doc['packet_sha256']==shared.PACKET
              and doc['decision_date']==view['facts']['date'] and not doc['live_opened'],'source drift')
        # No navigation to other records through a scoped lookup.
        return dict(state='local',source=source,document={k:v for k,v in doc.items() if k!='open'})

    def summary(self):
        views=[self.lookup(uid) for uid in self._rows]
        verified=sum(v['chamber_outcome_eligible'] for v in views)
        check(verified==47,'root-attested outcome count changed')
        return dict(source_head=HEAD,root_reported=dict(scope=634,verified=47,unknown=587),
                    census_replayed_here=False,catalog=len(views),verified=verified,
                    catalog_held=sum(v['state']=='held' for v in views),
                    archive_only=sum(v['state']=='archive_only' for v in views),
                    local={k:sum(k in v['local'] for v in views) for k in shared.ORDER},
                    all_five=sum(not v['unavailable_locally'] for v in views),
                    personal_coverage=None)


class Eligibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.guard=Guard()

    def test_partition_and_source_scope(self):
        g=self.guard
        s=g.summary()
        self.assertEqual((s['catalog'],s['verified'],s['archive_only'],s['catalog_held']),(49,47,39,2))
        self.assertEqual(s['local'],dict(print=7,offer=8,voice=5,question=5,decision=8))
        self.assertEqual(s['all_five'],5)
        for uid in g._rows:
            v=g.lookup(uid)
            self.assertFalse(v['profile_eligible'] or v['policy_inference'])
            self.assertIsNone(v['personal_vote'])
            self.assertIsNone(v['role'])
            if v['state']=='archive_only':
                self.assertTrue(v['decision_citation'])
                self.assertFalse(v['local'] or v['text_review_ready'])
                self.assertIsNone(g.inspect(uid,'offer')['document'])

    def test_preview(self):
        g=self.guard
        for uid,expected in [('house:118:1:463','archive_only'),('house:119:2:145','archive_only'),
                             ('house:118:1:410','held'),('house:118:1:421','held'),
                             ('house:118:1:311','unmatched'),('house:119:1:23','wrong_stage'),
                             ('house:117:1:259','outside_scope'),('house:118:1:0259','outside_scope')]:
            v=g.lookup(uid)
            self.assertEqual(v['state'],expected)
            doc=g.inspect(uid,'print')
            self.assertEqual(doc['reason'],v['explanation'])
            self.assertIsNone(doc['document'])
        uid='house:118:2:214'
        self.assertTrue(g.lookup(uid)['chamber_outcome_eligible'])
        self.assertFalse(g.lookup(uid)['text_review_ready'])
        self.assertIsNone(g.inspect(uid,'print')['document'])
        self.assertEqual(g.inspect(uid,'decision')['document']['excerpt']['result'],'rejected')

    def test_binding(self):
        g=self.guard
        uid='house:118:1:259'
        v=g.lookup(uid,measure='118hr277',version='118-108 A10',date='2023-06-14')
        self.assertTrue(v['text_review_ready'])
        self.assertFalse(v['policy_inference'])
        for change in [dict(stage='enacted'),dict(question='On Passage'),dict(version='118-108 A11'),
                       dict(measure='118hr21'),dict(date='2023-06-15'),dict(result='agreed to')]:
            bad=g.lookup(uid,**change)
            self.assertFalse(bad['facts'] or bad['local'] or bad['decision_citation'])
            self.assertIsNone(g.inspect(uid,'offer',**change)['document'])
        with self.assertRaises(ValueError):
            g.lookup(uid,role_verified=True)
        for kind in shared.ORDER:
            doc=g.inspect(uid,kind)['document']
            self.assertEqual((doc['id'],doc['stage']),(uid,kind))
            self.assertNotIn('open',doc)
        self.assertNotEqual(g.inspect(uid,'offer')['document']['excerpt'],
                            g.inspect('house:118:1:260','offer')['document']['excerpt'])


if __name__=='__main__':
    guard=Guard()
    args=sys.argv[1:]
    check(len(args) in (1,2),'expected question key and optional source')
    output=guard.summary() if args==['--summary'] else (
        guard.lookup(*args) if len(args)==1 else guard.inspect(*args))
    print(json.dumps(output,sort_keys=True,ensure_ascii=False))
