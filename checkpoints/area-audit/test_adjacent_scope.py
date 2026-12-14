"""Source-only inquiry. Freeze contiguous procedural and passage controls within
each archive plus the separate Health comparator. Do not add neighboring votes
after inspection. Require an exact decision and its own operative text before
admitting a scope. Keep missing fields, no inferred owner coverage or novelty.
"""
FROZEN={'Health':('2025348','2025349','202611'),
        'Immigration':('2023223','2023224','2023225')}

from copy import deepcopy
from hashlib import sha256
import json
import sys
import unittest

import health_reform as h
import second_episode as i
from area_audit import check

# Run in checkpoints/area-audit with python -B test_adjacent_scope.py [yearRoll]
# The two existing verifiers pin original extracts and their procedural bridges.
# These are chamber questions, never a personal interaction or a finding.
FREEZE='29496df409b5ed2b4f3f01d0d27130edde130859bbe21d73b123b03f4f5ff9b6'


def records(health,immigration):
    x,y=h.verify(health),i.verify(immigration)
    check((x.roll,y.roll)==('2025349','2023225'),'unexpected passage anchors')
    out={}
    def add(key,measure,day,record,stage,body,limit,*proof,field='text',result_only=False):
        clerk=record['clerk']
        check(key not in out and clerk['url']=='https://clerk.house.gov/Votes/'+key,'roll')
        header=clerk['header']
        check(header[0].endswith('H. R. '+measure.split('hr')[1]),'measure')
        evidence=[dict(kind=stage,url=body['url'],excerpt=body[field])]
        for step,name,label in proof:
            evidence.append(dict(kind=label,url=step['url'],excerpt=step[name]))
        if 'question' in record:
            for name in ('question','outcome' if 'outcome' in record else 'result'):
                step=record[name]
                evidence.append(dict(kind=name,url=step['url'],excerpt=step['text']))
        out[key]=dict(area=next(a for a,ids in FROZEN.items() if key in ids),
                      roll=key,measure=measure,date=day,clerk=clerk,
                      question=header[2],disposition=header[-1],stage=stage,
                      text_scope='resulting_print_only' if result_only else 'floor_text',
                      limitation=limit,sources=evidence)

    p=health
    add('2025348',x.measure,x.day,p['recommit'],'motion as read',
        p['ordered'],'The motion as read would send the bill back to Energy and Commerce. '
        'The separately printed instructions about tax credits were not in that motion.',
        (p['material'],'text','separately printed material outside motion'),(p['delay'],'text','postponement'))
    add(x.roll,x.measure,x.day,p,'floor §102, corroborated by EH',p['floor'],
        'Package passage. The exclusion covers specified stop-loss policies for self-insured plans. '
        'Preemption concerns laws preventing insurance against excess or unexpected losses.',
        (p['eh'],'section','EH §102'))
    later=p['later']
    check(later['clerk']['header'][1].startswith('Jan 08, 2026, ') and
          'taxable years beginning after December 31, 2025' in later['section']
          and later['section'].count('before January 1, 2029')==2,'period')
    add('202611','119hr1834','2026-01-08',later,'EH §1',later,
        'Separate passage. The House print extends two credit rules through 2028 for tax years '
        'beginning after December 31, 2025. No separate pre-passage floor text or enactment here.',
        (later,'stamp','EH passage stamp'),field='section',result_only=True)

    p=immigration
    one,two=p['edits']
    check('during the previous year under section 237(a)(2)(G)' in one['offer']['text']
          and 'make publicly available' in one['offer']['text'],'report scope')
    for edit in (one,two):
        check('prevailed by voice vote' in edit['question']['text'],'prior voice stage')
    add('2023223',y.measure,y.day,one,'118-59 part A no. 1 as offered',one['offer'],
        'Annual public report to Congress counts prior-year deportations under this provision '
        'only. Agreement does not document any removal or report delivery.',
        (one['designation'],'text','floor designation'),(p['eh'],'section3','EH §3'))
    add('2023224',y.measure,y.day,two,'118-59 part A no. 2 as offered',two['offer'],
        'The proposed lines 12–14 replacement ended with “convicted of”. It failed. '
        'The House print retained specified admissions. The numbered base lines are not reproduced.',
        (two['designation'],'text','floor designation'),(p['start'],'text','substitute §2'),(p['eh'],'section2','EH §2'))
    add(y.roll,y.measure,y.day,p,'substitute as amended, EH §§2–3',p['reported'],
        'House passage included the reporting provision and retained admissions as well as '
        'convictions. Deportability does not document actual removal.',
        (p['substitute'],'text','floor authority'),(p['start'],'text','substitute §2'),(p['eh'],'section2','EH §2'),(p['eh'],'section3','EH §3'))
    check(set(out)==set(sum(FROZEN.values(),())),'scope changed')
    return out


def retrieve(requests):
    """Resolve exact (yearRoll, measure, stage) references. Reject conflicting aliases."""
    registry=records(h.packet(),i.packet())
    found={}
    for key,measure,stage in requests:
        row=registry.get(key)
        check(row and (measure,stage)==(row['measure'],row['stage']),'wrong action or edition')
        found[key]=row
    return [found[k] for k in sorted(found)]


class Scope(unittest.TestCase):
    def test_freeze_and_retrieval(self):
        from pathlib import Path
        prefix=Path(__file__).read_bytes().split(b'\nfrom copy import',1)[0]
        self.assertEqual(sha256(prefix).hexdigest(),FREEZE)
        rows=records(h.packet(),i.packet())
        keys=[(k,r['measure'],r['stage']) for k,r in rows.items()]
        self.assertEqual(retrieve(keys*3),retrieve(reversed(keys)))
        self.assertEqual(len(retrieve(keys*3)),6)
        motion=rows['2025348']['sources']
        self.assertNotIn('with instructions',motion[0]['excerpt'])
        self.assertIn('with instructions',motion[1]['excerpt'])
        self.assertIn('outside motion',motion[1]['kind'])
        self.assertEqual(len({r['measure'] for r in rows.values()}),3)
        self.assertEqual([k for k,r in rows.items() if r['text_scope']=='resulting_print_only'],['202611'])
        self.assertEqual({k for k,r in rows.items() if r['disposition']=='Status: Failed'},
                         {'2025348','2023224'})

    def test_refuse_substitution(self):
        for ref in [('2025348','119hr6703','EH §1'),('202611','119hr6703','EH §1'),
                    ('2023224','118hr2494','118-59 part A no. 1 as offered'),
                    ('2023225','118hr2494','enrolled')]:
            with self.assertRaises(ValueError):
                retrieve([ref])
        for field in ('ordered','floor'):
            p=h.packet()
            p[field]['text']=p['material']['text']
            with self.assertRaises(ValueError):
                records(p,i.packet())
        q=i.packet()
        q['edits'][1]['offer']=deepcopy(q['edits'][0]['offer'])
        with self.assertRaises(ValueError):
            records(h.packet(),q)


if __name__=='__main__':
    rows=records(h.packet(),i.packet())
    keys=sys.argv[1:] or list(rows)
    check(all(k in rows for k in keys),'outside frozen scope')
    print(json.dumps(retrieve([(k,rows[k]['measure'],rows[k]['stage']) for k in keys]),
                     sort_keys=True,ensure_ascii=False,indent=2))
