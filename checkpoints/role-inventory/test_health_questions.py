"""Offline candidate audit, not attribution. Run python -B -m unittest test_health_questions.
python -B test_health_questions.py emits only question-level audit fields.
Historical captures with different hashes are never substituted. Later status
IDs are diagnostic only. Floor labels do not authorize member credit.
"""
import base64
import io
import json
import unittest
from collections import Counter
from zipfile import ZipFile
from test_health_coverage import inv, scope, MAP, CORE, INDEX

ROOT = inv.HERE.parent
QUESTION = 'On Agreeing to the Amendment'


def snapshot():
    root = ROOT.parent/'docs/editorial/shared_candidates/house_119_health_20260916/generated'
    actions = json.loads(inv.pinned(root/'shared_action_core.json',CORE))['actions']
    episodes = {x['action_id']:x['episode_id'] for x in
                json.loads(inv.pinned(root/'shared_issue_mapping.json',MAP))['action_mappings']}
    selected = [a for a in actions if a['legislative_stage']=='amendment']
    inv.check(inv.digest(inv.enc(sorted(a['action_id'] for a in selected)))==
              'f0780462a3a1732f1e1e0176ceb0886634b28c298b6290e3528a41954e1d80f1','scope')
    raw = base64.b64decode((ROOT/'bootstrap/amendment-index-public.zip.base64').read_bytes())
    inv.check(inv.digest(raw)=='cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e','index')
    with ZipFile(io.BytesIO(raw)) as archive:
        headers = json.loads(archive.read('clerk.json'))
        routes = json.loads(archive.read('official_routes.json'))
    return selected,episodes,headers,routes


def bind(a, parent, h, r):
    session,roll = a['session'],a['roll']
    key = a['action_date'][:4]+str(roll)
    src, = a['action_outcome_source_identities']
    inv.check(a['legislative_stage']=='amendment' and a['exact_question']==QUESTION
              and a['action_id']==a['exact_action_identity']==f'house:119:{session}:{roll}'
              and src['source_id']==f'clerk:119:{session}:{roll}'
              and src['source_type']=='house_clerk_roll_call','wrong stage')
    if h is None and r is None:
        return 'core only'
    inv.check(h and r and h['roll_key']==f'119-{session}:{roll}'
              and h['official_xml_measure']=='H R '+parent.removeprefix('119hr')
              and r['measure']==parent and r['roll']==key and r['recorded']==a['action_date']
              and r['descriptor']==h['amendment_author'] and r['xml_sha']==h['xml_sha256']
              and h['official_question']==r['question']==QUESTION,'route conflict')
    return 'same hash' if src['raw_sha256']==r['xml_sha'] else 'different capture hash'


def audit():
    bills = scope()
    selected,episodes,headers,routes = snapshot()
    out = {}
    for a in selected:
        key = a['action_date'][:4]+str(a['roll'])
        e = episodes[a['action_id']].split(':')
        parent = '119'+(e[1] if e[0]=='episode' else e[2])
        inv.check(parent in bills and key not in out,'parent')
        hits = [r for r in routes if r['roll']==key]
        inv.check(len(hits)<=1,'duplicate')
        r = hits[0] if hits else None
        capture = bind(a,parent,headers.get(key),r)
        out[key] = dict(parent=parent,capture=capture,outcome=a['chamber_outcome'],
                        amendment_route=r['amendment'] if r else None,
                        floor='unknown',formal='unknown')
    # Separate checks against the later archived status, never a cutoff census.
    records = list(map(json.loads,inv.pinned(inv.HERE/'records.ndjson',INDEX).splitlines()))
    farm = inv.archive({r['key']:dict(measure=r['key'],status_sha=r['sha256'])
                        for r in records if r['kind']=='bill'})['119hr7567']
    for key,who in [('2026145','C001087'),('2026146','G000576'),('2026151','S001224')]:
        item = out[key]
        node, = [n for n in farm.findall('amendments/amendment') if inv.code(n)==item['amendment_route']]
        text = node.findtext('latestAction/text')
        inv.check(item['parent']==inv.code(node.find('amendedBill'))=='119hr7567'
                  and node.findtext('sponsors/item/bioguideId')==who and who not in inv.PROFILES
                  and node.findtext('latestAction/actionDate')=='2026-04-30'
                  and '(Roll no. '+key[4:]+')' in text and item['outcome']+' by recorded vote' in text,
                  'status conflict')
        item['formal']='other sponsor in later snapshot'
    controls = json.loads(inv.pinned(ROOT/'role-controls/observations.json',
        'c606ca9debbe43fecc076b8338050ba0a6e0a59ba2cf8cf2399369e2fe20e4ca'))
    for c in inv.controls():
        key = c.get('roll')
        if key not in out:
            continue
        obs = controls[key]
        r, = [r for r in routes if r['roll']==key]
        inv.check(c['stage']==r['amendment'] and c['day']==r['recorded']
                  and all(c[k]==r[k] for k in ('measure','page','part','printed','report'))
                  and obs['postponed'] and obs['redesignated'] and obs['field']=='floor_declaration'
                  and obs['role_label']=='Massie of Kentucky' and c['member_id'] is None,'desk')
        out[key]['floor']='desk declaration, ID held'
        out[key]['text_match']=obs['floor_body_sha256']==obs['report_body_sha256']
    for x in map(json.loads,inv.pinned(inv.PREV/'joined.ndjson',inv.JOINED).splitlines()):
        if x['roll'] in out:
            item = out[x['roll']]
            inv.check(x['amendment_inherited']==item['amendment_route'] and
                      x['presentation']=='direct' and x['measure']==item['parent'],'presentation')
            item['floor']=x['presenter']
    offers = inv.pinned(ROOT/'hr7567-offers/questions.ndjson',
        '12c0bf4161315c3709bda61ddebeeb28c716e7a7ddbafb2a2a71bd89c17ebbff')
    row, = [x for x in map(json.loads,offers.splitlines()) if x['frozen']['roll']=='2026146']
    inv.check(row['frozen']['amendment']==out['2026146']['amendment_route']
              and row['recorded_result']==out['2026146']['outcome'],'overnight offer')
    out['2026146']['floor']=row['presenter']
    eight = inv.pinned(ROOT/'eight/actions.ndjson',
        'c3b1a2bdf07c4a54b7af0188bf48c47f1006033e87417a29a62f89fc4faaa64c')
    for x in map(json.loads,eight.splitlines()):
        if x['roll'] in out:
            item = out[x['roll']]
            inv.check(x['amendment_id_inherited']==item['amendment_route']
                      and x['measure']==item['parent'] and x['recorded_result']=='rejected'
                      and item['outcome']=='Failed','distinct offer')
            item['floor']=x['presenter']
    pkg = json.loads(inv.pinned(ROOT/'en-bloc/proof.json',
        'e712716d68ee54bd51f29c3cd6a225e69912037511728b48547e314d77c9ee56'))['2025180']
    inv.check('as the designee of Chairman COLE' in pkg['designation']
              and '1, 14, 15, 19, 25, 28, and 32' in pkg['designation']
              and pkg['result']=='So the en bloc amendments were agreed to.'
              and out['2025180']['outcome']=='Agreed to','package')
    out['2025180']['floor']='Carter as designee, one package'
    return out


class Health(unittest.TestCase):
    def test_partition(self):
        rows = audit()
        self.assertEqual(len(rows),25)
        self.assertEqual(len({x['parent'] for x in rows.values()}),10)
        self.assertEqual(Counter(x['capture'] for x in rows.values()),
                         {'same hash':9,'different capture hash':13,'core only':3})
        self.assertEqual(Counter(x['outcome'] for x in rows.values()),{'Failed':19,'Agreed to':6})
        self.assertEqual(sum(x['formal']=='unknown' for x in rows.values()),22)
        self.assertEqual(sum(x['floor']=='unknown' for x in rows.values()),16)
        self.assertEqual([rows[k]['text_match'] for k in ('2026243','2026244')],[False,True])

    def test_no_substitution(self):
        actions,_,headers,routes = snapshot()
        a, = [x for x in actions if x['action_id']=='house:119:2:244']
        r, = [x for x in routes if x['roll']=='2026244']
        h = headers['2026244']
        for args in [(a,'119hr7567',h,r),(a,'119hr8595',headers['2026243'],r),
                     (dict(a,legislative_stage='final_passage'),'119hr8595',h,r)]:
            self.assertRaises(ValueError,bind,*args)


if __name__=='__main__':
    print(json.dumps(audit(),sort_keys=True))
