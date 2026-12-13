# Three House votes de novo after Committee rejection

Unreleased procedural supplement to d691c3bda4288b3bcf2b20dd8ad8d953ba83ce29. Six distinct recorded questions, three operative texts. The original 593 rows remain frozen. No proposal or member review credit. These are amendment outcomes only. The House-engrossed sections provide a text comparison and establish no enactment.

Each [evidence entry](evidence.json) links to the official pages. For each pair the Committee of the Whole initially heard voice ayes, postponed proceedings, and rejected the amendment on a recorded vote. The Chair reported decisive votes by Delegates and the Resident Commissioner. The Speaker put the question to the House de novo under Rule XVIII clause 6(h). The House agreed and the Chair confirmed displacement of the earlier result when the Committee resumed. Shared text, timing or adjacent roll numbers alone cannot establish that sequence.

| Date and question | Committee of the Whole | House de novo | Text check |
| --- | --- | --- | --- |
| Oct 26, 2023 · H.R. 4394 · Norman · 118-242 B50 | [549](https://clerk.house.gov/Votes/2023549) 208–209, H5145–46 | [550](https://clerk.house.gov/Votes/2023550) 207–204, H5146 | [Offer H5135, postponement H5136, votes and resumption](https://www.govinfo.gov/content/pkg/CREC-2023-10-26/html/CREC-2023-10-26-pt1-PgH5110-5.htm). [§629](https://www.govinfo.gov/content/pkg/BILLS-118hr4394eh/html/BILLS-118hr4394eh.htm) would bar use of this bill's funds for the American Climate Corps. |
| Jun 13, 2024 · H.R. 8070 · Norman · 118-551 B42 | [266](https://clerk.house.gov/Votes/2024266) 212–212, H4040–41 | [267](https://clerk.house.gov/Votes/2024267) 211–208, H4041 | [Offer H3994, postponement H3995](https://www.govinfo.gov/content/pkg/CREC-2024-06-13/html/CREC-2024-06-13-pt1-PgH3990.htm). [Votes and resumption](https://www.govinfo.gov/content/pkg/CREC-2024-06-13/html/CREC-2024-06-13-pt1-PgH4036-3.htm). [§528](https://www.govinfo.gov/content/pkg/BILLS-118hr8070eh/html/BILLS-118hr8070eh.htm) would eliminate Armed Forces and Defense Department offices established to promote diversity, equity and inclusion and terminate employment of their personnel. |
| Jun 26, 2024 · H.R. 8752 · Ogles · 118-559 C45 | [290](https://clerk.house.gov/Votes/2024290) 206–208, H4211–12 | [291](https://clerk.house.gov/Votes/2024291) 204–203, H4212–13 | [Offer H4199, postponement H4200](https://www.govinfo.gov/content/pkg/CREC-2024-06-26/html/CREC-2024-06-26-pt1-PgH4167-3.htm). [Votes and resumption](https://www.govinfo.gov/content/pkg/CREC-2024-06-26/html/CREC-2024-06-26-pt1-PgH4208-3.htm). [§566](https://www.govinfo.gov/content/pkg/BILLS-118hr8752eh/html/BILLS-118hr8752eh.htm) would bar use of this bill's funds to administer, implement or enforce the Feb 14, 2024 memorandum on Deferred Enforced Departure for Certain Palestinians. |

## Exceptions and limits

* H5146 uses both rejection and agreement in one recap clause. Preserve that ambiguity. The two direct announcements, express de novo order, Clerk results and final displacement statement separately establish the sequence. Roll 550 used yeas and nays. The other five Clerk headers specify recorded votes.
* The [2023 Norman control at H3534](https://www.govinfo.gov/content/pkg/CREC-2023-07-13/html/CREC-2023-07-13-pt1-PgH3524.htm) inserts at subtitle G and says “such offices.” The 2024 instruction inserts at subtitle C and says “each such office.” Both concern title V. The earlier body hash cannot substitute for the later one.
* H4212 places the page break between the aggregate and roll 290 label. The House voice call preceding 291 favored the noes, followed by recorded agreement.
* H.Amdt. numbers 520, 976, 1018 and historical XML hashes are inherited from the pinned 118th Congress routes. No fresh XML verification. All six questions matched. No member evidence was checked. Missing passages, conflicting totals or changed text block the whole output as unresolved. An independently identified other amendment is an exclusion, never a substitute.

## Replay

Use the bootstrap INDEX.md snapshot commands in a clean directory. Set QUEUE to the absolute path of its out/next.ndjson. Run here with Python 3.11+ and English date formatting.

    export QUEUE
    sha256sum -c SHA256SUMS
    python -B -m unittest test_pairs.Snapshot
    python -B pairs.py "$QUEUE" | cmp - questions.ndjson

This replays pinned metadata. For the original passage checks, SPANS pointed to temporary JSON and the commands were

    python -B -m unittest test_pairs
    python -B pairs.py "$QUEUE" "$SPANS" | cmp - questions.ndjson

Only neutral metadata and passage fingerprints are saved. For independent re-extraction use keys 549, 266 and 290 as strings. Each contains the ten passage keys in evidence.json with url and s (text). SHA-256 covers whitespace-collapsed UTF-8 passages, not whole documents. Use GovInfo's HTML punctuation. Preserve the H4212 page marker. Offer spans run from the heading to the end of the amendment. Operative hashes start at the insertion instruction. Engrossed spans cover the numbered section including any heading. Voice spans start at the Chair's question and end at postponement. Committee spans run from the unfinished amendment heading to the bracketed roll number. House spans run from the order to rise through the second bracketed roll number. Rejection and agreement start at the time marker and end at the result announcement and order to resume respectively. Recaps run from the Chair's recollection of rising through displacement. First and second use Clerk headers from the roll heading (including leading #) through aggregate not voting, excluding navigation and links. No individual marks are inputs.
