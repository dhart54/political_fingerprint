"""Offline BILLSTATUS control. No roll lists or changes to profile eligibility."""
from copy import deepcopy
import json
import unittest

import inventory as inv


class VoiceStage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {r['key']: r for r in inv.status()}
        cls.bill = inv.archive({k: dict(measure=k, status_sha=r['sha256'])
                                for k, r in cls.rows.items() if r['kind'] == 'bill'})['119hr7567']

    def check_voice(self, bill, key, tag, printed, sponsor, day, offer, result):
        self.assertEqual(inv.code(bill), self.rows[key]['parent'])
        node, = [a for a in bill.findall('amendments/amendment') if inv.code(a) == key]
        self.assertEqual(inv.code(node.find('amendedBill')), inv.code(bill))
        self.assertEqual(node.findtext('chamber'), 'House of Representatives')
        self.assertTrue(node.findtext('description').startswith(printed))
        self.assertEqual(inv.eastern(node.findtext('submittedDate')), day)
        self.assertEqual([s.text for s in node.findall('sponsors/item/bioguideId')], [sponsor])
        self.assertIsNone(node.find('cosponsors'))
        self.assertFalse(node.findall('.//recordedVote'))
        events = {}
        for row in node.findall('actions/actions/item'):
            code = row.findtext('actionCode')
            self.assertIn(code, ('71000', '72000'))
            self.assertEqual(row.findtext('actionDate'), day)
            event = (code, row.findtext('actionTime'))
            text = row.findtext('text')
            if code == '71000':
                self.assertIn(text, (offer, 'House Amendment Offered'))
            else:
                self.assertIn(text, (result, 'House amendment agreed to: ' + result))
            events.setdefault(event, set()).add(text)
        self.assertEqual(len(events), 2)
        start, end = sorted(events)
        self.assertLess(start[1], end[1])
        self.assertIn(offer, events[start])
        self.assertIn(result, events[end])
        self.assertTrue(all('(' + tag + ')' in text for text in (offer, result)))
        return start, end

    def receipt(self, bill):
        return self.check_voice(
            bill, '119hamdt184', 'A006',
            'An amendment numbered 5 printed in Part B of House Report 119-628 ',
            'H001081', '2026-04-30',
            'Amendment (A006) offered by Mrs. Hayes. (consideration: CR H3271-3272; text: CR H3271-3272)',
            'On agreeing to the Hayes amendment (A006) Agreed to by voice vote.')

    def test_voice_is_one_disposition(self):
        self.assertEqual(self.receipt(self.bill), (('71000', '00:14:17'), ('72000', '00:16:53')))
        r = self.rows['119hamdt184']
        self.assertEqual((r['stage'], r['cosponsors']), ('status_only', None))
        self.assertNotIn('roll', r)
        self.assertNotIn('presentation', r)  # offer label alone cannot exclude delegation
        self.assertNotEqual(r['sponsor'], self.rows['119hr7567']['sponsor'])

    def test_parent_roll_and_wrong_stage(self):
        votes = self.bill.findall('actions/item/recordedVotes/recordedVote')
        self.assertEqual({v.findtext('rollNumber') for v in votes}, {'153', '154'})
        for field, value in [('sponsors/item/bioguideId', self.rows['119hr7567']['sponsor']),
                             ('amendedBill/number', '7568'), ('description', 'Part B No. 6'),
                             ('actions/actions/item/text', 'Postponed'), ('roll', None)]:
            with self.subTest(field=field), self.assertRaises(AssertionError):
                bill = deepcopy(self.bill)
                node = next(a for a in bill.findall('amendments/amendment')
                            if inv.code(a) == '119hamdt184')
                if field == 'roll':
                    node.find('actions/actions/item').append(deepcopy(votes[0]))
                else:
                    node.find(field).text = value
                self.receipt(bill)

    def test_sponsor_can_also_present_as_designee(self):
        data = inv.pinned(inv.PREV / 'joined.ndjson', inv.JOINED)
        r, = [x for x in map(json.loads, data.splitlines()) if x['amendment_inherited'] == '118hamdt438']
        self.assertEqual((r['sponsor_id'], r['presenter'], r['presentation'], r['designee_for']),
                         ('C001132', 'Crane of Arizona', 'delegated', 'Biggs'))
        self.assertEqual(r['cosponsor_id_status'], 'unavailable')
        self.assertEqual(self.rows['118hamdt438']['receipt'], inv.digest(inv.enc(r)))

    def test_printed_cosponsor_does_not_transfer(self):
        rows = {r['key']: r for r in map(json.loads, inv.build()['records.ndjson'].splitlines())}
        printed = rows['119hconres68']
        self.assertIn('M001184', printed['cosponsors'])
        self.assertNotEqual(printed['sponsor'], 'M001184')
        self.assertEqual(inv.classify('M001184', rows['119hamdt184']['cosponsors']), 'unverified')
