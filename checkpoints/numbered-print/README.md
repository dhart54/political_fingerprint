# Numbered House appropriations print check

Offline calibration on the first three existing [accepted Part D receipts](../hr4665/accepted.ndjson)
in file order, September 28, 2023. All three recorded questions were rejected.
These checks add no questions or roles. No vote marks are inputs.

## The reader distinction

The [reported H.R. 4665 PDF](https://www.govinfo.gov/content/pkg/BILLS-118hr4665rh/pdf/BILLS-118hr4665rh.pdf)
is the July 17 House print, report 118-146, FY ending September 30, 2024.
Some funds could remain available into 2025. That date does not establish
the fiscal year of the bill.

| Roll / Part D | Printed account and line | Reported dollars | Part C adjustment at that token | Part D proposal |
|---|---|---:|---:|---:|
|463 / 10|Commission on Security and Cooperation in Europe, Salaries and Expenses, 22:8|2,908,000|—|−2,908,000|
|463 / 10|Spending Reduction Account §9001, 296:17|0|+1,000,000,000|+2,908,000|
|464 / 13|USAID Operating Expenses, 24:8 first amount|1,214,808,000|−26,199,000|−607,404,000|
|465 / 15|Capital Investment Fund under the same title, 25:21|230,599,000|—|−230,599,000|
|465 / 15|Spending Reduction Account §9001, 296:17|0|+1,000,000,000|+230,599,000|

[H. Res. 723 §7](https://www.govinfo.gov/content/pkg/BILLS-118hres723eh/html/BILLS-118hres723eh.htm)
deemed [Report 118-216 Part C](https://www.govinfo.gov/content/pkg/CRPT-118hrpt216/html/CRPT-118hrpt216.htm)
adopted before Part D. A dash only means no Part C edit at that token.
Three of five instructions overlap a prior edit across two of four distinct
locations. The two references to §9001 share the same prior adjustment.
Never add it twice. On 24:8 the second amount ($182,221,000) is a limit
on availability beyond FY 2024. No. 13 targets the first amount. Calling
the proposal a 50% reduction based on the RH print alone would obscure
the prior change. Neither operative balances nor enactment are established.

## Evidence and reuse

[sheets.json](sheets.json) pins public PDF text extractions for sheets
22, 24–26 and 296, cover identification, the rule excerpt and the complete
Part C instructions plus the three Part D bodies. The PDF extraction's
zero-based sheet index plus one, printed numeral joined to the preceding
job marker, running bill/version and Frm footer were cross-checked.
Line breaks joined by the extraction's soft hyphen were separated at the
following line number with a visible hyphen. No unnumbered HTML line
offsets are used. The rule and report HTML supply instructions only.

[Numbered sheet checks](numbered.py) take a Print specification and
reviewed page packet. Use complete numbered body lines, including pages
between the first heading and the next boundary. Supply all heading
lines, the exclusive next heading or closing clause, and the exact token
ordinal when multiple amounts occur. Split heading fragments are held.
[Replay](replay.py) binds this case to immutable passage and receipt
hashes, compares Part D against both report and Record body hashes,
and independently checks expected RH amounts. It preserves every leg.
Tests with invented changes are negative controls only.

    cd checkpoints/numbered-print
    python -B -m unittest test_numbered
    python -B replay.py | cmp - receipt.json

This checks the frozen transcription. It neither authenticates a new PDF
nor parses arbitrary layouts. For a new print inspect the official cover,
pages, body and boundaries independently before pinning a new packet.
Review all intervening changes, including en bloc amendments, before
stating any operative total. No changes to the four H.R.4553 holds, prior
text conflicts, reader cards or coverage denominators.
