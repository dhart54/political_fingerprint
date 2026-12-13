# Missing printed identifiers

Frozen at 7c40d587 before source inspection. Select all remaining printed-identity cases whose sole flag is missing-printed-key. These three questions bring the 55-question audit from 44 to 47 identities, leaving eight unresolved, including six other printed-identity discrepancies. No ballot, role, editorial or profile coverage is awarded. The upstream H.Amdt. identifiers remain inherited.

|House roll|Clerk order|Report and floor designation|Base for amendment|Offer and recorded decision|
|---|---:|---|---|---|
|2023 219|2|118-59 B 2|Rules Committee Print 118-5, substitute open to amendment|H2391 and H2402–03|
|2023 341|5|118-147 A 10|118-11 deemed adopted|H3814 and H3841|
|2024 268|19|118-551 B 43|118-36 as modified by Part A, deemed adopted|H3995–96 and H4041–42|

All three were agreed to on **individual** recorded questions in Committee of the Whole. The printed heading, actual designation, postponement and redesignation support each link. A shared report or package authorization alone cannot establish membership. Report 118-59 also has a Part A No. 2 for H.R. 2494. The independently verified FAA Roll 361 package excludes No. 10. Earlier and later versions, bill passage, operative balances and enactment remain outside the proof.

* The initial FAA voice announcement favored the noes. The Clerk aggregate and recorded vote both give 243–191. The July 19 Daily Digest prints 243–139. Keep this conflict explicit and omit all tallies from the component. The linked section 546 at H3769–70 belongs to the initial floor substitute. The proposal to strike it is a separate text. No claim of uninterrupted intervening text or ultimate effect is made.
* For 268 the print and offer extractions agree, including the ambiguous section blank rendered as 9ll and the differing 8 and 10 U.S.C. note references. Withhold the whole body from the receipt pending visual comparison. Keep the independently verified question and decision.

proof.json records bounded official excerpts, including exact source URLs and PDF anchors. Page furniture and extraction control characters are omitted and whitespace collapsed. Nothing in the replay reads live vote lists. Scope, source receipts and upstream headers are pinned by SHA-256. The operator holds and the renderer projection are separate. Plain replay rejects projection drift. Use --write only for deliberate regeneration.

From the repository root with Python 3.11+, Node 24 and Bash

    sh checkpoints/printed/replay.sh
    cd frontend
    node --test tests/{printed-offers,individual-offers,en-bloc,rule-bridge,amendment-stage,verified-role,source-stage}.test.mjs
    CHROMIUM_PATH=/usr/bin/chromium node tests/role-phone.cjs

The last command requires lockfile dependencies. It tests the three receipts as static markup and runs the existing separate 320px layout controls. No live-profile reach, browser destination availability or human comprehension is established.
