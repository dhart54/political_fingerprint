# H.R. 1 energy bill · 14 sequence exceptions

At 1237f1902bfe426fd096a180d8aa44611d880816 select every 118hr1 row
with route reconcile from the original 55, before comparing passages.
[Scope](scope.ndjson) SHA-256 9262bfcb052bf1f86bd3e077b5a71415bb2a6a24d0f38b6f1c68d7c43f2c351f.
No previous paired-question, role bill or historical-control batch is repeated.
The other 41 rows are outside this selection and include earlier work.

## What changed

The [question ledger](questions.ndjson) binds 14 distinct Clerk metadata
projections to 14 Record redesignations and roll markers. All are recorded
decisions on the amendment itself in Committee of the Whole. The initial
voice calls (12 ayes, 2 noes), demands, postponements and redesignations
are procedural history. They add no substantive decisions. This establishes
neither final passage nor the policy significance of any individual question.

* [House Report 118-30 Part B](https://www.govinfo.gov/content/pkg/CRPT-118hrpt30/html/CRPT-118hrpt30.htm)
  covers all 14 printed texts in one reachable source. Compare numbered text
  entries, not summaries or submission numbers.
* [March 29 Record](https://www.govinfo.gov/content/pkg/CREC-2023-03-29/html/CREC-2023-03-29-pt1-PgH1542.htm)
  supplies ten offers and seven recorded questions. On H1596 the Chair says
  No. 14 will not be offered between the disposition of No. 13 and the offer
  of No. 15. For these first seven records Clerk order equals print number.
  In the later seven it is one lower. Preserve both numbers. The skipped
  offer is context and cannot establish the BILLSTATUS action code.
* No. 20 was offered by Westerman explicitly as Feenstra's designee on H1605.
  The other 13 presenters match the named report entries. These labels
  establish neither authorship nor formal sponsor ID. Nos. 20, 25 and 26
  were offered March 29 and voted March 30. The initial voice calls on
  25 and 26 were noes. No individual marks are needed.
* [March 30 Record](https://www.govinfo.gov/content/pkg/CREC-2023-03-30/html/CREC-2023-03-30-pt1-PgH1668.htm)
  supplies the seven resumed questions and offers 35 and 36.
  [Daily issue PDF](https://www.govinfo.gov/content/pkg/CREC-2023-03-30/pdf/CREC-2023-03-30.pdf)
  supplies offers 31 and 34 on H1663–64 and H1666–67. The H1661-8 HTML
  was unavailable. PDF breaks, typography and page furniture remain holds.
* Ten complete printed and offered bodies agree after collapsing whitespace.
  Rolls 169 and 172 retain different spacing in “15-year” and “110-114”.
  Both stay held along with 177 and 178. Report-number line wraps and page
  markers are handled only in the procedural question, never in body hashes.

No rows are promoted. Both sequence flags survive on all 14. The [three tasks](tasks.json)
share one future status comparison and two typography reviews. A single
authorized H.R. 1 BILLSTATUS original matching the frozen digest would let
the operator check each offer and disposition code independently against
Clerk order, amendment ID, parent and exact roll. Its availability has not
been established. Do not silently rewrite the codes by offset. The 91-record
inventory, six-control queue and prior holds are independent and unchanged.

## Reproduction

Run `sh replay.sh` here with Python 3.11+, GNU coreutils and the sibling
bootstrap directory. This offline replay checks the archive, reconstructs
the exact 55-to-14 selection, rebinds frozen Clerk metadata and compares the
outputs from [pinned observations](proof.json). It requires no live service.

For passage re-extraction set PACKETS to an absolute path to a temporary
JSON object keyed by the 14 roll keys. Each value contains the three URL
fields in proof.json plus report, offer and question. The spans array pins
those three strings in that order by SHA-256 after whitespace collapse.

1. Take the Part B numbered heading through its final text before the divider.
2. Take the Record offer heading through the Chair assigning five minutes
   to each side under House Resolution 260. Keep the indexed PDF layout
   artifacts including U+0002 for split words and the VerDate line.
3. Take the resumed amendment heading through the bracketed roll number,
   stopping before any names. The roll page identifies the marker, which
   can differ from the opening page of the question.

Run the same script. It recomputes the observations and tests seven swapped
or altered packets. A mismatch stops replay. Keep all source excerpts local.
