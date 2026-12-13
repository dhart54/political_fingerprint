# H.R. 4665 before House Rolls 463–465

September 28, 2023, Committee of the Whole. This extends the
[numbered print audit](../numbered-print/README.md) without changing its
snapshot. The three existing Part D offers and recorded rejections remain
the only reader scope. No new question or attribution is credited.

## What changed before the questions

1. The [reported print](https://www.govinfo.gov/content/pkg/BILLS-118hr4665rh/pdf/BILLS-118hr4665rh.pdf)
   identifies four different dollar locations in five instructions.
2. On September 26 the House agreed to [H. Res. 723](https://www.govinfo.gov/content/pkg/BILLS-118hres723eh/html/BILLS-118hres723eh.htm).
   Sections 7–9 control. [Report 118-216 Part C](https://www.govinfo.gov/content/pkg/CRPT-118hrpt216/html/CRPT-118hrpt216.htm)
   was deemed adopted. The [Record, H4725–58](https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt1-PgH4719-3.htm)
   prints the amended text. The first dollar amount on 24:8 spans H4727–28.
   The reduction follows the original figure. The second amount, a carryover
   limit, stays separate. Section 9001 on H4758 contains the increase.
3. H4758–59 records the designation and agreement to 16 amendments en bloc.
   No. 12 inserts both an increase and a reduction after the same first
   amount. The net change is zero. Neither insertion replaces the original.
4. Through the rise at H4791 the Record includes 37 further individual offers.
   Nine agreed by voice, one withdrawn, 27 postponed. The selected offers
   at H4759, H4760 and H4761 are in the postponed set. The other adopted
   texts point elsewhere or add end provisions. The audit checks direct
   edits at the four dollar locations only. Restrictions on uses of funds
   are outside this arithmetic.
5. After resumption the [Record at H4802–05](https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt1-PgH4802-2.htm)
   and the existing receipts establish the three rejections in order.
   Roll 462 is retained as a failed preceding vote with the unresolved
   [Part B/D and dollar-sign conflicts](../hr4665/README.md). The audit
   uses BILLSTATUS event times for sequencing, separately from the Clerk
   roll times. It never applies a postponed voice call or a rejected delta.

| Printed locator | Reported | Deemed insertion | Agreed en bloc | Observed subtotal |
|---|---:|---:|---:|---:|
|22:8|2,908,000|—|—|2,908,000|
|24:8 first|1,214,808,000|−26,199,000|+1,000,000 then −1,000,000|1,188,609,000|
|25:21|230,599,000|—|—|230,599,000|
|296:17|0|+1,000,000,000|—|1,000,000,000|

The one shared §9001 location is counted once. Operative balances remain
null on all three questions. No percentage or claim of elimination follows
from these subtotals. The later [engrossed print](https://www.govinfo.gov/content/pkg/BILLS-118hr4665eh/html/BILLS-118hr4665eh.htm)
retains the three parentheticals at Operating Expenses. That comparison
is quarantined from the reconstruction. Enacted status is outside scope.

## Limits and falsifiers

[Floor observations](floor.json) store bounded quotations, offer headings'
Record pages, dispositions, direct locators and hashes. For a fresh manual
comparison take the body after each Part D heading and debate allowance
through the separator. Compare to the corresponding en bloc subheading's
body or the individual text after the Clerk's introduction and before the
Chair resumes. Collapse whitespace only and hash UTF-8 without a trailing
newline. Of 25 adopted components, 21 match exactly. Keep four mismatches
open even though none addresses the four dollar tokens.

* No. 19 on page 34 differs in spacing between the two parentheticals.
* No. 37 wraps the reference to Public Law 103-416 differently.
* Nos. 56 and 59 differ in section placeholder length.

A missing designation, intervening modification, changed account boundary,
different dollar ordinal, substitute or prior disposition would invalidate
the affected reconstruction. The frozen extracts and [official status archive](../bootstrap/official-status-two-bills.zip.base64)
support the observed sequence. They cannot exclude an omitted floor change.
Only the proposed dollar directions, account names, verbatim offers and
recorded dispositions are projected to the expanded receipt. These are
independently bound to the accepted actions and print. Neither the subtotal
nor the later print is an input to the reader.

## Replay

From repository root with Python 3.11+ and Node 24 installed, run

    (cd checkpoints/numbered-print && python -B -m unittest test_numbered)
    (cd checkpoints/prior-text && python -B -m unittest test_sequence && python -B sequence.py | cmp - audit.json)
    node --test frontend/tests/amendment-stage.test.mjs frontend/tests/verified-role.test.mjs

With the frontend dependencies and Chromium installed, run

    CHROMIUM_PATH=/usr/bin/chromium sh checkpoints/role-card/journey.sh

The 360px test checks synthetic mark-free receipts and exact page hrefs.
No live destination or API coverage is inferred.
