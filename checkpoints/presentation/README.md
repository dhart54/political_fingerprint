# Individual floor presentations

The frozen family is every presentation discrepancy left by 61e7db79. The source-only replay advances exact question identity from 41 to 44 of 55. Eleven remain unresolved. Earlier holds are unchanged. Formal sponsor IDs, the upstream H.Amdt. crosswalk, review credit and member records remain outside this verification.

|House roll|Source and stage|Record and result|
|---|---|---|
|2023 60|H.R. 21, January 25 Record preprint 53, H326 under H.Res. 5 §5(a). Clerk order 35 is a different field.|Robert Garcia of California offered 53 on January 26, H384. The point of order reservation was withdrawn. Preliminary ayes, then rejected 199–230, H400–401.|
|2023 259|H.R. 277, Report 118-108 Part A 10, page 8. H.Res. 495 §2 made Rules Committee Print 118-6 the base for amendment.|Green of Texas offered 10 on June 14, H2910. Preliminary ayes, then rejected 207–225, H2917–18.|
|2023 260|Same base, Part A 11, page 8.|Green of Texas offered 11 on June 14, H2911. Preliminary noes, then rejected 213–221, H2918–19.|

Each offer, postponement and redesignation identifies an individual question. There is no package membership for these three. The June report allows a designee and the January preprint gives only a surname and state. The actual presenter comes from the floor heading, spoken offer and Clerk descriptor. No sponsor or proxy credit follows.

Use the operative offer for No. 11. The Digest paraphrases a failure to pass a resolution. The offered text instead specifies failure by either House to vote on passage within the defined period. A vote that fails and no vote are different events. The text was rejected. No inference about later law is supported.

proof.json contains bounded official excerpts and exact links. PDF body comparison removes line-wrap control characters and collapses whitespace only. Separate announcement and roll locators are retained. The January HTML preprint and June HTML floor lookups did not yield usable extracts. The cited official PDFs support the body comparisons. No fresh retrieval occurs during replay.

Run from the repository root with Python 3.11+ and Node 24

    sh checkpoints/presentation/replay.sh
    cd frontend
    node --test tests/{individual-offers,en-bloc,rule-bridge,amendment-stage,verified-role,source-stage}.test.mjs
    CHROMIUM_PATH=/usr/bin/chromium node tests/role-phone.cjs

Use Bash for brace expansion. The last test needs frontend lockfile dependencies and performs static receipt assertions plus the existing separate 320px layout check. Replay checks the generated module by default. Pass --write to regenerate only that module. The native receipt uses a preprint link for 53 and report labels for 10 and 11. Exact action, profile envelope, Clerk source and stage are required. A failed producer lookup withholds the addition. No real profile reach or live endpoint availability is measured.
