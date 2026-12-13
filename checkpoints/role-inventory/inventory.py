"""Fixed two-profile eligibility census of ten pinned official XML documents."""
import json
import re
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
PREV = HERE.parent/'role-ledger'
sys.path.insert(0, str(PREV))
from ledger import PROFILES, archive, check, code, digest, eastern, enc

WINDOWS = {'118': ('2023-01-03','2025-01-03'), '119': ('2025-01-03','2026-12-03')}
PRINTS = '052d801259604cd593e45d160f7d07f6bf6419f60061773e648eb8af43959589'
JOINED = 'd04c26c58a557ea8f43752d03535b01b5e41faaf4483ff0b3275c9e22f273265'
CONTROLS = '09faab36af1c4862efd611a333cff94d179e9770f5d16cdbb9aadf64926a7421'
HOLDS = {'118hamdt437':'2023462','118hamdt468':'2023485',
         '118hamdt479':'2023492','119hamdt200':'2026149'}


def pinned(path, sha):
    data = path.read_bytes()
    check(digest(data)==sha, 'source drift '+path.name)
    return data


def eligible(key, day):
    start, stop = WINDOWS[key[:3]]
    check(date.fromisoformat(day).isoformat()==day and start<=day<stop, 'outside scope')


def record(key, kind, day, lead, cos, stage, **proof):
    eligible(key, day)
    ids = [lead]+(cos or [])
    check(all(re.fullmatch('[A-Z][0-9]{6}',p or '') for p in ids)
          and len(set(ids))==len(ids), 'missing, repeated or conflicting ID')
    return dict(key=key, kind=kind, day=day, sponsor=lead,
                cosponsors=sorted(cos) if cos else None, stage=stage, **proof)


def introduced(key, source):
    root = ET.fromstring(pinned(HERE.parent.parent/source['path'],source['sha256']))
    n = key.removeprefix('119hconres')
    check(root.tag=='resolution' and root.get('resolution-stage')=='Introduced-in-House'
          and root.get('resolution-type')=='house-concurrent' and root.get('public-private')=='public'
          and root.findtext('form/legis-num')=='H. CON. RES. '+n
          and root.findtext('form/congress')=='119th CONGRESS', 'wrong print')
    [action] = root.findall('form/action')
    [stamp] = action.findall('action-date')
    day = datetime.strptime(stamp.get('date'),'%Y%m%d').date()
    check(day==datetime.strptime(stamp.text,'%B %d, %Y').date(), 'date conflict')
    [desc] = action.findall('action-desc')
    [lead] = desc.findall('sponsor')
    co = desc.findall('cosponsor')
    check(root.findall('.//sponsor')==[lead] and root.findall('.//cosponsor')==co,
          'ambiguous role paths')
    return record(key,'resolution',day.isoformat(),lead.get('name-id'),
                  [p.get('name-id') for p in co], 'IH',url=source['url'],sha256=source['sha256'])


def status():
    old = list(map(json.loads,pinned(PREV/'joined.ndjson',JOINED).splitlines()))
    prior = {x['amendment_inherited']:x for x in old}
    check(len(prior)==len(old)==39, 'duplicate prior action')
    inputs = {x['roll']:dict(measure=x['measure'],status_sha=x['status_sha256']) for x in old}
    seen = set()
    for parent,bill in archive(inputs).items():
        check(code(bill)==parent and bill.findtext('originChamber')=='House', 'wrong bill')
        [(url,sha)] = set((x['sources']['status_url'],x['status_sha256'])
                          for x in old if x['measure']==parent)
        for a in [bill]+bill.findall('amendments/amendment'):
            key = code(a)
            check(key not in seen and a.find('cosponsors') is None, 'duplicate or new cosponsor data')
            seen.add(key)
            [sp] = a.findall('sponsors/item')
            lead = sp.findtext('bioguideId')
            proof = dict(parent=parent,url=url,sha256=sha,updated=bill.findtext('updateDate'))
            if a is bill:
                yield record(key,'bill',a.findtext('introducedDate'),lead,None,'status_only',**proof)
                continue
            check(code(a.find('amendedBill'))==parent and a.findtext('type')=='HAMDT'
                  and key[:3]==parent[:3] and a.findtext('chamber')=='House of Representatives',
                  'wrong amendment')
            day = eastern(a.findtext('submittedDate'))
            stage = 'status_only'
            if key in prior or key in HOLDS:
                rolls = {day[:4]+v.findtext('rollNumber') for v in
                         a.findall('actions/actions/item/recordedVotes/recordedVote')}
                if key in prior:
                    x = prior[key]
                    check(x['measure']==parent and x['sponsor_id']==lead and x['offer_day_et']==day,
                          'prior disagreement')
                    proof.update(roll=x['roll'],presentation=x['presentation'],receipt=digest(enc(x)))
                    stage = 'floor_checked'
                else:
                    proof.update(roll=HOLDS[key])
                    stage = 'text_hold'
                check(rolls=={proof['roll']}, 'roll conflict')
            yield record(key,'amendment',day,lead,None,stage,**proof)
    check(set(prior).union(HOLDS)<=seen, 'lost prior action')


def classify(pid, ids):
    check(pid in PROFILES,'profile')
    if not ids:
        return 'unverified'
    return 'own' if pid in ids else 'other_listed'


def masks(rows, pid):
    result = {}
    for congress in WINDOWS:
        for kind in ('bill','amendment','resolution'):
            items = [r for r in rows if r['key'][:3]==congress and r['kind']==kind]
            obj = dict(eligible=len(items))
            for role in ('sponsor','cosponsors'):
                groups = {'own':[], 'other_listed':[], 'unverified':[]}
                for r in items:
                    ids = [r[role]] if role=='sponsor' else r[role]
                    groups[classify(pid,ids)].append(r['key'])
                obj[role] = groups
            result[congress+'_'+kind] = obj
    return result


def control_key(c):
    return (c['kind'],c['measure'],c['stage'],c['day'],c.get('roll'),c.get('page'),
            c.get('part'),c.get('printed'),c.get('report'),c.get('status_sha256'))


def control_test(c, evidence, pid):
    """Test an already authenticated role receipt. Never accept a label or a foreign stage."""
    if evidence is None or control_key(c)!=control_key(evidence):
        return 'unverified'
    required = {'bill':'sponsor','committee':'committee_offerer','floor':'direct_offer'}[c['kind']]
    if evidence.get('role')!=required or evidence.get('stage_verified') is not True:
        return 'unverified'
    who = evidence.get('member_id')
    if not re.fullmatch('[A-Z][0-9]{6}',who or ''):
        return 'unverified'
    return classify(pid,[who])


def controls():
    return list(map(json.loads,pinned(PREV/'controls.ndjson',CONTROLS).splitlines()))


def build():
    prints = json.loads(pinned(HERE/'prints.json',PRINTS))
    rows = sorted(list(status())+[introduced(k,v) for k,v in prints.items()],key=lambda r:r['key'])
    check(len(rows)==len({x['key'] for x in rows})==91,'scope')
    check(Counter(x['kind'] for x in rows)==dict(resolution=8,bill=2,amendment=81),'partition')
    queue = []
    for r in rows:
        needs = []
        if r['cosponsors'] is None:
            needs.append('cosponsor_source')
        if r['stage']=='status_only':
            needs.append('introduced_print' if r['kind']=='bill' else 'floor_stage')
        if r['stage']=='text_hold':
            needs.append('preserve_text_hold')
        if needs:
            queue.append(dict(key=r['key'],needs=needs))
    for c in controls():
        check(c['member_id'] is None and c['measure'] not in {x['key'] for x in rows},'reconcile controls')
        queue.append(dict(key=c['measure']+'/'+c['stage'], prior_sha256=digest(enc(c)),
                          needs=[c['kind']+'_id_and_stage'],hold=c['hold'],
                          profiles={pid:control_test(c,c,pid) for pid in PROFILES}))
    summary = dict(windows_end_exclusive=WINDOWS, stages=Counter(r['stage'] for r in rows),
                   cosponsor_lists=sum(bool(r['cosponsors']) for r in rows),
                   masks={pid:masks(rows,pid) for pid in PROFILES})
    return {'records.ndjson':b''.join(map(enc,rows)), 'queue.ndjson':b''.join(map(enc,queue)),
            'inventory.json':(json.dumps(summary,sort_keys=True,indent=2)+'\n').encode()}


if __name__=='__main__':
    result = build()
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=False)
    for name,data in result.items():
        (out/name).write_bytes(data)
