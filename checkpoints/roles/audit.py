"""Question-bounded comparison of designation, presentation and debate roles."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent/'hr4665'))
import transfer
from transfer import base, check, enc, digest, fp, clean, parse, TITLE

SCOPE = '914fe84fed5a63e0d1a39477d3d9e42348ce6f0092cd58961a2de3c0350a2777'
PINS = '38a95167393337f3025367c93dc33e40fcbf15440ccd8e3f6e901829ba0b1f4c'
HOLDS = {'2023462','2023485','2023492','2026149'}
TURN = re.compile(r"\b(?:(?:Mr|Mrs|Ms|Miss)\. ([A-Z][A-Z'-]+(?: [A-Z][A-Z'-]+)*)(?: of ([A-Za-z ]+))?\.|The (?:Acting )?CHAIR(?: \(.*?\))?\.) ")
OWN = re.compile(r'\bmy amendment\b', re.I)
# Only direct, affirmative speech about the pending amendment. No attribution
# from party, a vote demand, time control, subject support or a third party.
SUPPORT = re.compile(
    r"\bI (?:rise (?:this morning )?in (?:strong )?support of |rise to support |"
    r"am in strong support of |strongly support |join my colleagues in support of |"
    r"want to speak in support of |would encourage adoption of |urge (?:adoption|passage|support) of |"
    r"(?:urge|ask|encourage) (?:all (?:of )?)?(?:my colleagues|Members|the House|everyone|them) "
    r"to (?:support |adopt |vote (?:in favor of |for |in support of )))"
    r"(?:this (?:bipartisan |vital |commonsense )?|the (?:Taylor Greene )?|my (?:colleague(?: from Arizona)?'s )?|the gentleman's )amendment\b"
    r"|\bthis amendment, which I also supported\b", re.I)


def freeze(raw):
    queue, part_d = transfer.run(raw)
    _, part_b, _ = base.run(raw)
    exact = [r for r in queue if r['status']=='exact']
    check(len(exact)==39 and digest(b''.join(map(enc,exact)))==SCOPE, 'changed partition')
    check(digest((ROOT/'scope.ndjson').read_bytes())==SCOPE, 'changed freeze')
    check({r['roll'] for r in queue if r['status']=='unresolved'}==HOLDS,'lost hold')
    for folder,rows in [('hr4665',part_d),('stage-verifier',part_b)]:
        check((ROOT.parent/folder/'accepted.ndjson').read_bytes()==b''.join(map(enc,rows)),
              'accepted receipt drift')
    all_rows = base.scope(raw)
    return {r['roll']:all_rows[r['roll']] for r in exact}


def once(rows):
    keys = [r['amendment'] for r in rows]
    check(len(keys)==len(set(keys)), 'shared amendment requires separate procedural bridge')


SHORT = re.compile(r"\bI (?:urge (?:adoption|passage|support),|(?:ask|urge) my colleagues to support (?:this\.|it,))",re.I)


def anchor(floor, pos, end, first):
    pages = re.findall(r'\[\[Page (H\d+)\]\]',floor[:pos])
    return dict(page=pages[-1] if pages else first, offset=pos, length=end-pos,
                sha256=fp(floor[pos:end]))


def speech(floor, presenter, state, first):
    turns = list(TURN.finditer(floor))
    signals = {}
    for i,m in enumerate(turns):
        if not m[1]:
            continue
        label = m[1] + (' of '+m[2] if m[2] else '')
        is_presenter = m[1] == presenter.upper()
        if is_presenter:
            check(not m[2] or m[2] == state, 'conflicting floor label')
            label = 'presenter'
        stop = turns[i+1].start() if i+1<len(turns) else len(floor)
        for kind, rule in [('self_reference',OWN), ('support',SUPPORT), ('short_appeal',SHORT)]:
            cue = rule.search(floor,m.end(),stop)
            if not cue or (kind!='support' and not is_presenter):
                continue
            signals.setdefault(label,{}).setdefault(kind,dict(
                turn=anchor(floor,m.start(),m.end(),first),
                phrase=anchor(floor,cue.start(),cue.end(),first)))
    return signals


def observe(row, packet, ref):
    # Recheck complete official stage passages and their frozen fingerprints.
    module = transfer if row['measure']=='118hr4665' else base
    e = module.extract(packet)
    check(e==ref, 'stage passage drift')
    floor, report = clean(packet['floor']), clean(packet['report'])
    number, named, home = parse(r'(\d+)\. An Amendment To Be Offered by Representative '
        r'([\w-]+) of (.+?) or (?:His|Her) Designee, Debatable for \d+ Minutes .+',report,'report')
    boundary = floor.index(' The Acting CHAIR. The Clerk will designate the amendment.')
    opening = floor[:boundary]
    num, presenter, speaker, location, declaration = parse(base.HEADING +
        r'.*?House Report [0-9-]+\. '+TITLE+r' ([A-Z-]+)(?: of ([A-Za-z ]+))?\. (.+)',
        opening, 'speaker declaration')
    check(number==num==row['printed'] and presenter.upper()==speaker,'heading collision')
    check(not location or location==e['offer']['state'],'jurisdiction collision')
    direct = re.fullmatch(r'Mr\. Chair, I have an amendment at the desk\.', declaration)
    designee = re.search(r'as the designee of (?:the gentleman from ([A-Za-z ]+) \()?'
                         +TITLE+r' ([A-Za-z-]+)(?: of ([A-Za-z ]+))?\)?(?:,|\.)',declaration)
    check(bool(direct) != bool(designee), 'uncertain declaration')
    if designee:
        check(designee[2]==named and (designee[1] or designee[3] or home)==home,'wrong principal')
    first = e['offer']['page']
    return dict(number=number,named=named,home=home,presenter=presenter,
                state=e['offer']['state'],declaration='designee' if designee else 'direct',
                for_person=designee[2] if designee else None,
                opening=anchor(floor,0,boundary,first),signals=speech(floor,presenter,e['offer']['state'],first),
                floor_sha256=fp(floor),report_sha256=fp(report))


def classify(row, e, proof):
    check(row['printed']==proof['number']==e['report']['number']==e['question']['number'],
          'wrong item')
    check(proof['named']==e['report']['name'] and proof['home']==e['report']['state'],
          'report conflict')
    check(proof['presenter']==row['speaker']==e['offer']['presenter']==e['question']['presenter']
          and proof['state']==e['offer']['state']==e['question']['state'],'presenter conflict')
    for k in ('floor','report'):
        check(proof[k+'_sha256']==e['hashes'][k], 'passage drift')
    check(proof['for_person']==e['offer']['designee_for'], 'designee conflict')
    signals = proof['signals'].get('presenter',{})
    if proof['declaration']=='designee':
        check(proof['for_person']==proof['named'] and proof['presenter']!=proof['named'],
              'ambiguous delegation')
        return 'explicit_designee'
    check(proof['declaration']=='direct' and not proof['for_person']
          and (proof['named'],proof['home'])==(proof['presenter'],proof['state']),
          'unclear direct identity')
    if 'self_reference' in signals:
        return 'direct_self_reference'
    if 'support' in signals:
        return 'direct_explicit_support'
    return 'direct_presentation_only'


def status_metadata(rows, directory):
    """Optional local public BILLSTATUS verification. Only amendment sponsor fields."""
    out = {}
    if directory is None:
        return out
    for measure in sorted({r['measure'] for r in rows.values()}):
        path = directory/('BILLSTATUS-'+measure+'.xml')
        if not path.is_file():
            continue
        data = path.read_bytes()
        group = [r for r in rows.values() if r['measure']==measure]
        check(all(digest(data)==r['status_sha'] for r in group),'status digest drift')
        bill = ET.fromstring(data).find('bill')
        check(bill is not None and ''.join(bill.findtext(k,'').lower() for k in
              ['congress','type','number'])==measure,'wrong status bill')
        for r in group:
            matches = [a for a in bill.findall('amendments/amendment') if
                       ''.join(a.findtext(k,'').lower() for k in ['congress','type','number'])
                       ==r['amendment']]
            if len(matches)!=1:
                continue
            sponsors = matches[0].findall('sponsors/item')
            if len(sponsors)!=1:
                continue
            sp=sponsors[0]
            label=sp.findtext('lastName','')
            member=sp.findtext('bioguideId','')
            if label and re.fullmatch(r'[A-Z]\d{6}',member):
                out[r['roll']]=dict(status_surname=label,bioguide=member,
                    same_surname_as_presenter=label.casefold()==r['speaker'].casefold())
    return out


def pins():
    raw=(ROOT/'observations.json').read_bytes()
    check(digest(raw)==PINS,'observation drift')
    return json.loads(raw,object_pairs_hook=base.unique)


def audit(raw, passages=None, directory=None):
    rows=freeze(raw)
    once(rows.values())
    prior=pins()
    refs={**base.pinned(),**transfer.pinned()}
    status=status_metadata(rows,directory)
    check(rows.keys()==prior.keys(),'input drift')
    if passages is not None:
        check(isinstance(passages,dict) and passages.keys()<=rows.keys(),'outside accepted set')
    result=[]
    for key,r in rows.items():
        e=refs[key]
        item=dict(roll=key,measure=r['measure'],amendment_inherited=r['amendment'],
                  report=r['report'],part=r['part'],printed=r['printed'],
                  offer_day_et=r['offered'],recorded_day_et=r['recorded'],
                  offer_page=r['page'],question_page=e['question']['question_page'],
                  roll_page=e['question']['roll_page'],sources=dict(e['urls'],status_url=r['status']),
                  status_sha256=r['status_sha'],status_identity=status.get(key),
                  status_check='matched frozen Clerk surname' if 'sponsor-check' not in r['flags']
                  else 'unresolved',clerk_label=e['clerk']['descriptor'],
                  member_vote='not examined',proposal_credit=0,review_credit=0)
        try:
            p=prior[key]
            if passages is not None:
                check(key in passages,'absent role passages')
                check(observe(r,passages[key],e)==p,'role evidence drift')
            role=classify(r,e,p)
            item.update(role=role,report_named=p['named']+' of '+p['home'],
                        presenter=p['presenter']+' of '+p['state'],designee_for=p['for_person'],
                        presenter_signals=sorted(p['signals'].get('presenter',{})),
                        separate_support_labels=sorted(k for k in p['signals'] if k!='presenter'),
                        proof_sha256=digest(enc(p)))
        except ValueError as exc:
            item.update(role='unresolved',reason=str(exc))
        result.append(item)
    return result


def summarize(rows):
    roles=Counter(r['role'] for r in rows)
    return dict(questions=len(rows),distinct_amendments=len({r['amendment_inherited'] for r in rows}),
                roles=roles,holds=sorted(HOLDS),status_identity_unresolved=sum(
                    r['status_identity'] is None for r in rows),
                support_label_question_pairs=sum(len(r.get('separate_support_labels',[])) for r in rows),
                questions_with_separate_support=sum(bool(r.get('separate_support_labels')) for r in rows),
                member_votes_examined=0,review_credit=0,proposal_credit=0)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('queue',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--passages',type=Path)
    parser.add_argument('--status-dir',type=Path)
    args=parser.parse_args()
    parts=None
    if args.passages:
        parts=json.loads(args.passages.read_bytes(),object_pairs_hook=base.unique)
        check(isinstance(parts,dict),'invalid passages')
    rows=audit(args.queue.read_bytes(),parts,args.status_dir)
    args.out.mkdir(exist_ok=False)
    (args.out/'roles.ndjson').write_bytes(b''.join(map(enc,rows)))
    (args.out/'summary.json').write_bytes(enc(summarize(rows)))
    print('Pinned role observations' if parts is None else 'Rechecked supplied official passages')
    print(enc(summarize(rows)).decode(),end='')


if __name__=='__main__':
    main()
