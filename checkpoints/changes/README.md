# Comparing the bill at the offer with the proposed edit

Scope is fixed to House 118, session 1 rolls 341 and 260, and session 2 roll 144. Both questions were already verified. The denominator stays 49 of 55. Run from the repository root with Python 3.11+, Bash, Node 24, lockfile dependencies and system Chromium

    sh checkpoints/changes/replay.sh
    cd frontend
    node --test tests/{offer-changes,report-parts,printed-offers,individual-offers,en-bloc,rule-bridge,amendment-stage,verified-role,source-stage}.test.mjs
    export CHROMIUM_PATH=/usr/bin/chromium
    node tests/role-phone.cjs
    sh ../checkpoints/role-card/journey.sh

Replay checks the printed and report-part audits and regenerates the three comparison pins in memory. Use --write for deliberate regeneration. Changes are additive to the expanded receipt. Both the starting text and its chronology must match the pinned comparison, along with the exact action, offer, decision and profile envelope. Explicit missing or conflicting comparison evidence leaves the previous receipt intact. No claim of enacted law, subsequent legal effect, actual reporting, individual voting or sponsorship is made.

## What was before the committee

* FAA. H.Res. 597 and the Record identify Rules Committee Print 118-11 as deemed adopted. The July 6 numbered print linked by the [House floor listing](https://docs.house.gov/floor/Default.aspx?date=2023-07-17) locates section 546 on pp. 518 line 10 through 520 line 9. The full section in the Record and the offered deletion are pinned by checkpoints/printed. From the start of amendments through the offer of No. 10, the Record shows adoption of No. 1 and three en bloc packages with 18, 20 and 17 designations. The chair also called numbers without a corresponding adopted text. The reviewed texts have no section 546 reference or page edit spanning pp. 518–520. The manager's p. 521 edit concerns section 547. No. 38 appends material at the end of subtitle A. Neither supplies a replacement section 546. The explanation is limited to deleting the specified provision and redesignating the following section. It does not estimate net training credits. The conflicting Digest tally remains withheld.
* Treasury. The introduced H.R. 8038 locates Division N section 3 at pp. 171–177. H.Res. 1160 deemed Part D adopted before further amendments. Its 13 page directions miss this span. The comparison uses the post-deeming text read into the Record at H2583–84. Part E No. 1 added material to Division C before No. 2 was offered. The exact No. 2 insertion from checkpoints/parts adds a separate Treasury duty. The presidential report's 180-day date, recurrence, exceptions and waiver belong to the starting text. The Treasury duty's 30 days run from enactment. The recorded committee decision followed postponement. No specific subsection letter is assigned to the insertion.

* Rejected exception. On June 14, 2023 the Committee of the Whole considered H.R. 277 using Rules Committee Print 118-6 as the deemed substitute under H.Res. 495. The [House floor listing](https://docs.house.gov/floor/Default.aspx?date=2023-06-12) links the May 31 print. The Record at H2903 sets out the substitute. The relevant text is proposed § 801(a)(3) and (b), print p. 4 lines 19–24 and p. 5 lines 10–21. Subsection (c) separately allows temporary presidential action in specified circumstances. The general rule is qualified accordingly.
* exception.json pins the first ten offers and their disposition at the time of No. 11. Nos. 4, 9 and 10 were postponed. The earlier p. 4 insertion follows line 7, outside the target. No. 8 adds § 808. This is a comparison of the target clauses only. No. 11 changed the timing language, proposed an exception in (b)(1) and added (b)(3). It did not strike (b)(2). The text specifies failure to vote on passage by either chamber, which the Digest paraphrase obscures. The exact offer specifies how days are counted, including the adjournment exclusion. No attempt is made to reconcile the competing provisions as law.
* The report, floor text, redesignation and decision are verified again from checkpoints/presentation. Clerk Roll 260 and H2918–19 agree on rejection, 213–221. Roll 259 is the same presenter and a different proposal. The receipt is limited to the effect of this vote. A later similar provision is outside the audit.

## Source boundaries

evidence.json stores bounded public extracts, page anchors, ordered designations, disposition lines and FAA text fingerprints. Headings and pages are PDF extraction witnesses. Embedded line numbers in print extracts are preserved. The comparison wording comes from the Record. The replay checks a reviewed chronology, not a general parser for legal effects.

For an independent rescan pass --extracts /absolute/path/to/bodies.json to replay.sh. Supply an array of four strings from the linked July 19 House Record granule, one per event, excluding debate. Use No. 1 from the first page-21 direction through the last sentence before debate, then each en bloc text from its first numbered component heading through the final body before debate. Exclude page headers, footers and extraction control characters. Join rendered lines with single spaces, retaining punctuation. The optional check repeats the complete text hashes, component order and page-span scans. Default replay uses pinned metadata without retrieving the full texts.

The synthetic local route checks 360px layout, the three exact hrefs and popup locations via intercepted responses, receipt changes, switching profiles and a delayed response. It does not test live PDF rendering, real profile coverage or reader comprehension.
