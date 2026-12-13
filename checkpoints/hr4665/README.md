# H.R. 4665 · Report 118-216 Part D

Unreleased procedural receipts for September 28, 2023. No member evidence, proposal attribution, policy interpretation, bill outcome or publication. H.Amdt. identifiers and XML hashes are inherited. The comparison covers the exact amendment instructions, the floor proceedings and the recorded question. It does not reconstruct the underlying appropriations print or determine legal effect.

## Bounds and results

Before opening the sources, frozen.ndjson fixed all 37 rows from the 484-candidate queue in 3e239ff011b01973cff68ef497335252bcf79209 by bill, report and part. SHA-256 is b936733d696c6d81f7af79751231460c8d6725cfc1951ae8dde53a7437a4d682. Retain every row, including holds.

| Phase | Exact | Unresolved | No match | Discovery only |
|---|---:|---:|---:|---:|
| Calibration | 4 | 1 | 0 | 0 |
| Expansion | 30 | 2 | 0 | 0 |
| Part D total | 34 | 3 | 0 | 0 |
| Cumulative ordinary queue including H.R. 7567 | 39 | 4 | 0 | 441 |

Calibration used 462 and 463 (Crane as Biggs's designee on the same page), 484 (text spans two pages), 489 (first offer of the second Record segment), and 498 (last Part D item before Part E). No affirmative modification was established. Modification and en bloc controls are injected faults. The shared H.Amdt. 235 control uses the previous two actual questions and distinct forums. The ordinary matcher defers repeated amendment IDs to procedural review. Present remains separate, including one each on 463 and 475. Aggregate arrays are ayes, noes, present, not voting, in that order.

**Strict holds**

* [462](https://clerk.house.gov/Votes/2023462), No. 8. The [report](https://www.govinfo.gov/content/pkg/CRPT-118hrpt216/html/CRPT-118hrpt216.htm) doubles the dollar sign on the page 296 increase. The [offer at H4759](https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt1-PgH4719-3.htm) uses one dollar sign. The [redesignation at H4802–03](https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt1-PgH4802-2.htm) cites Part B, while the offer and Clerk identify D. The identical speaker and page on No. 10 cannot settle either conflict.
* [485](https://clerk.house.gov/Votes/2023485), No. 58. The printed section placeholder has two underscores and the offer at H4787 has three.
* [492](https://clerk.house.gov/Votes/2023492), No. 70. The report wraps after the hyphen in Climate-Related in the fourth executive order reference. The [floor wording at H4829](https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt2-PgH4826.htm) keeps the compound together. The whitespace-collapsed strings remain distinct.
* The previous 2026149 quotation-spacing hold remains in queue.ndjson. No punctuation repairs or inference of different legal meaning.

[Part D queue](part-d.ndjson) and [accepted receipts](accepted.ndjson) cover this batch. [Combined queue](queue.ndjson) includes prior results. [Evidence](evidence.json) stores independent stage hashes, public locators and observations, including holds. The second segment's [recorded questions](https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt2-PgH4837-3.htm) follow the later offers. No member lists are inputs.

## Clean replay

Run here with Python 3.11+ and English date formatting. Keep the neighboring bootstrap, stage-verifier and record-questions directories together.

    set -e
    sha256sum -c SHA256SUMS
    (cd ../stage-verifier && sha256sum -c SHA256SUMS)
    D=$(mktemp -d)
    base64 -d ../bootstrap/amendment-index-public.zip.base64 > "$D/index.zip"
    echo "cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e  $D/index.zip" | sha256sum -c
    python -B -m zipfile -e "$D/index.zip" "$D/cold"
    (cd "$D/cold" && sha256sum -c SHA256SUMS && python -B -m unittest test_index.Snapshot && python -B amendment_index.py out --snapshot-only)
    export QUEUE="$D/cold/out/next.ndjson"
    python -B -m unittest test_transfer.Snapshot
    python -B transfer.py "$QUEUE" "$D/pilot" --pilot-only
    python -B transfer.py "$QUEUE" "$D/replay"
    for f in queue.ndjson part-d.ndjson accepted.ndjson; do cmp "$f" "$D/replay/$f"; done

## Fresh public passages

Fresh source retrieval and clipping are separate from the offline matcher. Obtain official GovInfo HTML text and Clerk headers listed by roll in evidence.json. Verify boundaries and order at the sources. Supply a temporary JSON object keyed by seven-digit roll. No full roll lists, individual marks, explanations or credentials. Do not commit temporary text. Create a blank form with URLs using

    export SPANS="$D/part-d.json"
    python -B -c 'import transfer as t,json;print(json.dumps({k:{f:e["urls"].get(f,"") for f in sorted(t.FIELDS)} for k,e in t.pinned().items()},indent=2))' > "$SPANS"

Follow the [passage field guide](../stage-verifier/README.md) with these differences.

* Use the Part D text heading and the complete numbered item before the divider or next part. Do not use the summary. The first floor segment uses the opening line ending with H.R. 4665 beginning “on the state of the Union”. The second uses “of the bill, H.R. 4665.” The first and second recorded segments use “consideration of the bill, H.R. 4665.” and “H.R. 4665.” respectively.
* Use the nearest preceding and following Record clock markers around the offer heading. No midnight field. Retain page markers inside the full heading-through-postponement passage. Only markers followed by operative text extend the instruction range.
* Preserve all four Clerk totals. Keep only the unfinished-business heading through the bracketed roll label, the result clock and the one-sentence result in their respective fields. The result page may differ from the question page. Compare the exact question rather than computing a disposition from totals.
* The parser collapses whitespace, removes page markers for the body comparison and verifies the original passage fingerprints. It supports explicit designee forms and recognizes the definite article in the Virgin Islands floor designation. It cannot authenticate a supplied clip or correct a missing official source. Missing fresh data never falls back to a pinned match.

After filling the form, run

    python -B transfer.py "$QUEUE" "$D/fresh-pilot" --pilot-only --fresh "$SPANS"
    python -B transfer.py "$QUEUE" "$D/fresh" --fresh "$SPANS"
    python -B -m unittest test_transfer
    for f in queue.ndjson part-d.ndjson accepted.ndjson; do cmp "$f" "$D/fresh/$f"; done

Only the Part D rows receive a fresh passage check. Prior results are pinned. Investigate drift separately. An unresolved status is not proof that two proposals differ substantively.
