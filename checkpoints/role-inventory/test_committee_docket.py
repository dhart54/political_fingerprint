"""Offline Judiciary event 115787. Only the rendered docket bullet is authenticated."""
import unittest

import inventory as inv


URL = 'https://docs.house.gov/Committee/Calendar/ByEvent.aspx?EventID=115787'
BULLET = ('* Amendment #6 to HR 2640 ANS offered by Mr. Massie of KY - '
          'passed by voice vote [PDF] Added 04/19/2023 at 08:26 PM')


def observation(control, url, bullets):
    # One event, one parent substitute, one numbered offer. Ignore other
    # amendments. Ambiguous duplicate entries require review even if identical.
    if (url != URL or inv.control_key(control) !=
            ('committee', '118hr2640', 'Judiciary 115787 ANS #6', '2023-04-19',
             None, None, None, None, None, None)):
        return None
    matches = [line for raw in bullets if
               (line := ' '.join(raw.split())).startswith('* Amendment #6 to HR 2640 ')]
    if len(matches) != 1 or matches[0] != BULLET:
        return None
    if dict(url=url, span_sha256=inv.digest(matches[0].encode())) not in control['evidence']:
        return None
    # [PDF] is the link label. Neither href nor attachment bytes are covered.
    return ('Massie of KY', 'committee_offerer', 'adopted-by-voice')


class Docket(unittest.TestCase):
    def setUp(self):
        self.control, = [c for c in inv.controls() if c['kind'] == 'committee']

    def test_label_only(self):
        c = self.control
        self.assertEqual(observation(c, URL, [BULLET.replace('ANS ', 'ANS\n')]),
                         ('Massie of KY', 'committee_offerer', 'adopted-by-voice'))
        self.assertIsNone(c['member_id'])
        self.assertNotIn('roll', c)
        for owner in inv.PROFILES:
            self.assertEqual(inv.control_test(c, c, owner), 'unverified')
        self.assertIsNone(observation(dict(c, evidence=[]), URL, [BULLET]))

    def test_no_borrowing(self):
        third = '* Amendment #3 to HR 2640 ANS offered by Mr. Massie of KY - failed 18-18'
        eighth = '* Amendment #8 to HR 2640 ANS offered by Mr. Massie - withdrawn'
        c = self.control
        self.assertEqual(observation(c, URL, [third, BULLET, eighth]), observation(c, URL, [BULLET]))
        for rows in ([third, eighth], [BULLET, BULLET], [BULLET, BULLET.replace('passed', 'failed')],
                     [BULLET.replace('Massie', 'Roy')], [BULLET.replace('ANS ', '')],
                     [BULLET.replace('08:26', '08:27')], [BULLET.replace('voice vote', 'roll call')]):
            self.assertIsNone(observation(c, URL, rows))
        self.assertIsNone(observation(c, URL + '0', [BULLET]))
        for change in (dict(stage='Judiciary 115787 ANS'), dict(kind='floor'),
                       dict(day='2023-04-20'), dict(measure='118hr2'), dict(roll='2023209')):
            self.assertIsNone(observation(dict(c, **change), URL, [BULLET]))
