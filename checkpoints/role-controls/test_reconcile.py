"""Synthetic status nodes exercise checks, without adding historical evidence."""
import json
import unittest
from xml.etree import ElementTree as ET
import reconcile as r


def fixture(c):
    congress,num=c['measure'].split('hr')
    common=f'<congress>{congress}</congress><type>HR</type><number>{num}</number>'
    fields=('M001184','Thomas','Massie','KY') if c['kind']=='floor' else ('F000477','Valerie','Foushee','NC')
    sponsor='<sponsors><item>'+''.join(f'<{tag}>{v}</{tag}>' for tag,v in zip(
        ['bioguideId','firstName','lastName','state'],fields))+'</item></sponsors>'
    day=c['day']
    fragment=sponsor
    if c['kind']=='floor':
        tag='A'+r.COUNTS[c['roll']]
        n=c['roll'][4:]
        session='1' if congress=='118' else '2'
        fragment=f"""<amendments><amendment><type>HAMDT</type><congress>{congress}</congress>
<number>{c['stage'].split('hamdt')[1]}</number><amendedBill>{common}</amendedBill>
<submittedDate>{day}T12:00:00Z</submittedDate><chamber>House of Representatives</chamber>
<description>An amendment numbered {c['printed']} printed in Part {c['part']} of House Report {c['report']} fixture</description>
{sponsor}<actions><actions><item><actionDate>{day}</actionDate>
<text>Amendment ({tag}) offered by Mr. Massie. (consideration: CR {c['page']}; text: CR {c['page']})</text></item>
<item><actionDate>{day}</actionDate><text>On agreeing to the Massie amendment ({tag})</text>
<recordedVotes><recordedVote><date>{day}T15:00:00Z</date><congress>{congress}</congress>
<sessionNumber>{session}</sessionNumber><rollNumber>{n}</rollNumber><chamber>House</chamber>
<url>https://clerk.house.gov/evs/{day[:4]}/roll{n}.xml</url>
</recordedVote></recordedVotes></item></actions></actions></amendment></amendments>"""
    return f'<billStatus><bill>{common}<introducedDate>{day}</introducedDate>{fragment}</bill></billStatus>'.encode()


def synthetic(c, data):
    return r.formal(dict(c,status_sha256=r.digest(data)),data,r.digest(data))


class Controls(unittest.TestCase):
    def test_queue(self):
        self.assertEqual(r.replay(),(r.HERE/'queue.ndjson').read_bytes())
        rows=list(map(json.loads,r.replay().splitlines()))
        self.assertEqual(len(rows),6)
        self.assertEqual(len({x['source'] for x in rows}),4)
        self.assertTrue(all(x['reader']=='withhold' and x['identity']=='unresolved' for x in rows))
        self.assertEqual(len(r.inventory.controls()),7)
        self.assertEqual(len(r.inventory.build()['records.ndjson'].splitlines()),91)
        with self.assertRaises(ValueError):
            r.replay({})

    def test_roles(self):
        for k,c in r.cases().items():
            data=fixture(c)
            floor=c['kind']=='floor'
            expected=b'M001184' if floor else b'F000477'
            self.assertEqual(synthetic(c,data),expected.decode())
            with self.assertRaises(ValueError):
                r.formal(c,data,'0'*64)
            with self.assertRaises(ValueError):
                synthetic(dict(c,stage='EH'),data)
            changes=[(expected,b'F000477' if floor else b'M001184'),
                     (b'sponsors>',b'cosponsors>'),(c['day'].encode(),b'2025-01-05')]
            if floor:
                changes.extend([(b'Mr. Massie.',b'Mr. Massie on behalf of another.'),
                                (b'Mr. Massie.',b'Mr. Massie as designee.'),
                                (b'rollNumber>',b'otherNumber>'),(b'Part ',b'Part X')])
            for old,new in changes:
                with self.subTest(k=k,field=old),self.assertRaises(ValueError):
                    synthetic(c,data.replace(old,new))

    def test_separate_fields(self):
        c=r.cases()['2026244']
        a=ET.fromstring(fixture(c)).find('bill/amendments/amendment')
        a.remove(a.find('sponsors'))
        with self.assertRaises(ValueError):
            r.verify_sponsor(c,a)
        pins=json.loads((r.HERE/'observations.json').read_bytes())
        self.assertEqual([pins[k]['voice_prevailed'] for k in r.COUNTS],['ayes','ayes','noes','noes'])
        self.assertEqual([k for k in r.COUNTS if pins[k]['text_check']=='exact'],['2026244'])
