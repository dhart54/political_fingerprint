# Frozen-reader import boundary and Health Roll 151

## Historical scope

The [December 9 cutoff summary](../2026-12-13-profile-coverage.md) at
7e6706fd5d7cd9236084c1ecad40a6fdf1f800b8 describes the historical frozen
reader, before held-517. The per-profile partition is 242 reviewed, three
held and 1,704 unjoined out of 1,949. The 40 and 38 linked counts belong to
that edition. The subsequent verified-517 edition reports 243 reviewed.
Do not use those later counts or supplements to populate the earlier edition.

Neither approved bootstrap ZIP contains a stripped reviewed register.
The summary archive digest cannot authenticate a differently encoded export.
No real register was imported. No private files, ballots or per-profile
output belong in this checkpoint.

## Proposed offline contract

The validator accepts only an already stripped UTF-8 JSON document with
edition, profile and questions. Each of the 245 distinct rows carries only
profile, canonical House action, measure ID, question kind, document stage,
area codes or null, state and proof. The unjoined remainder stays outside
the file. The categories in manifest.py are deliberately limited. An
unsupported procedural type needs review before import. Never map it to
a different question to satisfy a count.

Each proof has five slots. Source and reader are references to the exact
source receipt and matching expanded route. Change, outcome and role are
separate. Values are SHA-256 references or null. No arbitrary strings,
embedded URLs, names, vote choices or metadata extensions are accepted.
Held rows have no proof or trusted stage. Null does not indicate absence of
activity. Linkability is distinct from verified reader comprehension.

Supply each file digest independently of the document, with an approved
profile and release. Do not compute a trust anchor from an incoming file.
The tests generate their own synthetic oracles solely for mutation checks.
The synthetic edition uses invented profile labels, held keys and content.
The real historical edition has separate owner and hold checks.

The resolver requires a separately verified, mark-free evidence store.
It looks up edition, profile, action, measure, question, stage and field
and verifies the exact bytes. A digest alone cannot verify who sponsored
an action or what a proposal meant. No route fetch, automatic promotion or
reader rendering occurs. The existing native receipt gate can check
specific supplied actions but has no authenticated full-register handoff
here. Live reopening and the area distribution remain untested.

## Independent public Health check

The [four-area audit](../area-audit/README.md) had later Health events but
no independently compared House proposal. The new [extracts](health.json)
address the earlier House stage without joining it to any profile.

* [Clerk Roll 151](https://clerk.house.gov/Votes/2025151) identifies House
  passage of H.R. 2483 on June 4, 2025. The [House floor recap](https://repcloakroom.house.gov/floor/wednesday-june-4th-2025/)
  reports passage 366–57. Roll 150 was a separate amendment.
* The [floor schedule](https://docs.house.gov/floor/Default.aspx?date=2025-06-02)
  links [Rules Committee Print 119-4, page 3](https://docs.house.gov/billsthisweek/20250602/RCP_H2483_xml%20%28002%29.pdf#page=3).
  [H. Res. 458](https://www.govinfo.gov/content/pkg/BILLS-119hres458eh/html/BILLS-119hres458eh.htm)
  deemed that substitute adopted in place of the committee recommendation.
  The four [Report 119-130 Part A](https://www.govinfo.gov/content/pkg/CRPT-119hrpt130/html/CRPT-119hrpt130.htm)
  instructions add material to Titles II, II, IV and III respectively.
  This identifies their targets without assuming adoption.
* Title I §103(a)(1)(B) in the [House-engrossed text](https://www.govinfo.gov/content/pkg/BILLS-119hr2483eh/html/BILLS-119hr2483eh.htm)
  replaces “opioids” with “substances causing overdose” in Public Health
  Service Act §392A(a)(2)(D). Compare the substitute's page 3 lines 5–13
  to the engrossed instruction with only heading case, dash and quotation
  typography normalized after joining line wraps. This narrow result
  establishes neither funding nor service delivery. No later law is used.

## Replay

From this directory with Python 3.11+ and the neighboring area audit available

    python -B -m unittest test_stripped
    python -B health.py
    (cd ../area-audit && python -B -m unittest test_area && python -B area_audit.py | sha256sum)

The digest in the area audit README identifies its newly edition-labelled
report. The separate Health check does not revise that historical baseline.
