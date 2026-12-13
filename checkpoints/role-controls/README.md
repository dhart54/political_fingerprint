# Six historical controls · isolated role evidence delta

Baseline 055653231cf8ff7e9c8c9c0a61d637d28fb0041c. No reader additions.
[Source locators and passage fingerprints](observations.json) supplement six
of the [seven controls](../role-ledger/controls.ndjson). Judiciary ANS #6
remains outside this tranche. The 91 inventory records, four prior text holds
and reader bindings are unchanged.

| Control | Stage evidence | Remaining issue beyond formal identity |
|---|---|---|
| 119 H.R.7733 | Feb 26 2026 IH and GovInfo Sponsors field agree on Foushee | ID-bearing source digest needed |
| 119 H.R.6789 | Dec 17 2025 IH and GovInfo Sponsors field agree on Foushee | ID-bearing source digest needed |
| 2023615 | Nov 7 2023, 118-261 B59, H5518, Roll 615 | PDF section blank and split words |
| 2023616 | Nov 7 2023, 118-261 B60, H5519, Roll 616 | PDF section blank and split words |
| 2026243 | Jul 15 2026, 119-749 A8, H4518, H4525 Roll 243 | heading capitalization differs |
| 2026244 | Jul 15 2026, 119-749 A9, H4520, H4526 Roll 244 | offered body matches printed body, status join still open |

All four Record openings identify Massie at the desk. Each report permits a
designee. Each resumed question names the offerer, printed number, report,
earlier voice result, postponement and redesignation before its own roll
marker. Ayes prevailed by voice for 59 and 60, noes for 8 and 9. These are
intermediate proceedings. The printed designations, presenter's words,
Clerk descriptors and voice results supply no formal sponsor IDs. No vote
lists are required. The two GovInfo bill metadata fields give a full name
and jurisdiction separately from the cosponsors. Neither supplies a Bioguide ID.

## Reproduce

From this directory with Python 3.11+, English locale and sibling checkpoints:

    set -e
    sha256sum -c SHA256SUMS
    python -B -m unittest test_reconcile
    python -B reconcile.py | cmp - queue.ndjson
    python -B ../role-card/compile.py

Default replay checks the previous control file and pinned observations.
For fresh comparison, pass --spans with a local JSON object keyed by measure
for IH and year plus unpadded roll for floor. Each entry includes the URL
fields from sources and raw text fields named by span_sha256. Whitespace is
collapsed to single spaces, SHA-256 uses UTF-8. No text or mark lists in Git.

* IH print spans cover the first three bracketed headings, introduced spans
  the date through Committee on the Judiciary. Metadata spans start at
  119th Congress before Congress Session and end at the final cosponsor.
* Report spans start at the numbered designation in the text part and end
  before the separator. Offer spans start at the numbered heading and end
  after the Chair assigns five minutes each. Question spans start at the
  resumed numbered heading and end at the bracketed roll number, inclusive.
  For 2023 use the whole House daily PDF, pages 50/51 and 67/68 (one-based).
  The indexed extraction renders blank section numbers as three lowercase
  l characters and some word breaks as U+0002. Preserve those differences.
  For 2026 use the H4480 and H4523-3 granules. Passage drift stops replay.

## Authorized source handoff

[Queue](queue.ndjson) specifies four distinct official BILLSTATUS XML paths
and the exact scope per control. No copies in the approved bootstrap. The
7733 request returned a URL error and the other three sources were unavailable
through web retrieval. No retries or proxy substitution. Reuse only a sanctioned
local source handoff. Pass --handoff DIRECTORY with the exact basenames from
the URLs. The two floor files must match their frozen fingerprints. For each
bill provide an independently approved plain hex digest in a sibling file named
BILLSTATUS-119hrNNNN.xml.sha256. The optional run only emits review candidates
or conflicts. It never mutates the frozen queue or frontend. Positive status
cases in tests are synthetic. Review the Clerk calibration and disposition of
each remaining text hold before any scope change. The highest leverage inputs
are the two bill files and the single status file for 119 H.R.8595.
