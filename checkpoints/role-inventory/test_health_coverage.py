"""Offline role coverage only. From checkpoints/role-inventory:
python -B -m unittest test_health_coverage
python -B test_health_coverage.py > /tmp/health-roles.ndjson

One line per owner and bill. No member projections, ballots, viewer or editorial
decisions. The candidate scope is not an authoritative policy classification.
Only the pinned role inventory is searched. No-file means within that index.
Later captures are diagnostic only. Synthetic contract tests do not fill rows.
"""
import json
import re
import unittest
from collections import Counter
from datetime import date
import inventory as inv

DAY = '2026-09-16'
IDS = 'e2e17e04355544e4732d42c999f686ef4e902c7763aeb3c445009d2c58c188de'
INDEX = 'e714171ad82bb160572f869e9ff44be1b9020987b90277d4811b1167d8235b00'
MAP = '43742f0c0b4dfc6d2a2cab9212c182f624a4abdb98e820fa8d3cfcf5ccaa9381'
CORE = 'ca7859adbc775e0844bb17aadcf0b25a392b2ccfa1590c8f9ae86e92147880e3'


def scope():
    root = inv.HERE.parents[1]/'docs/editorial/shared_candidates/house_119_health_20260916/generated'
    mapping = json.loads(inv.pinned(root/'shared_issue_mapping.json', MAP))
    actions = json.loads(inv.pinned(root/'shared_action_core.json', CORE))['actions']
    links = mapping['action_mappings']
    keys = {a['action_id'] for a in actions}
    inv.check(mapping['domain_id']=='HEALTH_SOCIAL' and not mapping['authoritative_for_new_editorial_work']
              and len(keys)==len(actions)==len(links)==115 and keys=={x['action_id'] for x in links}
              and max(x['action_date'] for x in actions)==DAY, 'edition')
    bills = set()
    for link in links:
        episode = link['episode_id']
        if episode=='episode:hjres142:119':
            continue
        match = re.fullmatch(r'(?:episode:((?:hr|s)[1-9][0-9]*):119|house:119:(hr[1-9][0-9]*))',episode)
        inv.check(match is not None,'unexpected episode')
        bills.add('119'+(match[1] or match[2]))
    ordered = sorted(bills)
    inv.check(inv.digest(('\n'.join(ordered)+'\n').encode())==IDS,'bill set')
    return ordered


def valid_day(s):
    try:
        return date.fromisoformat(s).isoformat()==s
    except (TypeError,ValueError):
        return False


def evaluate(owner, bill, doc, trusted):
    """One prevalidated official bill projection per key, independently pinned.
    complete means exhaustive history including withdrawals through DAY.
    Each event is (id, joined, withdrawal or explicit null). Missing withdrawal
    field differs from null. A join alone establishes no current status.
    """
    def unknown(reason):
        return dict(sponsor=reason,cosponsor=reason)
    if owner not in inv.PROFILES or not re.fullmatch(r'119(?:hr|s)[1-9][0-9]*',bill):
        return unknown('ambiguous')
    if doc is None:
        return unknown('no_authoritative_file')
    if (not isinstance(doc,dict) or doc.get('bill')!=bill or doc.get('kind')!='bill'
            or trusted.get(bill)!=inv.digest(inv.enc(doc)) or not valid_day(doc.get('updated'))):
        return unknown('ambiguous')
    if doc['updated']>DAY:
        return unknown('post_cutoff_only')
    sponsor = doc.get('sponsor')
    lead = 'ambiguous'
    if (re.fullmatch('[A-Z][0-9]{6}',sponsor or '') and valid_day(doc.get('introduced'))
            and doc['introduced']<=doc['updated']):
        lead = 'official_sponsor' if sponsor==owner else 'other_sponsor_listed'
    def result(value):
        return dict(sponsor=lead,cosponsor=value)
    events = doc.get('events')
    if events is None:
        return result('no_join_or_withdrawal_file')
    if not isinstance(events,list) or any(not isinstance(e,dict) or
            not re.fullmatch('[A-Z][0-9]{6}',e.get('id') or '') for e in events):
        return result('ambiguous')
    matches = [e for e in events if e['id']==owner]
    complete = doc.get('complete') is True and doc['updated']==DAY and doc.get('through')==DAY
    if not matches:
        if lead=='ambiguous' or any(
                not valid_day(e.get('joined')) or 'withdrawn' not in e
                or e['joined']<doc['introduced'] or (e['withdrawn'] is not None and
                (not valid_day(e['withdrawn']) or e['withdrawn']<e['joined']))
                for e in events):
            return result('ambiguous')
        return result('complete_negative' if complete else 'incomplete_history')
    if len(matches)!=1 or sponsor==owner:
        return result('ambiguous')
    event, = matches
    joined, withdrawn = event.get('joined'),event.get('withdrawn')
    if not joined:
        return result('missing_join')
    if (not valid_day(joined) or not valid_day(doc.get('introduced')) or joined<doc['introduced']
            or (withdrawn is not None and (not valid_day(withdrawn) or withdrawn<joined))):
        return result('ambiguous')
    if joined>DAY:
        return result('future_effective')
    if joined>doc['updated']:
        return result('ambiguous')
    if 'withdrawn' not in event:
        return result('joined_withdrawal_field_missing')
    if withdrawn is not None and withdrawn<=DAY:
        return result('withdrawn_by_cutoff' if withdrawn<=doc['updated'] else 'ambiguous')
    return result('active_at_cutoff' if complete else 'joined_status_unknown')


def ledger():
    ids = scope()
    raw = inv.pinned(inv.HERE/'records.ndjson',INDEX)
    # No reference, parent, or amendment inheritance.
    rows = [x for x in map(json.loads,raw.splitlines()) if x['kind']=='bill' and x['key'] in ids]
    inv.check([x['key'] for x in rows]==['119hr7567'],'overlap changed')
    r, = rows
    inv.check(r['cosponsors'] is None and r['updated'][:10]>DAY,'role evidence changed')
    doc = dict(bill=r['key'],kind='bill',sponsor=r['sponsor'],introduced=r['day'],
               updated=r['updated'][:10],events=None,source=r['sha256'])
    # Trust derives from the separately pinned INDEX above.
    pins = {r['key']:inv.digest(inv.enc(doc))}
    for owner in sorted(inv.PROFILES):
        for bill in ids:
            source = doc if bill==r['key'] else None
            yield dict(owner=owner,bill=bill,cutoff=DAY,scope=IDS,index=INDEX,
                       later_snapshot=None if source is None else dict(
                           updated=doc['updated'],introduced=doc['introduced'],source=doc['source'],
                           sponsor_field='other_listed' if owner!=doc['sponsor'] else 'listed',
                           cosponsor_field='unobserved'),
                       **evaluate(owner,bill,source,pins))


class Coverage(unittest.TestCase):
    def test_archive(self):
        rows = list(ledger())
        self.assertEqual(len({(r['owner'],r['bill']) for r in rows}),166)
        for owner in inv.PROFILES:
            own = [r for r in rows if r['owner']==owner]
            self.assertEqual(sum(r['bill'].startswith('119hr') for r in own),77)
            self.assertEqual(sum(r['bill'].startswith('119s') for r in own),6)
            for role in ('sponsor','cosponsor'):
                self.assertEqual(Counter(r[role] for r in own),
                                 dict(no_authoritative_file=82,post_cutoff_only=1))

    def test_synthetic_contract(self):
        # Simulated events only. No historical positive or negative is asserted.
        a,b = sorted(inv.PROFILES)
        key = '119hr999999'
        base = dict(kind='bill',bill=key,sponsor=b,introduced='2026-01-01',
                    updated=DAY,through=DAY,complete=True,events=[])
        def check(owner=a,**change):
            d = dict(base,**change)
            return evaluate(owner,key,d,{key:inv.digest(inv.enc(d))})
        self.assertEqual(check(b)['sponsor'],'official_sponsor')
        for change,want in [({},'complete_negative'),(dict(complete=False),'incomplete_history'),
                            (dict(through='2026-09-15'),'incomplete_history'),
                            (dict(updated='2026-09-17'),'post_cutoff_only'),
                            (dict(events=None),'no_join_or_withdrawal_file'),
                            (dict(kind='amendment'),'ambiguous'),(dict(bill='119s999999'),'ambiguous')]:
            self.assertEqual(check(**change)['cosponsor'],want)
        self.assertEqual(evaluate(a,key,base,{})['sponsor'],'ambiguous')
        self.assertEqual(check(events=[dict(id=b)])['cosponsor'],'ambiguous')
        self.assertEqual(check(introduced=None)['cosponsor'],'ambiguous')
        e = dict(id=a,joined='2026-02-01',withdrawn=None)
        for events,want in [([e],'active_at_cutoff'),([e,e],'ambiguous'),
                ([dict(e,withdrawn=DAY)],'withdrawn_by_cutoff'),
                ([dict(e,withdrawn='2026-01-31')],'ambiguous'),
                ([dict(e,joined='2026-09-17')],'future_effective'),
                ([dict(id=a)],'missing_join'),([dict(id=a,joined=DAY)],'joined_withdrawal_field_missing')]:
            self.assertEqual(check(events=events)['cosponsor'],want)
        self.assertEqual(check(events=[e],complete=False)['cosponsor'],'joined_status_unknown')


if __name__=='__main__':
    for entry in ledger():
        print(json.dumps(entry,sort_keys=True,separators=(',',':')))
