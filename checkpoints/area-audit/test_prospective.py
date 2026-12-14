"""Three root-selected recommittals per year, no replacement. Inspect Clerk
reading through rule XIX previous question only for local absence. Independently
search for printed instructions elsewhere. Missing or truncated stays unknown.
One indexed Record reading and one Digest search per case, one targeted
follow-up per unresolved case. No roll tables, no inference from tallies.
"""
SEED='PF-recommit-stage-gap-20261214-prospective-12-v1|'
ROOT_PIN='bf575aa0aa98b17ec019ce1d7a260f2a3e67b4ddeb97fe0b1161caa44350cc7a'
EXCLUDED={'2025348','202397','202439','2023208','2025170'}
SAMPLE=(('2023160',5),('2023499',4665),('202324',23),
        ('2024216',8369),('2024340',7637),('2024410',1425),
        ('2025339',4371),('2025152',2931),('2025361',498),
        ('202666',261),('2026219',8464),('2026270',6955))

from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import unittest

FREEZE='2eee8e4aafa6aa9457426cea693b66e3db3883252e98a7cfc4214aaab97b3cb3'
# Indexed official Record spans. URL plus exact reading sentence or SHA256
# of UTF8 after removing U+0002 and collapsing spaces, preserving OCR.
# adjacent: material referral through amendment colon. other: I include
# through amendment colon. boundary: Speaker through previous-question order.
# outcome: Digest rejection sentence through roll period. superseded:
# H94 col 2 correction note from "following appeared:" through "with instructions".
# Dates in URLs identify publications, not necessarily recorded vote dates.
EVIDENCE={
    '2023160': {
        'other': ('https://www.govinfo.gov/content/pkg/CREC-2023-03-23/html/CREC-2023-03-23-pt1-PgH1348.htm', 'd425435fe8a2a49a7ccc7056cd8108d6bfdd55df01de8f620cf774f1412153f4'),
    },
    '2023499': {
        'read': ('https://www.govinfo.gov/content/pkg/CREC-2023-09-28/pdf/CREC-2023-09-28-bk2.pdf', 'Ms. Salinas moves to recommit the bill H.R. 4665 to the Committee on Appropriations.'),
        'boundary': '4479230b98791135f7dda8639fa8d7e485395f45a428f16461dc927299f3d93d',
        'other': ('https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt1-PgH4719-3.htm', '7d438f752d08b19b5fe7d0140853c62ba2f52d45a0d241f56eb8c7b2b8f94905'),
        'outcome': ('https://www.govinfo.gov/content/pkg/CREC-2023-09-28/pdf/CREC-2023-09-28-pt2-PgD990.pdf', 'b41a95faade721413677522c11270cc9b3b7c714a5930b3a32eff95e8a72a864'),
    },
    '202324': {
        'read': ('https://www.govinfo.gov/content/pkg/CREC-2023-01-09/html/CREC-2023-01-09-pt1-PgH76.htm', 'Mr. Kildee moves to recommit the bill H.R. 23 to the Committee on Ways and Means.'),
        'adjacent': '586a85a1e54a891cd12d34bee97680281d38e40fd8e1442be541b0340643ab3a',
        'superseded': '2ed5b2c9ac5365ac664c5303cd8c8f497706cd91a2a7657a2be2f6c07bae58bc',
    },
    '2024216': {
        'read': ('https://www.govinfo.gov/content/pkg/CREC-2024-05-16/html/CREC-2024-05-16-pt1-PgH3287.htm', 'Mr. Meeks of New York moves to recommit the bill H.R. 8369 to the Committee on Foreign Affairs.'),
        'boundary': '4479230b98791135f7dda8639fa8d7e485395f45a428f16461dc927299f3d93d',
        'outcome': ('https://www.govinfo.gov/content/pkg/CREC-2024-05-16/pdf/CREC-2024-05-16.pdf', '2832bbf639616689b9c509fec8c83eeef36cb587b4c083b259aed7348b4ce770'),
    },
    '2024340': {
        'read': ('https://www.govinfo.gov/content/pkg/CREC-2024-07-09/pdf/CREC-2024-07-09-house.pdf', 'Ms. Strickland of Washington moves to recommit the bill H.R. 7637 to the Committee on Energy and Commerce.'),
        'adjacent': '9e95b79e51b84093aa49e9e938e0fa116a11eed9f0407f60e53b102f4154e267',
    },
    '2024410': {
    },
    '2025339': {
        'read': ('https://www.govinfo.gov/link/crec/171/h/5926', 'Ms. Stansbury of New Mexico moves to recommit the bill H.R. 4371 to the Committee on the Judiciary.'),
        'adjacent': 'ac99f2c7ce87263bdbb90f6a8d868108944bf36a9501090b1c43c8fe1ac0e100',
        'outcome': ('https://www.govinfo.gov/content/pkg/CREC-2025-12-16/html/CREC-2025-12-16-pt1-PgD1278.htm', '64f19fd42c5fd58b56a90e7c6d7d3050cbf2250c7c31b3030ca5f39889579570'),
    },
    '2025152': {
        'outcome': ('https://www.govinfo.gov/content/pkg/CREC-2025-06-05/html/CREC-2025-06-05-pt1-PgD572.htm', '4adf05c890e8bb8e9a1fa494c79f1062f348b2bdd898aa2f95ba174b97ad8f5b'),
    },
    '2025361': {
        'read': ('https://www.govinfo.gov/link/crec/171/h/6059', 'Mr. SOTO of Florida moves to recommit the bill H.R. 498 to the Committee on Energy and Commerce.'),
        'adjacent': '519fb332651510ab5c8003248bf8b9ac6c72f1850c24b357e5fe66209a005418',
        'outcome': ('https://www.govinfo.gov/content/pkg/CREC-2025-12-18/html/CREC-2025-12-18-pt1-PgD1298-2.htm', 'b3a8b61e2ce79c2622b67109fcebe7038d0bff0f73110749218418bd02615a43'),
    },
    '202666': {
        'read': ('https://www.govinfo.gov/content/pkg/CREC-2026-02-11/html/CREC-2026-02-11-pt1-PgH2161-2.htm', 'Mr. Carbajal of California moves to recommit the bill H.R. 261 to the Committee on Natural Resources.'),
        'adjacent': 'fbd61a1ed832c626021972141b71d96a3c9b000931f28465dcbc823e133c82d0',
        'outcome': ('https://www.govinfo.gov/content/pkg/CREC-2026-02-11/html/CREC-2026-02-11-pt1-PgD183.htm', '41e9f4a72c6af39c5aef56f1d49eb250d2c99a5a46a2adb13d5ec37503e0bac7'),
    },
    '2026219': {
        'read': ('https://www.govinfo.gov/content/pkg/CREC-2026-06-10/html/CREC-2026-06-10-pt1-PgH4071.htm', 'Mr. McGarvey of Kentucky moves to recommit the bill H.R. 8464 to the Committee on Oversight and Government Reform.'),
        'adjacent': 'a14ae42fe0e9c7637291dffc94ac8e383d0a707e8236e458358b647d7c802c3d',
        'outcome': ('https://www.govinfo.gov/content/pkg/CREC-2026-06-10/pdf/CREC-2026-06-10-pt1-PgD614.pdf', 'd53350775b83b4d9c520aa17171351c79f1b8b52906f9716a44030b9499aee32'),
    },
    '2026270': {
        'read': ('https://www.govinfo.gov/content/pkg/CREC-2026-07-21/html/CREC-2026-07-21-pt1-PgH4707.htm', 'Ms. Garcia of Texas moves to recommit the bill H.R. 6955 to the Committee on Financial Service.'),
        'adjacent': '113f741446d3bdb0f3d30adf4d4c0360877653d04f5269023ce6b4151ce825e0',
    },
}
PIN='19f27ee0b09fabdd1bfd166acfd96cba9153cf3a74198ac454148b565478825a'


def require(ok):
    if not ok:
        raise ValueError('scope or evidence mismatch')


def order(k):
    return k[:4],sha256((SEED+k).encode()).hexdigest()


def reproduce(pairs):
    """Optional root check on 144 already filtered Clerk (key, HR number)
    pairs. Only keys used to sample. Non-HR unsampled bills may use null.
    The root file digest remains external, not derived from these pairs."""
    data=dict(pairs)
    require(len(data)==len(pairs)==144 and EXCLUDED<=data.keys())
    selected=[]
    for year,n in zip(('2023','2024','2025','2026'),(30,48,29,37)):
        keys=[k for k in data if k.startswith(year)]
        require(len(keys)==n)
        selected.extend((k,data[k]) for k in sorted(set(keys)-EXCLUDED,key=order)[:3])
    require(tuple(selected)==SAMPLE)


def check_span(key,kind,text):
    """Only stripped, independently located spans, never a full roll."""
    value=EVIDENCE[key][kind]
    norm=' '.join(text.replace(chr(2),'').split())
    if kind=='read':
        require(value[1]==norm)
    else:
        expected=value[1] if isinstance(value,tuple) else value
        require(sha256(norm.encode()).hexdigest()==expected)


def audit(evidence):
    prefix=Path(__file__).read_bytes().split(b'\nfrom collections import',1)[0]
    require(sha256(prefix).hexdigest()==FREEZE)
    require(sha256(json.dumps(evidence,sort_keys=True).encode()).hexdigest()==PIN)
    require(set(evidence)==set(dict(SAMPLE)) and not EXCLUDED.intersection(evidence))
    rows=[]
    for k,bill in SAMPLE:
        e=evidence[k]
        if 'read' in e:
            require(f'moves to recommit the bill H.R. {bill} to the Committee on ' in e['read'][1])
        printed=('present' if 'adjacent' in e or 'other' in e else
                 'absent_in_interval' if 'boundary' in e else 'unknown')
        local=('present' if 'adjacent' in e else
               'absent_in_interval' if 'boundary' in e else 'unknown')
        tasks=[]
        if 'read' not in e:
            tasks.append('obtain Clerk reading in Record')
        if 'outcome' not in e:
            tasks.append('obtain exact disposition')
        if k=='2026270':
            tasks.append('preserve Financial Service vs Financial Services, verify before joining')
        if printed=='unknown':
            tasks.append('inspect complete motion interval')
        rows.append(dict(key=k,measure='H.R. '+str(bill),question='On Motion to Recommit',
                         evidence=e,reading='corrected' if 'superseded' in e else
                         'located' if 'read' in e else 'unknown',
                         disposition='rejected' if 'outcome' in e else None,
                         local=local,printed=printed,
                         next_checks=tasks,paired=not tasks))
    years={}
    for year in ('2023','2024','2025','2026'):
        group=[r for r in rows if r['key'][:4]==year]
        years[year]=dict(n=len(group),readings=sum('read' in r['evidence'] for r in group),
                         outcomes=sum(bool(r['disposition']) for r in group),
                         paired=sum(r['paired'] for r in group),
                         printed=dict(Counter(r['printed'] for r in group)))
    return dict(years=years,queue=rows,external_root_pin=ROOT_PIN)


class Prospective(unittest.TestCase):
    def test_sample(self):
        require(list(dict(SAMPLE))==sorted(EVIDENCE,key=order))
        rows=audit(EVIDENCE)['queue']
        self.assertEqual([r['key'] for r in rows if r['paired']],
                         ['2023499','2024216','2025339','2025361','202666','2026219'])
        self.assertEqual(Counter(r['printed'] for r in rows),
                         Counter(present=9,absent_in_interval=1,unknown=2))
        self.assertEqual(rows[1]['local'],'absent_in_interval')
        self.assertEqual(rows[1]['printed'],'present')
        self.assertEqual(rows[5]['evidence'],{})
        with self.assertRaises(ValueError):
            reproduce(SAMPLE)

    def test_stage(self):
        k='202324'
        text=EVIDENCE[k]['read'][1]
        check_span(k,'read',text)
        for wrong in (text.replace('the bill ','')[:-1]+' with instructions',
                      EVIDENCE['2023499']['read'][1],text+' with instructions'):
            with self.assertRaises(ValueError):
                check_span(k,'read',wrong)
        for target,source in [('2024410','2024216'),('2023160','202324'),('2025152','2025339')]:
            with self.assertRaises(ValueError):
                audit({**EVIDENCE,target:EVIDENCE[source]})


if __name__=='__main__':
    print(json.dumps(audit(EVIDENCE),sort_keys=True,indent=2))
