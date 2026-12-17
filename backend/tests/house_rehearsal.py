"""One branch-creation rehearsal. No application DSN or production entry point."""
import json
import os
import re
from collections import Counter
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree as ET

import psycopg
from psycopg.rows import dict_row, tuple_row
from psycopg import sql
import test_normalized_vote_storage_postgres as fixture
from app.etl import current_congress_refresh as db, house_clerk_adapter as clerk
from app.etl import normalized_vote_storage as norm
from app.etl.vote_context import build_vote_contexts, _is_bipartisan_majority

ROLLS = [1, 56, 65, 95, 106, *range(324, 365)]
SKIP = {1, 106, 347}
TED = 'T000493'
BRANCH = 'refs/heads/dot/house-119-2-vote-rehearsal'


def check(ok, why):
    if not ok:
        raise ValueError(why)


def acquire():
    pins = Path(__file__).with_suffix('.sha256').read_text().splitlines()
    check([int(line.split()[0]) for line in pins] == ROLLS, 'missing or duplicate pin')
    files = {}
    for line in pins:
        number, digest = line.split()
        n = int(number)
        url = f'https://clerk.house.gov/evs/2026/roll{n:03}.xml'
        with urlopen(url, timeout=30) as response:
            check(response.url == url and response.status == 200, url)
            raw = response.read()
        actual = sha256(raw).hexdigest()
        print(url, actual)
        check(actual == digest, f'changed XML {n}, expected {digest}')
        files[n] = raw
    return files


def plan(files):
    check(sorted(files) == ROLLS, 'incomplete batch')
    batch, voters, totals = [], {}, Counter()
    for n, raw in files.items():
        root = ET.fromstring(raw)
        meta = root.find('vote-metadata')
        get = lambda tag: (meta.findtext(tag) or '').strip()
        date = clerk._normalize_house_action_date(get('action-date'))
        check(root.tag == 'rollcall-vote' and get('congress') == '119'
              and get('session') == '2nd' and int(get('rollcall-num')) == n
              and get('chamber') == 'U.S. House of Representatives'
              and '2026-01-01' <= date <= '2026-12-15' and get('vote-question'), n)
        roster, count, official_ballots = {}, Counter(), {}
        for row in root.findall('vote-data/recorded-vote'):
            p = row.find('legislator')
            bio, party, state = (p.attrib[k] for k in ('name-id','party','state'))
            check(re.fullmatch('[A-Z][0-9]{6}', bio) and bio not in roster
                  and p.get('bioguide-id', bio) == bio and party in ('R','D','I')
                  and voters.setdefault(bio, state) == state, (n,bio))
            if bio == TED:
                check((state,party,p.get('sort-field')) == ('OK','R','Tedford')
                      and date >= '2026-11-30', 'Tedford identity')
            roster[bio] = dict(id=bio, party=party)
            ballot = clerk._normalize_vote_position(row.findtext('vote'))
            official_ballots[bio] = ballot
            count[ballot] += 1
        for pos in ('yea','nay','present','not_voting'):
            tag = pos.replace('_','-') + '-total'
            check(count[pos] == int(get('vote-totals/totals-by-vote/'+tag)), (n,pos))
        check(roster and (TED in roster) == (n >= 328), (n,'Tedford coverage'))
        print(n,date,get('legis-num'),get('vote-question'),get('vote-result'),dict(count))
        totals['all'] += len(roster)
        if n in SKIP:
            try:
                clerk._parse_house_bill_reference(get('legis-num'))
            except ValueError:
                pass  # Independently pinned exclusions with no supported reference.
            else:
                raise ValueError((n,'unexpected bill reference'))
            continue
        roll,bill,votes = clerk._parse_roll_call(ET.ElementTree(root),
            legislators_by_bioguide=roster, supplemental_legislators=[], congress_bill_lookup={})
        check(db._roll_key(roll) == ('house',119,2,n), n)
        check(len(votes) == len(official_ballots) and
              {v['legislator_id']:v['position'] for v in votes} == official_ballots,
              (n,'adapter differs from an official member ballot'))
        totals['eligible'] += len(votes)
        totals['Tedford'] += int(TED in roster)
        # The adapter's description may describe a motion, not the bill.
        bill['title'] = '[Rehearsal only] ' + bill['id']
        contexts = build_vote_contexts(legislators=list(roster.values()), roll_calls=[roll], votes_cast=votes)
        result = get('vote-result').lower()
        check(result in ('passed','failed','agreed to','rejected','not agreed to'), (n,result))
        # A failed supermajority question can have more yeas than nays.
        won = result in ('passed','agreed to')
        for c in contexts:
            c['final_result'] = 'passed' if won else 'failed'
            c['winning_position'] = 'yea' if won else 'nay'
            c['bipartisan_majority'] = _is_bipartisan_majority(
                party_totals=c['party_vote_totals'], winning_position=c['winning_position'])
            c['member_voted_with_winning_side'] = (c['member_position']==c['winning_position']
                if c['member_position'] in ('yea','nay') else None)
        batch.append((roll,bill,votes,contexts))
    print('reconciled',dict(totals),'excluded',sorted(SKIP))
    check(len(batch)==43 and totals==dict(all=19879,eligible=18585,Tedford=36), 'batch mismatch')
    return batch,voters


class Injected(Exception):
    pass


def apply(conn, batch, voters, inject=False):
    changes = Counter()
    with conn.transaction(), conn.cursor(row_factory=tuple_row) as cur:
        cur.execute("SELECT bioguide_id,state FROM legislators WHERE chamber='house'")
        known = dict(cur)
        bad = sorted(b for b,s in voters.items() if b != TED and known.get(b)!=s)
        check(not bad, ('fixture roster missing or mismatched',bad))
        if TED not in known:
            changes['legislators'] += db._insert_legislators(cur,[dict(
                bioguide_id=TED,name_display='Mark Tedford',state='OK',district='01',
                party='R',chamber='house',in_office=True)])
        cur.execute("SELECT name_display,state,district,party,chamber FROM legislators WHERE bioguide_id=%s",(TED,))
        check(cur.fetchone()==('Mark Tedford','OK','01','R','house'), 'https://clerk.house.gov/Members/T000493')
        ids = db._fetch_legislator_id_map(cur)
        for roll,bill,votes,contexts in batch:
            key = db._roll_key(roll)
            bk = db._bill_key_from_ref(roll['bill_ref'])
            bills = db._fetch_bill_id_map(cur,{bk})
            if not bills:
                changes['bills'] += db._insert_bills(cur,[bill])
                bills = db._fetch_bill_id_map(cur,{bk})
            rolls = db._fetch_roll_call_id_map(cur,{key})
            new = not rolls
            if new:
                changes['roll_calls'] += db._insert_roll_calls(cur,[roll],bills)
                rolls = db._fetch_roll_call_id_map(cur,{key})
            rid = rolls[key]
            mapping = ({roll['id']:key},{b:b for b in voters},rolls,ids)
            if new:
                changes['votes_cast'] += db._insert_votes_cast(cur,votes,*mapping)
            changes['vote_context_members'] += norm.write_contexts(cur,norm.mapped_contexts(contexts,*mapping))
            cur.execute("SELECT bill_id,vote_date::date::text,question,description,source_url FROM roll_calls WHERE id=%s",(rid,))
            check(cur.fetchone()==(bills[bk],roll['vote_date'],roll['question'],roll['description'],roll['source_url']), key)
            cur.execute("""SELECT l.bioguide_id,v.position,m.member_position FROM votes_cast v
                JOIN legislators l ON l.id=v.legislator_id
                JOIN vote_context_members m USING(roll_call_id,legislator_id)
                WHERE v.roll_call_id=%s""",(rid,))
            check(sorted(cur.fetchall())==sorted((v['legislator_id'],v['position'],v['position']) for v in votes),key)
            if inject and key[-1]==325:
                raise Injected
        return +changes


def snapshot(conn, omit=None):
    # Aggregate hashes only. Exclude the first transaction to verify all old rows.
    tables = conn.execute("SELECT tablename FROM pg_tables WHERE schemaname='public'").fetchall()
    result = {}
    for row in tables:
        name = row['tablename']
        query = sql.SQL("""SELECT count(*) AS n,md5(string_agg(h,'' ORDER BY h)) AS digest
            FROM (SELECT md5(r::text) h FROM public.{} r WHERE xmin::text<>%s) s""")
        result[name] = conn.execute(query.format(sql.Identifier(name)),(omit or '',)).fetchone()
    return result


def complete_disposable_roster(conn):
    # These two entries already exist in Green. Only the historical test fixture
    # needs them; the backfill must not count them as rows it proposes to add.
    verified = (
        ('B001328', 'Everton Blair Jr.', 'GA', '13', 'D', 'house'),
        ('W000832', 'Aisha Wahab', 'CA', '14', 'D', 'house'),
    )
    columns = ('bioguide_id', 'name_display', 'state', 'district', 'party', 'chamber')
    with conn.transaction(), conn.cursor(row_factory=tuple_row) as cur:
        for expected in verified:
            source = 'https://clerk.house.gov/Members/' + expected[0]
            cur.execute("""SELECT bioguide_id,name_display,state,district,party,chamber
                FROM public.legislators WHERE bioguide_id=%s""", (expected[0],))
            row = cur.fetchone()
            if row is None:
                new_record = dict(zip(columns,expected),in_office=True)
                check(db._insert_legislators(cur,[new_record]) == 1, ('fixture insert failed',source))
                cur.execute("""SELECT bioguide_id,name_display,state,district,party,chamber
                    FROM public.legislators WHERE bioguide_id=%s""", (expected[0],))
                row = cur.fetchone()
            check(row == expected, ('fixture roster identity conflict',source))
            print('verified disposable baseline member',source)


def rehearse(conn,batch,voters):
    print('PostgreSQL',conn.info.server_version,'fixture',fixture.FIXTURE.name)
    check(conn.info.server_version//10000==17 and conn.info.dbname=='house_rehearsal'
          and conn.execute("SELECT count(*) AS n FROM pg_tables WHERE schemaname='public'").fetchone()['n']==0,
          'expected empty PG17 service')
    check(sha256(fixture.FIXTURE.read_bytes()).hexdigest() ==
          '5c3bbf50327d3a531cec21518b9165b68f8d05a7866a20e3c3d421260a916f7d','baseline changed')
    conn.execute("SET timezone='UTC'")
    metadata,tables = fixture.load_fixture()
    print('fixture date',metadata['captured_at'])
    fixture.reset_database(conn,tables)
    del tables
    conn.execute(fixture.MIGRATION.read_text())
    complete_disposable_roster(conn)
    keys = {db._bill_key_from_ref(r['bill_ref']) for r,*_ in batch}
    with conn.cursor(row_factory=tuple_row) as cur:
        missing = keys - db._fetch_bill_id_map(cur,keys).keys()
        check(not db._fetch_roll_call_id_map(cur,{db._roll_key(r) for r,*_ in batch}), 'existing target roll')
    print('unique source keys',len(keys),'need authoritative titles on this fixture',sorted(missing))
    before = snapshot(conn)
    seq = fixture.sequence_state(conn)
    try:
        apply(conn,batch,voters,True)
    except Injected:
        check(snapshot(conn)==before,'rollback mismatch')
        print('rollback preserved rows; sequences advanced',
              sorted(k for k,v in fixture.sequence_state(conn).items() if v!=seq[k]))
    else:
        raise RuntimeError('injection did not run')
    expected = Counter(legislators=1,bills=len(missing),roll_calls=43,votes_cast=18585,vote_context_members=18585)
    with conn.transaction():
        first = apply(conn,batch,voters)
        # Inner transaction is a savepoint. Read the inserted rows' actual xmin.
        xid = conn.execute("SELECT xmin::text AS id FROM legislators WHERE bioguide_id=%s",(TED,)).fetchone()['id']
        after = snapshot(conn)
        diff = {k:v['n']-before[k]['n'] for k,v in after.items() if before[k]!=v}
        check(diff==dict(+expected) and first==expected and snapshot(conn,xid)==before, 'unexpected diff')
    print('first commit',diff)
    seq = fixture.sequence_state(conn)
    check(not apply(conn,batch,voters),'repeat inserted rows')
    check(snapshot(conn)==after and fixture.sequence_state(conn)==seq,'repeat drift')
    print('repeat unchanged including sequences')
    print('Fixture only. No Green parity or approval. Verify bill titles separately.')
    print('Fixture-relative new measure keys',len(missing),'; 32 is the separate Green projection, not asserted here.')


if __name__ == '__main__':
    check(os.getenv('GITHUB_REF')==BRANCH and os.getenv('GITHUB_EVENT_NAME')=='push'
          and os.getenv('GITHUB_REPOSITORY')=='dhart54/political_fingerprint'
          and os.getenv('GITHUB_RUN_ATTEMPT')=='1','dedicated CI only')
    print('commit',os.environ['GITHUB_SHA'],'Tedford https://clerk.house.gov/Members/T000493')
    batch,voters = plan(acquire())
    with psycopg.connect(host='db',port=5432,dbname='house_rehearsal',user='postgres',
                         autocommit=True,row_factory=dict_row) as conn:
        rehearse(conn,batch,voters)
