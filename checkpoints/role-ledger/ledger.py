"""Offline, question-bound status joins. No vote data or network client."""
import base64
from collections import Counter
from datetime import datetime
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'roles'))
import audit
from audit import check, digest, enc

PROFILES = {'F000477': ('Valerie', 'Foushee', 'NC'), 'M001184': ('Thomas', 'Massie', 'KY')}
STATES = dict(AZ='Arizona', PA='Pennsylvania', FL='Florida', OH='Ohio', NY='New York',
              TN='Tennessee', NC='North Carolina', IN='Indiana', TX='Texas', CO='Colorado',
              GA='Georgia', VI='Virgin Islands', WI='Wisconsin', KY='Kentucky',
              MS='Mississippi', AR='Arkansas')
STATUS = '8de5db30eb29e083773f77a0505120e05f5adfc9e0277ff759deed94ff84d331'
CAL = '0b84cdca516b4c7c5589cc7eda20ad4e02b9cad58424366f6fcf1b09b2f6dde5'


def archive(rows):
    path = HERE.parent/'bootstrap/official-status-two-bills.zip.base64'
    raw = base64.b64decode(b''.join(path.read_bytes().split()), validate=True)
    check(len(raw)==42895 and digest(raw)==STATUS, 'status archive drift')
    bills = {}
    with ZipFile(BytesIO(raw)) as z:
        manifest = z.read('SHA256SUMS').decode().splitlines()
        for bill in sorted({r['measure'] for r in rows.values()}):
            name = f'BILLSTATUS-{bill}.xml'
            body = z.read(name)
            sha = digest(body)
            check(f'{sha}  {name}' in manifest and
                  {r['status_sha'] for r in rows.values() if r['measure']==bill}=={sha},
                  'status fingerprint')
            bills[bill] = ET.fromstring(body).find('bill')
        check(len(manifest)==len(bills)==2 and len(z.namelist())==3, 'manifest')
    return bills


def code(node):
    return ''.join(node.findtext(k,'').lower() for k in ('congress','type','number')) if node is not None else ''


def eastern(stamp):
    dt = datetime.fromisoformat(stamp)
    check(dt.tzinfo is not None, 'missing timezone')
    return dt.astimezone(ZoneInfo('America/New_York')).date().isoformat()


def bind(bill, r, floor):
    check(code(bill)==r['measure']==floor['measure'] and floor['roll']==r['roll']
          and floor['amendment_inherited']==r['amendment'], 'stage')
    matches = [x for x in bill.findall('amendments/amendment') if code(x)==r['amendment']]
    check(len(matches)==1, 'amendment')
    a = matches[0]
    check(code(a.find('amendedBill'))==r['measure'] and
          a.findtext('chamber')=='House of Representatives' and
          eastern(a.findtext('submittedDate',''))==r['offered'], 'parent or date')
    prefix = 'An amendment numbered {printed} printed in Part {part} of House Report {report} '.format(**r)
    check(a.findtext('description','').startswith(prefix), 'report')
    people = a.findall('sponsors/item')
    check(len(people)==1, 'ambiguous sponsor')
    s = people[0]
    ident = s.findtext('bioguideId','')
    person = tuple(s.findtext(k,'') for k in ('firstName','lastName','state'))
    first, last, state = person
    check(re.fullmatch('[A-Z][0-9]{6}',ident) and first and last==r['speaker']
          and floor['presenter']==last+' of '+STATES.get(state,''), 'identity conflict')
    for pid, profile in PROFILES.items():
        check((ident==pid)==(person==profile), 'profile conflict')
    check(a.find('cosponsors') is None, 'cosponsor data requires review')
    tag = 'A'+r['clerk_order'].zfill(3)
    actions = a.findall('actions/actions/item')
    offers = [x for x in actions if x.findtext('text','').startswith('Amendment (')]
    check(offers and all(x.findtext('actionDate')==r['offered'] and re.match(
        rf'Amendment \({tag}\) offered by (?:Mr|Mrs|Ms|Miss)\. {re.escape(last)}(?: \({state}\))?\.',
        x.findtext('text')) for x in offers) and any(re.search(
            r'text: (?:CR )?'+r['page']+r'\b', x.findtext('text')) for x in offers), 'offer')
    votes = [(x,v) for x in actions for v in x.findall('recordedVotes/recordedVote')]
    check(votes and any('On agreeing to the ' in x.findtext('text','') and
          '('+tag+')' in x.findtext('text','') for x,v in votes), 'question')
    for x,v in votes:
        check(v.findtext('url')==r['xml'] and v.findtext('chamber')=='House'
              and v.findtext('sessionNumber')==r['session'] and v.findtext('congress')==r['measure'][:3]
              and r['roll']==r['recorded'][:4]+v.findtext('rollNumber','')
              and x.findtext('actionDate')==eastern(v.findtext('date',''))==r['recorded'], 'roll')
    check(floor['role']!='unresolved', 'floor unresolved')
    return dict(sponsor_id=ident, sponsor_name=first+' '+last, state=state, order=tag,
                roll_url=r['xml'], status_references=len(votes), cosponsor_id_status='unavailable',
                presentation='delegated' if floor['role']=='explicit_designee' else 'direct')


def masks(rows, pid, extra=()):
    check(pid in PROFILES, 'out of scope')
    audit.once([dict(amendment=x['amendment_inherited']) for x in rows])
    groups = {}
    for name, subset in [('formal',rows), ('direct',[x for x in rows if x['role'].startswith('direct_')]),
                         ('direct_support',[x for x in rows if x['role'].startswith('direct_')
                                            and 'support' in x['presenter_signals']]),
                         ('delegated',[x for x in rows if x['role']=='explicit_designee'])]:
        hits = {'own':[], 'peer':[], 'unresolved':[]}
        for x in subset:
            who = x.get('sponsor_id')
            hits['unresolved' if not who else 'own' if who==pid else 'peer'].append(x['roll'])
        groups[name] = dict(n=len(subset), **hits)
    for kind in ('bill','committee','floor'):
        cases = [x for x in extra if x['kind']==kind]
        keys = [x['measure']+'/'+x['stage'] for x in cases]
        check(all(x['member_id'] is None for x in cases), 'control promotion')
        groups['control_'+kind] = dict(n=len(keys), own=[], peer=[], unresolved=keys)
    labels = [x['roll']+'/'+who for x in rows for who in x['separate_support_labels']]
    groups['other_support_labels'] = dict(n=len(labels),own=[],peer=[],unresolved=labels)
    groups['cosponsor_field'] = dict(n=len(rows),own=[],peer=[],unresolved=[x['roll'] for x in rows])
    return groups


def controls(calibration, passages=None):
    check(digest(calibration)==CAL, 'calibration drift')
    data = (HERE/'spans.json').read_bytes()
    check(digest(data)=='da52f97ad3b82476a00a2d5d307593b3166899888bd1df2d4c7111dd8a9a22a3','control drift')
    pins = json.loads(data)
    if passages is not None:
        check(set(passages)==set(pins), 'control omissions')
        for k,v in passages.items():
            check(digest(' '.join(v.split()).encode())==pins[k]['span_sha256'], 'control span '+k)
    cases = []
    for num,day,count in [('7733','2026-02-26',10),('6789','2025-12-17',2)]:
        cases.append(dict(measure='119hr'+num, day=day, stage='IH', kind='bill',
                          observation='introduced by Mrs. Foushee', sponsor_field='Valerie P. Foushee(NC)',
                          separate_cosponsor_labels=count, evidence=[num,num+'_detail','F000477'],
                          hold='no sponsor ID in rendered sources'))
    cases.append(dict(measure='118hr2640',day='2023-04-19',stage='Judiciary 115787 ANS #6',
                      kind='committee',observation='Massie of KY offered, passed by voice',
                      evidence=['committee','M001184'],hold='docket label only, PDF not rechecked'))
    index = {x['roll']:x for x in map(json.loads,calibration.splitlines())}
    for key in ('2023615','2023616','2026243','2026244'):
        r = index[key]
        seen = key in pins
        cases.append(dict(measure=r['measure'],day=r['offered'],stage=r['amendment'],kind='floor',
                          report=r['report'],part=r['part'],printed=r['printed'],roll=key,page=r['page'],
                          status_sha256=r['status_sha'],status_url=r['status'],
                          observation='Massie desk declaration' if seen else None,
                          evidence=[key,'M001184'] if seen else [],
                          hold='no sponsor XML or complete stage replay' if seen else 'index only, no offer replay'))
    for case in cases:
        case.update(member_id=None, evidence=[pins[k] for k in case['evidence']])
    return cases


def build(folder):
    raw = (folder/'next.ndjson').read_bytes()
    scope = audit.freeze(raw)
    bills = archive(scope)
    rows = audit.audit(raw)
    check(b''.join(map(enc,rows))==(audit.ROOT/'roles.ndjson').read_bytes(), 'prior role drift')
    before = audit.summarize(rows)
    for x in rows:
        r = scope[x['roll']]
        del x['status_identity'], x['status_check']
        try:
            x.update(bind(bills[r['measure']], r, x))
        except ValueError as exc:
            x.update(sponsor_id=None, hold=str(exc))
    extra = controls((folder/'calibration.ndjson').read_bytes())
    masks_by_id = {pid:masks(rows,pid,extra) for pid in PROFILES}
    stats = {pid:{k:dict(n=v['n'], **{g:len(v[g]) for g in ('own','peer','unresolved')})
                  for k,v in groups.items()} for pid,groups in masks_by_id.items()}
    summary = dict(before, status_identity_unresolved=sum(not x['sponsor_id'] for x in rows),
                   previous_unresolved=before['status_identity_unresolved'],
                   unique_status_ids=len({x['sponsor_id'] for x in rows if x['sponsor_id']}),
                   profile_masks=stats, control_denominators=Counter(c['kind'] for c in extra),
                   control_labels=sum(bool(c['observation']) for c in extra),
                   control_id_holds=sum(c['member_id'] is None for c in extra),
                   cosponsor_id_unavailable=sum(x.get('cosponsor_id_status')=='unavailable' for x in rows))
    return {'joined.ndjson':b''.join(map(enc,rows)), 'controls.ndjson':b''.join(map(enc,extra)),
            'masks.json':enc(masks_by_id),'summary.json':enc(summary)}


if __name__=='__main__':
    source, target = map(Path,sys.argv[1:])
    files = build(source)
    target.mkdir(exist_ok=False)
    for name,body in files.items():
        (target/name).write_bytes(body)
    print(files['summary.json'].decode())
