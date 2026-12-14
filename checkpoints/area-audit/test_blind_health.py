"""Offline source exercise. No file inputs. Python 3.11+, checkpoints/area-audit.
python -B test_blind_health.py A   # or B, or hashes for facilitator only
Freeze order from a single independent 16-byte random draw. Keep both the
same prompt and source block in each relay. Seal each answer before revealing
the other. Hash covers UTF-8 LF, one final newline. No reader timing implied.
"""
from hashlib import sha256
from pathlib import Path
import sys
import unittest
import renewal
import test_provisional_review as gate

b=gate.base
need=b.need
DRAW=bytes.fromhex('b66c4521750899b32de19f7baae6cb4b')
PROMPT="""Using only these excerpts, how directly does this belong in a Health brief? Would it change a 60-second reader’s takeaway? Give one concrete distinction that would be lost if omitted, cite the controlling words and state one limit. If the evidence is insufficient, abstain and say what is missing."""


def build():
    b.inv.pinned(Path(gate.__file__),'1265bb15bf293457fb917e84c7b4a559ede195ba32e3ebed49f5c50de36606d9')
    b.inv.pinned(Path(renewal.__file__),'3e7cfd7dda451d0f60fd9529066de496912398fedd23ad1c8a162b1b3e54b9ec')
    scope=b.freeze()
    need(b.digest(scope)==b.SCOPE_PIN,'wrong freeze')
    x,p=b.justice.sources()
    docs=b.justice.documents(x,p)
    pieces=gate.verify_sources(scope,gate.export('Health'),docs)
    r=renewal.packet()
    renewal.compare(r)
    action,law=pieces['151']
    need(law['excerpt']==r['law']['authorization'] and law['url']==r['law']['url'],'wrong law')
    b.justice.hp.verify('33',p)
    header=p['clerk']['header']
    need(header[0]=='# Roll Call 33 | Bill Number: H. R. 27' and header[1].startswith('Feb 06, 2025,')
         and header[2]=='Vote Question: On Passage','passage identity')
    clause=docs['offer']['excerpt'].split('The text of the amendment is as follows: ')[1]
    need(docs['print']['excerpt'].endswith(clause) and docs['decision']['excerpt']==x['result']['text'],
         'incomplete amendment')
    # Labels identify stages. The following lines are contiguous excerpt slices.
    fiscal=[
        'House floor record · June 4, 2025',
        *action['excerpt'],'',
        'Public Law 119-44 · December 1, 2025 · 139 Stat. 671 · §103(c)',
        r['law']['bill'],r['law']['heading'],law['excerpt']]
    condition=[
        'H.R. 27 · Congressional Record · February 6, 2025 · H520-3',
        docs['base']['excerpt'],'',
        'Floor offer · H520-3 · House Report 119-2, Part B, No. 2',
        clause,'',
        'House Clerk · February 6, 2025',
        *docs['header']['excerpt'].splitlines()[0:3:2],'',
        'Congressional Record · House PDF pp. 25–26 · Roll 32',
        x['resume']['text'].split(', to amend')[0],
        docs['decision']['excerpt'],'',
        'House Clerk · February 6, 2025',
        header[0],header[2],header[3]]
    pair=[fiscal,condition]
    if DRAW[-1]&1:
        pair.reverse()
    return {key:('\n'.join(['Packet '+key,PROMPT,'']+lines)+'\n').encode()
            for key,lines in zip('AB',pair)}


def hashes(packets):
    return {k:sha256(v).hexdigest() for k,v in packets.items()}


class Blind(unittest.TestCase):
    def test_isolation(self):
        pair=build()
        self.assertEqual(hashes(pair),EXPECTED)
        for k,v in pair.items():
            t=v.decode()
            self.assertTrue(t.startswith('Packet '+k+'\n'+PROMPT+'\n'))
            self.assertNotEqual('Roll no. 151' in t,'Roll 32' in t)
            for blocked in ('F000477','M001184','Foushee','Massie','Trahan','Pettersen','reviewable','eligibility'):
                self.assertNotIn(blocked,t)
        self.assertEqual(hashes(build()),EXPECTED)

    def test_missing_or_substituted(self):
        scope=b.freeze()
        docs=b.justice.documents(*b.justice.sources())
        fiscal=gate.export('Health')
        for bad in ({k:v for k,v in docs.items() if k!='decision'},dict(docs,offer=docs['base'])):
            with self.assertRaises(ValueError): gate.verify_sources(scope,fiscal,bad)
        with self.assertRaises(ValueError):
            gate.verify_sources(scope,dict(fiscal,caveat=fiscal['action']),docs)


EXPECTED={'A': '577ca8bb2f844bafe3f87c15f0e868c6b43bc30b564a4a83f6f0a0c88eba7dac', 'B': '9afc9b8f89939b714ad0ea3922885a31dbdc95e27634ab7e58c9c92ce27e29c6'}
if __name__=='__main__':
    need(len(sys.argv)==2 and sys.argv[1] in ('A','B','hashes'),'choose A, B or hashes')
    packets=build()
    need(hashes(packets)==EXPECTED,'hold changed packet')
    if sys.argv[1]=='hashes':
        print(hashes(packets))
    else:
        sys.stdout.buffer.write(packets[sys.argv[1]])
