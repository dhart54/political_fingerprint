"""Local only. Python 3.11+, beside test_action_export.py.
python -B test_coverage_report.py --examples NEW_DIRECTORY
python -B test_coverage_report.py OWNER DIRECTORY SCOPE_SHA256
Each directory contains the exporter's trusted.json and stripped.json plus
scope.json. Supply the scope pin independently. Bind it to the exact trusted
manifest, owner, edition, lane boundaries and episode assignments before use.
A root analyst must attest the cutoff, completeness per lane, canonical action
and episode IDs, ownership receipts, source and disposition proofs. Generating
examples only demonstrates format. Hashes alone cannot verify any such facts.
Issue counts are action/area pairs. Only explicitly unjoined pairs enter work
items. Rotate by area within an owner so a large area cannot fill every first
slot. Each episode is processed once with all its open pairs. No scoring.
"""
from collections import Counter, defaultdict
from datetime import date
import json
from pathlib import Path
import sys
import unittest
from test_action_export import F, M, export, pin, check, token, STATES

EXAMPLE = pin('synthetic two-owner contract v1')
FILES = ('trusted','stripped','scope')


def report(owner, trusted, docs, scope, scope_pin):
    check(pin(scope)==scope_pin and set(scope)=={
        'owner','edition','trusted_sha256','cutoff','boundaries','episodes','mode'})
    check(scope['owner']==owner and scope['edition']==trusted['edition']
          and scope['trusted_sha256']==pin(trusted) and set(scope['boundaries'])==set(docs)
          and all(token(v) for v in scope['boundaries'].values())
          and scope['mode']==('synthetic' if scope['edition']==EXAMPLE else 'private'))
    data = export(owner,trusted,docs)
    cutoff = date.fromisoformat(scope['cutoff'])
    episodes = {}
    for x in scope['episodes']:
        check(set(x)=={'action','role','episode'} and all(token(v) for v in x.values()))
        k = (owner,x['action'],x['role'])
        check(episodes.setdefault(k,x['episode'])==x['episode'])
    check(episodes.keys() <= {a['key'] for a in data['actions']})
    groups = defaultdict(list)
    areas = defaultdict(Counter)
    missing = []
    for a in data['actions']:
        check(date.fromisoformat(a['day'])<=cutoff)
        pending = {}
        for area, review in (a['issues'] or {}).items():
            areas[area][review['state']] += 1
            if review['state']=='unjoined':
                pending[area] = review['proof']
        if pending:
            if a['key'] not in episodes:
                missing.append(a['key'])
                continue
            groups[episodes[a['key']]].append(dict(key=a['key'],stage=a['stage'],day=a['day'],
                receipt=a['receipt'],source=a['source'],unjoined=pending))
    queue = None
    if 'issues' in docs:
        queue = []
        by_area = defaultdict(list)
        for episode, rows in sorted(groups.items(),reverse=True):
            for area in sorted({i for r in rows for i in r['unjoined']}):
                by_area[area].append(episode)
        used = set()
        while len(used)<len(groups):
            for area, ids in sorted(by_area.items()):
                while ids and ids[-1] in used:
                    ids.pop()
                if ids:
                    episode = ids.pop()
                    used.add(episode)
                    queue.append(dict(owner=owner,edition=data['edition'],episode=episode,
                                      turn=area,actions=groups[episode]))
    return dict(schema='coverage-v1',mode=scope['mode'], owner=owner,edition=data['edition'],
        scope_sha256=scope_pin,cutoff=scope['cutoff'],boundaries=scope['boundaries'],
        lanes=data['lanes'], observed_actions=len(data['actions']) if set(docs)-{'issues'} else None,
        mapped_episodes=len(set(episodes.values())) if episodes else None,
        issue_pairs={area:{state:c[state] for state in STATES} for area,c in areas.items()}
                    if queue is not None else None,
        unjoined_missing_episode=missing if queue is not None else None, queue=queue)


def example(owner):
    # All identifiers, statuses and receipts below are test vectors only.
    def action(n):
        return dict(action='house:119:1:'+str(n),role='house_question',stage='fixture',
                    day='2025-01-10',source=pin(['fixture',n]),receipt=pin([owner,n]))
    def link(n,area,state):
        return dict(action(n),issue=area,state=state,proof=pin([owner,n,area,state]))
    rows = [action(n) for n in range(9001,9007)]
    links = [link(9001,'Health','unjoined'),link(9001,'Justice','held'),
             link(9002,'Immigration','unjoined'),link(9003,'Justice','certified'),
             link(9004,'Health','unavailable'),link(9005,'Health','unjoined')]
    if owner==M:
        rows = rows[:3]
        links = [link(9001,'Health','certified'),link(9002,'Justice','unjoined'),
                 link(9003,'Justice','held')]
    def lane(records,coverage):
        return dict(owner=owner,edition=EXAMPLE,coverage=coverage,rows=records)
    docs = dict(numbered=lane(rows+[rows[0]],'complete' if owner==F else 'bounded'),
                issues=lane(links+[links[0]],'bounded'))
    if owner==F:
        docs['formal']=lane([],'complete')
    trusted = dict(owner=owner,edition=EXAMPLE,pins={k:pin(v) for k,v in docs.items()})
    scope = dict(mode='synthetic',owner=owner,edition=EXAMPLE,trusted_sha256=pin(trusted),
                 cutoff='2025-01-10',boundaries=dict(numbered='fixture-9001-9006',
                 issues='fixture-reviewed-pairs'),episodes=[
                     dict(action=r['action'],role=r['role'],episode='example-'+str(max(1,n)))
                     for n,r in enumerate(rows)])
    if owner==F:
        scope['boundaries']['formal']='fixture-empty-sponsor-list'
    return trusted,docs,scope


def run(owner,inputs):
    return report(owner,*inputs,pin(inputs[2]))  # fixtures only


def encode(obj):
    return json.dumps(obj,sort_keys=True,indent=2)+'\n'


class Coverage(unittest.TestCase):
    def test_joint(self):
        a=run(F,example(F))
        self.assertEqual((a['observed_actions'],a['mapped_episodes']), (6,5))
        self.assertEqual([len(q['actions']) for q in a['queue']],[2,1])
        self.assertEqual(a['queue'][0]['actions'][0]['unjoined'].keys(),{'Health'})
        self.assertEqual(a['lanes']['issues']['actions_without_review'],1)
        self.assertEqual(a['lanes']['formal']['denominator'],0)
        self.assertIsNone(a['lanes']['committee']['observed'])
        b=run(M,example(M))
        self.assertEqual([r['key'][1] for q in b['queue'] for r in q['actions']],['house:119:1:9002'])
        self.assertIsNone(b['lanes']['numbered']['denominator'])
        self.assertIsNone(b['lanes']['formal']['observed'])

    def test_binding(self):
        t,d,s=example(F)
        with self.assertRaises(ValueError):
            report(M,t,d,s,pin(s))
        with self.assertRaises(ValueError):
            report(F,t,d,dict(s,cutoff='2026-01-01'),pin(s))
        with self.assertRaises(ValueError):
            run(F,(t,d,dict(s,episodes=s['episodes']+[dict(s['episodes'][0],episode='other')])))
        s['episodes'].pop(0)
        self.assertEqual(len(run(F,(t,d,s))['unjoined_missing_episode']),1)
        del d['issues'], t['pins']['issues'], s['boundaries']['issues']
        s['trusted_sha256']=pin(t)
        self.assertIsNone(run(F,(t,d,s))['queue'])

    def test_rotation(self):
        t,d,s=example(F)
        s['episodes'][1]['episode']='example-9'
        self.assertEqual([r['turn'] for r in run(F,(t,d,s))['queue']],
                         ['Health','Immigration','Health'])


if __name__=='__main__':
    if sys.argv[1]=='--examples':
        root=Path(sys.argv[2])
        root.mkdir()
        for owner in (F,M):
            folder=root/owner
            folder.mkdir()
            inputs=example(owner)
            for name,obj in zip(FILES,inputs):
                (folder/(name+'.json')).write_text(encode(obj))
            print(owner,pin(inputs[2]))
    else:
        owner,folder,expected=sys.argv[1:]
        files=[json.loads((Path(folder)/(name+'.json')).read_bytes()) for name in FILES]
        print(encode(report(owner,*files,expected)),end='')
