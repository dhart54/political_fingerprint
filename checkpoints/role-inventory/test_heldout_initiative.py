"""Mark-free transfer diagnostic. No ranking, personal copy or renderer output.
Held out of the eight selected passage receipts, not new or blind research.
Scope frozen before evaluation: all five retained 119211 offers. The withdrawal
tests whether a material limitation survives retrieval. Event 115787 tests a
different committee's name-only evidence. A shared proposition remains valid
context on either route. A new personal fact must add an independently attested
role, exact action, stage and limitation. A verified atom does not authorize
selection or displacement. Unavailable owner inventories stay unknown.

python -B -m unittest test_heldout_initiative
python -B test_heldout_initiative.py [optional-retained-extraction.json]
Without the optional file only the frozen bounded passage is replayed.
"""
from collections import Counter
import json
from pathlib import Path
import sys
import unittest
import test_committee_docket as judiciary
import test_transport_offers as transport

F, M = 'F000477', 'M001184'
NUMBERS = ('064','065','063','061','066')
BODY = 'a3bf5c6a3fcaaf658ae91c98299e8c6e235e63191cad7a9fa4bee9fb26e6157b'
LOCATOR = '063 p.1 lines 7-17, proposed (b)(1)'
EXTRACT = '7 (b) ESTABLISHMENT.—The Administrator of the 8 Federal Highway Administration (referred to in this sec 9 tion as the ‘‘Administrator’’) shall provide to States— 10 (1) reimbursement for the additional cost of 11 using low-emissions cement, concrete, asphalt bind 12 er, and asphalt mixtures used in Federal highway 13 projects of the State, including the costs of research, 14 lab and field testing, and pilot demonstrations of 15 using such mixtures, including test development, 16 equipment rental and purchase, and replacement of 17 test sections;'
CLIP_PIN = 'a21f60bbdcd388935c14de091e02e111b471960a04d2be61662f514f0620facc'
# These are evidence fields, not a scoring model. "Subject" is reusable only
# as proposal context. Repeating it, or prefixing a name, adds no new evidence.
SUBJECT = 'additional-cost reimbursement for specified low-emissions highway materials'
SHARED = ('119hr8870','ANS','063',SUBJECT)
PRIMARY = ('119','PW00','119211','119hr8870','ANS',F,'063','offer')


def retrieve(owner, rows, identities, *, clip=EXTRACT, full=None):
    if owner not in (F, M):
        raise ValueError('outside diagnostic')
    known = transport.archive()
    if tuple(r['n'] for r in known) != NUMBERS:
        raise ValueError('changed cohort')
    # Exact duplicates are idempotent. A contradictory duplicate is a hold.
    if any(r not in known for r in rows) or {x['n'] for x in rows} != set(NUMBERS):
        return dict(state='held_scope', fact=None)
    src = next(r for r in rows if r['n']=='063')
    if (not clip or transport.sha(clip)!=CLIP_PIN or src['text_sha256']!=BODY
            or (full is not None and (transport.sha(full)!=BODY or clip not in full))):
        return dict(state='held_text',fact=None)
    hit = transport.join(src,identities,text=full)
    if not hit:
        return dict(state='context_only',reason='unverified identity or source',fact=None)
    if tuple(hit['key'])!=PRIMARY or hit['actor']!=owner:
        return dict(state='context_only',reason='no matching owner receipt in scope',fact=None)
    if (hit['meeting_date'],hit['role'],hit['disposition'],hit['listing_order']) != (
            '2026-05-21','offered','withdrawn',78):
        return dict(state='held_stage',fact=None)
    return dict(state='source_bound',fact=dict(
        key=PRIMARY, date=hit['meeting_date'], role=hit['role'], disposition=hit['disposition'],
        subject=SHARED, locator=LOCATOR, excerpt=clip, document=hit['document'],
        text_sha256=BODY, meeting=hit['meeting_source'], identity=hit['identity_source'],
        docket=hit['event'], docket_order=hit['listing_order'], docket_line=src['bullet']))


def compare(owner, packet, supplied):
    # Compare structured dependencies, not wording, topical similarity or polarity.
    truth = retrieve(owner,transport.archive(),[transport.PERSON])
    result = dict(shared_context=False, added_role=False, disposition=None,
                  displacement='withheld', repeat_pattern=None, personal_vote=None,
                  implementation=None, authorization=None)
    if packet != truth:
        return dict(result,reason='unbound packet')
    if supplied == SHARED:
        result.update(shared_context=True,reason='proposal scope only')
    elif truth['fact'] is not None and supplied == truth['fact']:
        result.update(shared_context=True,added_role=True,disposition='withdrawn',
                      reason='identified committee offer with exact disposition')
    else:
        result['reason']='unsupported attribution or incomplete dependency'
    return result


def contrast():
    control, = [c for c in judiciary.inv.controls() if c['kind']=='committee']
    obs = judiciary.observation(control,judiciary.URL,[judiciary.BULLET])
    if obs != ('Massie of KY','committee_offerer','adopted-by-voice'):
        raise ValueError('changed Judiciary observation')
    return dict(event='115787',date='2023-04-19',parent='118hr2640',stage='ANS',number=6,
                docket=judiciary.URL, source_label=obs[0], disposition=obs[2],
                independent_person_id=None, exact_attachment=None, individual_vote=None,
                state='context_only')


def run(full=None):
    rows = transport.archive()
    joined = transport.union(rows)
    packet = retrieve(F,rows,[transport.PERSON],full=full)
    if not packet['fact']:
        raise ValueError('unverified proposal')
    peer = retrieve(M,rows,[transport.PERSON],full=full)
    return dict(scope='retained offers only',actions=len(joined),
                episodes=len({r['key'][3] for r in joined}),
                dispositions=Counter(r['disposition'] for r in joined),
                replay='full 063' if full is not None else 'pinned excerpt',
                evidence=packet,shared=compare(F,packet,SHARED),
                bounded=compare(F,packet,packet['fact']),
                same_context=compare(M,peer,SHARED),
                copied=compare(M,peer,packet['fact']),negative=contrast(),
                selection_holds=['same-edition owner inventory and baseline unavailable',
                                 'independent relevance and display approval not established'])


class Transfer(unittest.TestCase):
    def test_shared_and_distinct(self):
        out=run()
        self.assertEqual((out['actions'],out['episodes']),(5,1))
        self.assertEqual(out['dispositions'],dict(withdrawn=1,voice_not_agreed=3,recorded_not_agreed=1))
        self.assertTrue(out['shared']['shared_context'])
        self.assertEqual(out['shared'],out['same_context'])
        self.assertFalse(out['shared']['added_role'])
        self.assertTrue(out['bounded']['added_role'])
        self.assertFalse(out['copied']['added_role'])
        self.assertEqual(out['negative']['state'],'context_only')
        self.assertIsNone(out['negative']['independent_person_id'])
        for key in ('shared','same_context','bounded','copied'):
            self.assertEqual(out[key]['displacement'],'withheld')
            for field in ('repeat_pattern','personal_vote','implementation','authorization'):
                self.assertIsNone(out[key][field])

    def test_caveat_and_identity(self):
        rows,ids=transport.archive(),[transport.PERSON]
        hit=retrieve(F,rows,ids)
        self.assertEqual(hit,retrieve(F,rows[::-1]+rows,ids))
        for change in [dict(disposition='adopted-by-voice'),dict(disposition=None),
                       dict(date='2026-05-27'),dict(role='sponsor'),dict(document=rows[0]['url']),
                       dict(identity=judiciary.URL),dict(subject=SHARED[:2]),dict(key=PRIMARY[:4]+('EH',)+PRIMARY[5:])]:
            altered=dict(hit['fact'],**change)
            self.assertFalse(compare(F,hit,altered)['added_role'])
        for result in [retrieve(M,rows,ids),retrieve(F,rows,[]),retrieve(F,rows,ids*2),
                       retrieve(F,rows,ids,clip=''),retrieve(F,rows,ids,full=EXTRACT),
                       retrieve(F,rows[:-1],ids),retrieve(F,rows+[dict(rows[2],bullet=rows[0]['bullet'])],ids)]:
            self.assertIsNone(result['fact'])
        for field in ('docket_line','document','identity','disposition','excerpt','meeting'):
            partial=hit['fact'].copy()
            del partial[field]
            self.assertFalse(compare(F,hit,partial)['added_role'])
        other=next(row for row in transport.union(rows) if row['key'][6]=='061')
        self.assertFalse(compare(F,hit,dict(hit['fact'],disposition=other['disposition'],
                                          document=other['document']))['added_role'])
        self.assertFalse(compare(M,hit,hit['fact'])['added_role'])
        self.assertFalse(compare(F,hit,(F,SHARED))['added_role'])


if __name__=='__main__':
    full=None
    if len(sys.argv)==2:
        chosen, = [x for x in json.loads(Path(sys.argv[1]).read_bytes()) if x['n']=='063']
        full=chosen['body']
        if not isinstance(full,str):
            raise ValueError('missing full text')
    elif len(sys.argv)!=1:
        sys.exit(__doc__)
    print(json.dumps(run(full),indent=2))
