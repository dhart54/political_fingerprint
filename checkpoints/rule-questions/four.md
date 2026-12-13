# Four remaining resolution amendments

At 5878488f2f4621de699c201207900ae29545f479 the [previous replay](README.md)
left four resolution amendments. Before result lookup, freeze every such row
as [four.ndjson](four.ndjson), SHA-256
57812b1e8814342fcb24f2b7d91080b60fd929153f7d404313e8df99e545c57e.
Run `sh checkpoints/rule-questions/replay.sh four` at the repository root.
The first JSON line is the previous partition. The second line with newline
has SHA-256 25989cab3b144b38da6d9c9edf464db27ec21abae0311730991e93e7cb42cbb6.

Each amendment is one question. Compare the Clerk header with the floor offer,
question and result and with the named sequence in the Daily Digest. Verify the
resolution question independently. Only then compare the reported rule with the
adopted rule where one exists. The [packet](four.json) pins selected official
extracts. PDF line wraps and discretionary breaks are joined. Each question,
roll marker and outcome is a separate excerpt. No ballot list is included.
House dates are local. Issue dates can differ.

| Amendment | Resolution | Record issue and pages | Procedural boundary |
|---|---|---|---|
| [293](https://clerk.house.gov/Votes/2023293) | [294](https://clerk.house.gov/Votes/2023294) | [July 12, 2023, H3229–31](https://www.govinfo.gov/content/pkg/CREC-2023-07-12/pdf/CREC-2023-07-12-house.pdf#page=19) | H. Res. 582 §5 bars consideration of Part B No. 60 under that rule. |
| [188](https://clerk.house.gov/Votes/2025188) | [189](https://clerk.house.gov/Votes/2025189) | [July 2, 2025, H3056–59](https://www.govinfo.gov/content/pkg/CREC-2025-07-02/pdf/CREC-2025-07-02-house.pdf#page=18) | H. Res. 566 adds a previous-question provision governing a motion to concur. The rule passed July 3. |
| [40](https://clerk.house.gov/Votes/202640) | [41](https://clerk.house.gov/Votes/202641) | [January 22, 2026, H1183–85](https://www.govinfo.gov/content/pkg/CREC-2026-01-22/pdf/CREC-2026-01-22-house.pdf#page=9) | H. Res. 1014 §2 deems its §7 amendment adopted for H.R. 7147. |
| [123](https://clerk.house.gov/Votes/2026123) | [124](https://clerk.house.gov/Votes/2026124) | [April 16, 2026, H2953–55](https://www.govinfo.gov/content/pkg/CREC-2026-04-16/pdf/CREC-2026-04-16-house.pdf#page=27) | Both votes failed April 17. No amended H. Res. 1175 or deemed adoption follows. |

* **Cole.** The [report](https://www.govinfo.gov/content/pkg/CRPT-118hrpt141/html/CRPT-118hrpt141.htm)
  identifies No. 60 as a parole-in-place proposal concerning veterans. The
  adopted text adds §5 to the reported rule. The amendment vote did not
  decide the merits of No. 60 or pass H.R. 2670. Comparison adjusts the
  section-heading case and the dash in the report citation.
* **Foxx, July.** The complete reported text plus the offered sentence
  matches the adopted rule. The House decided concurrence in the Senate
  amendment to H.R. 1 separately on [190](https://clerk.house.gov/Votes/2025190).
* **Foxx, January.** The offered replacement §2 and appended §7 lead to
  [House-engrossed H.R. 7147 §554](https://www.govinfo.gov/content/pkg/BILLS-119hr7147eh/html/BILLS-119hr7147eh.htm).
  The operative repeal language matches. Preserve the differing blank section
  markers and quotation delimiters. The separate engrossment correction in
  H. Res. 1016 addresses §230(b). The [House passage question](https://clerk.house.gov/Votes/202642)
  is distinct. No enacted repeal is established here.
* **Scott.** The offered first section would have deemed Rules Committee
  Print 119–25 adopted for H.R. 8035. The failed vote establishes no effect
  for that print. The Digest separately records House action on H.R. 8322.
  Do not substitute its extension date or imply a second recorded vote on
  that bill. The print's substantive terms remain outside this check.

34 prior identities plus four newly matched questions leave 17 of 55 open.
Only these four amendment rolls enter the delta. No rule or associated bill
roll is counted again. Retain all index flags, inherited identifiers and
formal-role holds, including the Scott presenter discrepancy. No change to
strict text acceptance, reviewed marks, reader coverage or editorial output.

## Native optional rule detail

The four-case replay also regenerates the actor-free projection in memory
and compares it byte for byte with frontend/lib/ruleBridges.mjs. Each
question has a separate ordered path. The original amendment needs the
reported version, floor proposal, recorded question and Clerk header.
The resolution needs its own Record and Clerk outcome and the Digest
linking the two actions. The three successful paths also require the
adopted rule. The failed path ends with the Digest. Hashes cover selected
extracts only. Floor links use PDF page numbers for the House-only issue.

The native selector uses bundled pins by default. An explicitly supplied
rule_bridge or third argument must match the entire pin. A mismatch,
missing packet, stale profile or inconsistent original action suppresses
only this supplemental section. No generic procedural inference or
replacement of existing copy. The component uses fixed descriptions and
pinned URLs. Rendering remains conditional on a compatible native row.

    sh checkpoints/rule-questions/replay.sh four
    cd frontend
    node --test tests/rule-bridge.test.mjs tests/source-stage.test.mjs tests/amendment-stage.test.mjs tests/verified-role.test.mjs
    export CHROMIUM_PATH=/usr/bin/chromium
    node tests/role-phone.cjs
    sh ../checkpoints/role-card/journey.sh

The browser uses synthetic mark-free responses and intercepted destinations.
It cannot measure actual reader coverage or official endpoint availability.
