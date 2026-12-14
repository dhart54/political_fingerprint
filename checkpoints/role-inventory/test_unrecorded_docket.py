"""Offline H.R.4665 disposition controls. Run python -B -m unittest test_unrecorded_docket.
Source: archived GovInfo BILLSTATUS-118hr4665.xml, amendment child actions.
Only floor action text and Record locators. No operative wording, individual
participation, new role, separate package component or subsequent bill outcome.
"""
from collections import Counter
from copy import deepcopy
import unittest
import test_interaction_recall as prior

inv = prior.inv
DAY = '2023-09-28'
# H.Amdt., official order, docket label, consideration pages, text page.
CASES = {
    436: ('A001','Mr. Diaz-Balart','4758-4759','4758'),
    441: ('A006','Ms. Jackson Lee','4762-4763','4762'),
    449: ('A014','Mr. Tiffany','4769-4770','4769'),
    450: ('A015','Mr. Ogles','4770','4770'),
    451: ('A016','Mr. Ogles','4770-4771','4771'),
    452: ('A017','Ms. Greene (GA)','4771','4771'),
    463: ('A028','Mr. Gooden (TX)','4783','4783'),
    465: ('A030','Mrs. Boebert','4784-4785','4784'),
    466: ('A031','Mr. Mooney','4785','4785'),
    469: ('A034','Ms. Hageman','4788','4788'),
    471: ('A036','Mr. Issa','4789-4790','4789'),
    475: ('A040','Mr. Burchett','4827','4827'),
    477: ('A042','Ms. Tenney','4828-4829','4828'),
}


def disposition(n, node):
    """Only on the pinned prior archive. Any unmatched case stays unknown."""
    if n not in CASES or node is None:
        return None
    if (node.findtext('congress'),node.findtext('type'),node.findtext('number'),
        node.findtext('amendedBill/congress'),node.findtext('amendedBill/type'),
        node.findtext('amendedBill/number')) != ('118','HAMDT',str(n),'118','HR','4665'):
        return None
    order, label, pages, page = CASES[n]
    group = n == 436
    name = label.split(' ',1)[1]
    offer = ('Amendments en bloc' if group else 'Amendment') + f' ({order}) offered by {label}.'
    cited = offer + f' (consideration: CR H{pages}; text: CR H{page})'
    result = (f'On agreeing to the {name} amendment' + ('s' if group else '') +
              f' ({order}) Agreed to by voice vote.')
    if n == 452:
        result = 'By unanimous consent, the Greene (GA) amendment was withdrawn. (consideration: CR H4771)'
    rows = node.findall('actions/actions/item')
    if node.find('.//recordedVote') is not None or not rows:
        return None
    def match(r,code,text,stage='Floor'):
        return (r.findtext('actionDate'),r.findtext('sourceSystem/code'),r.findtext('type'),
                r.findtext('actionCode'),r.findtext('text')) == (DAY,'9',stage,code,text)
    # A034 has a separate untimed locator. It cannot supply the floor offer.
    if n == 469 and sum(match(r,'71500',cited,'NotUsed') for r in rows)!=1:
        return None
    times = [r.findtext('actionTime') for r in rows if match(r,'71000',offer if n==469 else cited)]
    end = node.findtext('latestAction/actionTime')
    if len(times)!=1 or not times[0] or not end or not times[0]<end:
        return None
    if node.findtext('latestAction/text') != result or node.findtext('latestAction/actionDate') != DAY:
        return None
    code = '74000' if n==452 else '72000'
    finals = [r for r in rows if r.findtext('actionCode') not in ('71000','71500')]
    if not any(match(r,code,result) for r in finals):
        return None
    for r in finals:
        if r.findtext('actionTime')!=end or not (match(r,code,result) or
                (n!=452 and match(r,code,'House amendment agreed to: '+result))):
            return None
    if n==452:
        return 'withdrawn by unanimous consent'
    return 'voice agreed en bloc' if group else 'voice agreed'


class Docket(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        prior.Recall.setUpClass()
        cls.nodes = {int(a.findtext('number')):a for a in
                     prior.Recall.xml.findall('amendments/amendment')
                     if 'roll' not in prior.Recall.index[inv.code(a)]}

    def test_complete_frozen_set(self):
        self.assertEqual(set(self.nodes),set(CASES))
        self.assertEqual(Counter(disposition(n,x) for n,x in self.nodes.items()),
                         {'voice agreed':11,'voice agreed en bloc':1,'withdrawn by unanimous consent':1})
        for n in self.nodes:
            self.assertNotIn(prior.Recall.index[f'118hamdt{n}']['sponsor'],inv.PROFILES)

    def test_near_misses(self):
        self.assertIsNone(disposition(450,self.nodes[451]))
        for n,path,value in [(450,'amendedBill/number','4666'),(451,'latestAction/actionDate','2023-09-29'),
                             (452,'latestAction/text','Agreed to by voice vote.'),
                             (436,'actions/actions/item/text','Agreed to by voice vote.')]:
            node = deepcopy(self.nodes[n])
            node.find(path).text = value
            self.assertIsNone(disposition(n,node))
        for code in ('71000','71500'):
            node = deepcopy(self.nodes[469])
            for r in node.findall('actions/actions/item'):
                if r.findtext('actionCode')==code:
                    r.find('type').text = 'unverified'
            self.assertIsNone(disposition(469,node))
        node = deepcopy(self.nodes[450])
        node.find('actions/actions/item[2]/text').text = self.nodes[451].findtext('actions/actions/item[2]/text')
        self.assertIsNone(disposition(450,node))
        self.assertIsNone(disposition(452,None))
