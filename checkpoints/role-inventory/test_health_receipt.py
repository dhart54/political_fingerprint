"""Offline single-question review and independent introduction control.
Run python -B test_health_receipt.py [244|7733] in checkpoints/role-inventory.
Outputs are separate evidence inputs. No owner roster or vote record is read.
No claim of independently replaying raw index, Record or metadata page bytes.
"""
from pathlib import Path
import json
import sys
import unittest
import test_health_interactions as prev

s,q,inv,need=prev.s,prev.q,prev.inv,prev.need
QUEUE='cfe746f32f29b5bbcbefd1b5d2c3f34f602140f4bbfd58ae85d06e22f093b30c'
XML_PIN='226f898483fd7809ebeca38a305a92d1a98cf78a766d9e75c8e7b25a8f47a859'
UID='house:119:2:244'
DAY='2026-07-15'


def sources(key):
    inv.pinned(Path(prev.__file__),'5bc059e8961b054868be7cd77e7bc119e44e15a74f11ebfa272948352e4bd96f')
    for mod,pin in prev.PINS.items():
        inv.pinned(Path(mod.__file__),pin)
    base=q.ROOT/'role-controls'
    item,=[x for x in map(json.loads,inv.pinned(base/'queue.ndjson',QUEUE).splitlines()) if x['key']==key]
    prior,=[x for x in inv.controls() if x.get('roll',x['measure'])==key]
    obs=json.loads(inv.pinned(base/'observations.json',s.OBS))[key]
    need(item['prior']==inv.digest(inv.enc(prior)) and item['observation']==inv.digest(inv.enc(obs))
         and item['stage']==prior['stage'] and item['measure']==prior['measure']
         and item['day']==prior['day'] and prior['member_id'] is None
         and item['reader']=='withhold','prior attestation or stage')
    return prior,obs,item


def verify_roll(r,route,c,o):
    need(r['episode']=='episode:hr8595:119' and r['source']=='clerk:119:2:244'
         and r['day']==c['day']==route['offered']==route['recorded']==DAY
         and r['stage']=='amendment' and r['question']==route['question']=='On Agreeing to the Amendment'
         and r['fingerprint']==route['xml_sha']==XML_PIN and r['capture']=='same hash'
         and route['session']=='2' and route['roll']==c['roll']=='2026244'
         and route['measure']==c['measure']=='119hr8595' and route['amendment']==c['stage']=='119hamdt236'
         and route['status_sha']==c['status_sha256'] and route['clerk_order']=='6'
         and all(c[k]==route[k] for k in ('report','part','printed','page'))
         and (c['report'],c['part'],c['printed'],c['page'])==('119-749','A','9','H4520')
         and c['member_id'] is None and o['field']=='floor_declaration'
         and o['sources']['offer_url']==c['evidence'][0]['url']
         and o['postponed'] and o['redesignated'] and o['text_check']=='exact'
         and o['floor_body_sha256']==o['report_body_sha256'],'wrong scope or comparison')


def floor():
    c,o,item=sources('2026244')
    report=prev.build()
    row=report['questions'][UID]
    route,=[x for x in q.snapshot()[3] if x['roll']=='2026244']
    verify_roll(row,route,c,o)
    return dict(issue='Health candidate scope',cutoff=report['cutoff'],core=q.CORE,mapping=q.MAP,
        action=UID,day=DAY,measure=c['measure'],question=row['question'],source_fingerprint=XML_PIN,
        clerk_order=route['clerk_order'],report=c['report'],part=c['part'],number=c['printed'],page=c['page'],
        source_label=o['role_label'],role=o['field'],locators=o['sources'],span_pins=o['span_sha256'],
        comparison_sha256=o['floor_body_sha256'],receipt=item['observation'],
        admitted='named presentation context and prior wording comparison only',
        owner_id=None,personal_participation=None,formal_sponsor=None,local_terms=None)


def introduction(entry=s.INDEX):
    c,o,item=sources(s.KEY)
    fact=prev.sponsor(s.F,entry)
    need(fact and fact['key']==c['measure']=='119hr7733' and fact['day']==c['day']=='2026-02-26'
         and c['stage']==o['document']==fact['stage']=='IH' and o['field']=='Sponsors'
         and c['sponsor_field']==o['role_label'].replace(' (','(')
         and o['cosponsor_labels']==c['separate_cosponsor_labels']==10
         and c['evidence'][1]['url']==o['sources']['metadata_url']
         and c['evidence'][0]['url']==o['sources']['print_url']==fact['url']
         and fact['span']==o['span_sha256']['introduced'] and s.KEY not in prev.h.scope(),
         'wrong person, print, field or scope')
    return dict(**fact,heading=s.HEADER,excerpt=s.INTRO,metadata=o['sources']['metadata_url'],
        metadata_field=o['field'],metadata_label=o['role_label'],separate_cosponsor_labels=10,
        metadata_span=o['span_sha256']['metadata'],observation=item['observation'],
        identity_basis='later retained sponsor index tuple, not ID from print',
        scope='outside frozen 115',raw_status_replayed=False,passage=None,personal_participation=None)


class Review(unittest.TestCase):
    def test_floor(self):
        d=floor()
        self.assertIsNone(d['owner_id'])
        self.assertNotEqual(d['clerk_order'],d['number'])
        c,o,_=sources('2026244')
        r=prev.build()['questions'][UID]
        routes={x['roll']:x for x in q.snapshot()[3]}
        rt=routes['2026244']
        for bad in (routes['2026243'],dict(rt,printed='6'),dict(rt,recorded='2026-07-16'),
                    dict(rt,xml_sha='0'*64),dict(rt,measure='118hr8595')):
            with self.assertRaises(ValueError): verify_roll(r,bad,c,o)
        for bad in (dict(r,stage='final_passage'),dict(r,source='clerk:119:2:243')):
            with self.assertRaises(ValueError): verify_roll(bad,rt,c,o)

    def test_introduction(self):
        d=introduction()
        self.assertIsNone(d['passage'])
        self.assertEqual(d['owner'],s.F)
        for idx,value in ((0,s.M),(1,'118hr7733'),(2,'2026-02-27'),(3,'EH'),(4,'cosponsor')):
            with self.assertRaises(ValueError): introduction(s.INDEX[:idx]+(value,)+s.INDEX[idx+1:])


if __name__=='__main__':
    need(sys.argv[1:] in (['244'],['7733']),'choose one receipt')
    print(json.dumps((floor if sys.argv[1]=='244' else introduction)(),sort_keys=True))
