# H.R. 7567 · Two missing offer pages

Unreleased question-level evidence on afbf3b47aaef97f1c85e93379b924b022c02da13. The 593-row queue remains intact. Each output preserves its frozen route, including the missing-page flag. H.Amdt. 181 and 191 and XML digests are inherited. No member marks, review credit, proposal credit, legal conclusion or publication.

## April 29 issue, April 30 recorded votes

Both [floor offers](https://www.govinfo.gov/content/pkg/CREC-2026-04-29/html/CREC-2026-04-29-pt1-PgH3169.htm) match the full insertion instructions and text in [House Report 119-628 Part B](https://www.govinfo.gov/content/pkg/CRPT-119hrpt628/html/CRPT-119hrpt628.htm). The clocks below bracket events in Eastern time. They do not establish the exact minute of an offer. The [following issue](https://www.govinfo.gov/content/pkg/CREC-2026-04-30/html/CREC-2026-04-30-pt1-PgH3299-3.htm) redesignates each postponed question by printed number and presenter.

* **Bentz of Oregon, No. 2.** H3269 between 23:50 April 29 and midnight. The amendment would change the Clean Air Act renewable biomass definition. Both the printed and offered versions direct an amendment of clause (iv) but label its replacement (vi). The intended construction remains unresolved. Midnight falls during debate. At H3270 before 00:10 April 30, the Chair heard ayes and postponed proceedings following a recorded vote demand. Redesignation and tally appear on H3303, with the roll marker and outcome at H3304. [Roll 144](https://clerk.house.gov/Votes/2026144) failed 210–216 at 10:30.
* **Grothman of Wisconsin, No. 20.** H3277 between 00:50 and 01:00 April 30. It would require a report to congressional agriculture committees on SNAP food definition demonstration projects, including recommendations, within 120 days after all projects conclude. Voice ayes and postponement at H3278. [Roll 146](https://clerk.house.gov/Votes/2026146) agreed 416–8 at 10:38 on H3305. Offered §4114 matches [House-engrossed §4115](https://www.govinfo.gov/content/pkg/BILLS-119hr7567eh/html/BILLS-119hr7567eh.htm) in full after changing only the section number. No enactment inference.

**Exclusions.** The House-engrossed §4114 concerns hot rotisserie chicken and matches the printed section of No. 8. It cannot establish the content of No. 20. At H3279 Grothman identified himself as Hageman's designee for No. 22. Its different operative language and separate question at H3305–06 (roll 147) exclude it. Both comparisons are controls only. The Rules Committee base print PDF was unavailable during this check. Both motions insert new sections at subtitle ends and are independently specified by the report and Record. No base-print pagination is asserted.

## Verification

From a clean extraction of the bootstrap archive, follow INDEX.md for snapshot mode. Set QUEUE to the absolute path of out/next.ndjson. From this directory run

    export QUEUE
    sha256sum -c SHA256SUMS
    python -B -m unittest test_offers.Snapshot
    python -B offers.py "$QUEUE" | cmp - questions.ndjson

This reproduces the metadata joins and negative controls offline. The initial check also used temporary official passages with the following commands

    export SPANS
    python -B -m unittest test_offers
    python -B offers.py "$QUEUE" "$SPANS" | cmp - questions.ndjson

The optional input is JSON keyed by evidence.json source keys, each containing url and s (bounded text). Only SHA-256 digests of whitespace-collapsed UTF-8 passages and neutral observations are retained. The printed No. 2 line wrap in wildland-urban is joined for comparison. Preserve the original punctuation and clause labels.

Use GovInfo HTML. Printed items run from the numbered report heading through the last operative sentence, offers from the floor heading through the last operative sentence, and engrossed sections from the section heading to the last sentence. Postponements begin at the Chair's question and end at postponement. Roll spans run from the unfinished amendment heading through the bracketed roll number including any page marker. End spans contain the outcome and announcement sentences only. Clerk spans start at the roll heading including # and end at aggregate not voting, excluding navigation and links. Anchor suffixes preserve relative positions in the extraction views, not stable source citations. Each hashes one page or clock marker as indexed by PAGES and CLOCK, plus 1182 (10:30) and 2145 (10:38). The original page and clock order was checked manually. A receipt replay does not independently retrieve sources.
