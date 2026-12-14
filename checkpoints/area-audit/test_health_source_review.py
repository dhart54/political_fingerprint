"""Private offline question lookup from checkpoints/area-audit, Python 3.11+.
python -B test_health_source_review.py
Append a listed ID, then optionally why or an exact listed document key.
Only the fixed neutral frame is accepted. No eligibility or owner file interface.
"""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import test_provisional_review as gate

b = gate.base
OTHER = 'house:119:1:150'
EXAMPLES = (b.CONDITION, OTHER, b.AUTH)
FACT = {
    b.CONDITION: 'The House rejected the proposed joint certification condition in amendment No. 2 to H.R. 27.',
    b.AUTH: 'The House passed H.R. 2483. Public Law 119-44 §103(c) later set an annual authorization window.'
}


def documents(scope, uid):
    evidence = gate.verify_sources(scope, gate.export('Health'),
                                   b.justice.documents(*b.justice.sources()))
    result = {}
    for doc in evidence[uid.rsplit(':', 1)[1]]:
        key = doc.get('kind', doc['stage'])
        text = doc['excerpt']
        if isinstance(text, list):
            text = '\n'.join(text)
        if key == 'header':
            text = '\n'.join(text.splitlines()[:3])
        elif key in ('print', 'offer'):
            text = text[text.index('Page 23, strike lines 13 through 16'):]
        elif key == 'resume':
            text = text.split(', to amend')[0]
        b.need(key not in result and text, 'ambiguous source')
        result[key] = dict(locator=doc['locator'], original_link_only=doc['url'],
                           archived_span=text, retained_excerpt_sha256=doc['excerpt_sha256'])
    return result


def read(*args):
    b.inv.pinned(Path(gate.__file__), '1265bb15bf293457fb917e84c7b4a559ede195ba32e3ebed49f5c50de36606d9')
    s = b.freeze()
    b.need(b.digest(s) == b.SCOPE_PIN, 'wrong evidence edition')
    rows = s['questions']
    out = dict(scope='Health discovery · 115 House questions · 2025-01-03 through 2026-09-16',
               boundary='Only two source alternatives specified here. Other questions remain unassessed here.',
               attribution='Withheld. No member participation or position established.')
    if not args:
        return dict(out, examples={u: rows[u]['question'] for u in EXAMPLES},
                    lookup='Enter an exact frozen question ID. Examples are in date order.')
    uid = args[0]
    b.need(len(args) <= 2 and uid in rows, 'use one exact question and a listed control')
    row = rows[uid]
    out.update(id=uid, **{k: row[k] for k in ('episode', 'day', 'question', 'stage')})
    docs = {}
    if uid in s['alternatives']:
        try:
            docs = documents(s, uid)
        except (OSError, KeyError, ValueError, AssertionError):
            out.update(state='Source verification held',
                       needed='Restore the pinned source chain and recheck every stage and excerpt digest.')
        else:
            out.update(state='Legislative fact ready for separate owner review',
                       fact=FACT[uid], limit=s['alternatives'][uid]['limit'])
    else:
        out.update(state='Alternative unassessed in this freeze',
                   needed=('Bind the exact offered amendment, parent and recorded disposition. '
                           'Passage of the parent cannot supply these.'
                           if row['stage']=='amendment' else
                           'Bind this question to the operative instrument, disposition and material limit.'))
    out.update(local_sources={k:v['locator'] for k,v in docs.items()}, control='why')
    if len(args)==2:
        key = args[1]
        if key == 'why':
            out.update(required_receipt=dict(question=uid, day=row['day'], stage=row['stage'],
                       source=row['source'], question_capture_sha256=row['raw_sha256'],
                       frame_sha256=b.SCOPE_PIN),
                       review='Require a separately authenticated direction-free participation receipt for the intended member ID at this exact question and revision. Issue relevance requires independent review. Participation alone cannot establish a position or initiative.')
        else:
            b.need(key in docs, 'no such verified local source here')
            out.update(selected=docs[key])
    return out


class SourceReview(unittest.TestCase):
    def test_paths(self):
        for uid in EXAMPLES:
            item = read(uid)
            self.assertEqual('fact' in item, uid in FACT)
            self.assertEqual(read(uid,'why')['required_receipt']['question'], uid)
            for key in item['local_sources']:
                doc = read(uid,key)['selected']
                self.assertTrue(doc['archived_span'] and doc['original_link_only'].startswith('https://'))
        self.assertIn('rejected', read(b.CONDITION,'decision')['selected']['archived_span'])
        self.assertIn('505,579,000', read(b.AUTH,'public_law')['selected']['archived_span'])

    def test_no_fallback(self):
        for route in [(OTHER,'floor_record'), (b.AUTH,'decision'), (b.AUTH,'rank'),
                      (b.CONDITION,'F000477'), (b.CONDITION,'M001184'), ('house:118:1:32',)]:
            with self.assertRaises(ValueError):
                read(*route)
        with patch.object(gate,'verify_sources',side_effect=ValueError):
            self.assertNotIn('fact',read(b.AUTH))
            self.assertFalse(read(b.AUTH)['local_sources'])
        with patch.object(b,'freeze',return_value=dict(b.freeze(),owner='peer')):
            with self.assertRaises(ValueError):
                read(b.AUTH)

    def test_no_personal_inputs(self):
        with patch.object(gate,'provisional',side_effect=AssertionError), patch.object(b,'record',side_effect=AssertionError):
            for uid in EXAMPLES:
                item=read(uid)
                self.assertTrue(item['attribution'].startswith('Withheld'))
                self.assertFalse({'rank','position','owner','score','eligible'} & item.keys())


if __name__=='__main__':
    print(json.dumps(read(*sys.argv[1:]),ensure_ascii=False,indent=2))
