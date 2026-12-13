# Report part conflicts

Frozen at be63696b before opening new sources. The cohort contains every remaining printed identity with exactly the printed-conflict flag. The prior 47 questions, FAA tally discrepancy and Higgins body hold replay first. Two additional independent questions pass, bringing the total to 49 of 55 with six unresolved. Floor part, recorded identity and extract fidelity are separate checks. No sponsor, ballot, general policy position, law, final passage or reader coverage is inferred.

|Case|Which text was in order|Disposition and boundary|
|---|---|---|
|2023 Roll 287, June 23|H.R. 3564 used Rules Committee Print 118-8 modified by 118-115 Part A. Part B No. 4 was separately offered at H3125. Both texts contain a section 7 with different headings.|Immediate recorded rejection at H3126. Show only the decision. The PDF extracts differ in a space after a dash and the hyphen in high-cost.|
|2023 Roll 575, November 2|H.R. 4821 was read under H.Res. 838. Part A No. 74 of 118-261 was separately designated at H5293. Part B is for H.R. 4820. The next amendment has the same presenter.|The floor recorded agreement at H5312. The rule, report, floor offer, resumed question and Digest support A. The Clerk header and frozen XML descriptor say B. Despite matching report and offered bodies, keep the entire join out of the compiler and denominator of verified identities.|
|2024 Roll 144, April 20|H.R. 8038 had Part D deemed adopted under H.Res. 1160. Part E No. 2 of 118-466 was separately offered at H2586.|Recorded agreement at H2615–16 after postponement. Use the exact HTML offer. A proposed reporting and briefing requirement cannot establish that a report was delivered.|

The bounded official extracts and PDF anchors in proof.json preserve the original contradictory fields. PDF lines are joined with spaces, removing extraction control characters and page furniture. For Roll 144 the PDF floor extraction loses a hyphen. The literal hyphen occurs in the report PDF, report HTML and unbroken Record HTML. Compare the full HTML bodies with whitespace collapsed and only the pinned final line break after that hyphen removed. No punctuation is rewritten. A mismatch withholds the text without using the PDF as fallback. The rule basis for 287 is the report and the actual floor declaration under H.Res. 524. Its separate EH lookup and the attempted floor HTML locator did not return usable material.

From repository root under Bash with Python 3.11+, Node 24 and frontend lockfile dependencies

    sh checkpoints/parts/replay.sh
    cd frontend
    node --test tests/{report-parts,printed-offers,individual-offers,en-bloc,rule-bridge,amendment-stage,verified-role,source-stage}.test.mjs
    export CHROMIUM_PATH=/usr/bin/chromium
    node tests/role-phone.cjs
    sh ../checkpoints/role-card/journey.sh

The default replay verifies the projection byte for byte. Pass --write to regenerate reportParts.mjs. The 360px journey exercises the local route with synthetic profile associations and no member positions. It verifies the exact offered text href, receipt changes, missing presentation on conflict and delayed-response isolation. Live endpoint availability and human comprehension remain untested.
