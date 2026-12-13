# Ordinary House amendments · pre-mark verifier

Unreleased checkpoint based on d42e04a8e3002865d13c626311aac0f4cfc13774. This verifies the report-to-offer-to-question chain only. It does not establish individual votes, authorship, policy meaning, effect of a change on a base print, passage of a bill or enactment. No member marks, proposal credit or review credit. The H.Amdt. IDs, XML fingerprints and original flags are inherited from the frozen queue.

**Discovery.** Filter the 593 next rows to route locate, a nonempty report, printed number and text page, and the ordinary question “On Agreeing to the Amendment.” This yields 484 candidates. Only the six H.R. 7567 rows were checked. The remaining 478 are discovery only. An absent packet or missing required span yields no_match for a targeted row. Conflicting or unsupported formats yield unresolved. Neither state excludes the question from later work. Exact requires identical operative text after collapsing whitespace and removing Record page markers, plus the independent stage checks in verify.py.

## H.R. 7567 results

[Report 119-628 Part B](https://www.govinfo.gov/content/pkg/CRPT-119hrpt628/html/CRPT-119hrpt628.htm) gives the instructions and the designated offerer or designee. The first five offers follow midnight in the [April 29 Record issue](https://www.govinfo.gov/content/pkg/CREC-2026-04-29/html/CREC-2026-04-29-pt1-PgH3169.htm). The [April 30 issue](https://www.govinfo.gov/content/pkg/CREC-2026-04-30/html/CREC-2026-04-30-pt1-PgH3299-3.htm) contains the Spartz offer and all six redesignations and results. All occurred April 30 Eastern. Times bracket the offer and are not precise timestamps.

| Clerk roll | Part B · floor presenter | Offer page and clock markers | Initial voice | Question through result | Recorded outcome | Text |
|---|---|---|---|---|---|---|
| [145](https://clerk.house.gov/Votes/2026145) | 8 Crawford | H3272 · 0020–0030 | ayes | H3304–05 | agreed 384–35 | exact |
| [147](https://clerk.house.gov/Votes/2026147) | 22 Grothman as Hageman's designee | H3279 · 0100–0110 | noes | H3305–06 | rejected 69–355 | exact |
| [148](https://clerk.house.gov/Votes/2026148) | 28 Luna | H3280 · 0110–0120 | noes | H3306–07 | agreed 280–142 | exact |
| [149](https://clerk.house.gov/Votes/2026149) | 36 Moore of West Virginia | H3285 · 0140–0150 | ayes | H3307 | rejected 187–239 | held |
| [151](https://clerk.house.gov/Votes/2026151) | 47 Self | H3289 · 0210–0220 | ayes | H3308–09 | rejected 186–238 | exact |
| [152](https://clerk.house.gov/Votes/2026152) | 49 Spartz | H3299 · 0917–0920 | ayes | H3309 | agreed 215–213 | exact |

Moore's page 802 line 15 strike instruction prints nested quotation marks around “Any person” with two additional spaces on the floor. Both hashes are retained. The narrower diagnostic comparison finds only that spacing difference. The strict comparison excludes 149 from accepted.ndjson. No base-print line verification is claimed. The report identifies Hageman for No. 22 and the floor explicitly names the designee. Grothman's No. 20 is a different question. Nos. 8 and 47 both use §4114 but have different text. No section number or presenter alone binds an offer.

## Cold replay

Run in this directory on Python 3.11+ with English date formatting. Use a new temporary directory.

    set -e
    sha256sum -c SHA256SUMS
    D=$(mktemp -d)
    base64 -d ../bootstrap/amendment-index-public.zip.base64 > "$D/index.zip"
    echo "cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e  $D/index.zip" | sha256sum -c
    python -B -m zipfile -e "$D/index.zip" "$D/cold"
    (cd "$D/cold" && sha256sum -c SHA256SUMS && python -B -m unittest test_index.Snapshot && python -B amendment_index.py out --snapshot-only)
    export QUEUE="$D/cold/out/next.ndjson"
    python -B -m unittest test_verify.Snapshot
    python -B verify.py "$QUEUE" "$D/replay"
    cmp queue.ndjson "$D/replay/queue.ndjson"
    cmp accepted.ndjson "$D/replay/accepted.ndjson"

The verifier checks the exact queue digest and the pilot observation digest before replay. The output summary distinguishes replay from fresh checking. No new retrieval occurs in replay.

## Fresh public-source check

Obtain fresh official passages using the URLs in evidence.json and verify boundaries and chronological order on the source pages. Retrieval and clipping are manual. The verifier parses and compares the supplied passages locally. It cannot authenticate arbitrary input or independently check omitted context. Do not submit member lists, changed-vote names, personal explanations, full Clerk pages or full daily issues. Keep temporary text outside Git. To start a blank JSON packet set with the four source URLs per row prefilled where applicable, run

    export SPANS="$D/passages.json"
    python -B -c 'import json,verify as v; print(json.dumps({r:{k:e["urls"].get(k,"") for k in sorted(v.FIELDS)} for r,e in v.pinned().items()},indent=2))' > "$SPANS"

Fill each roll's string fields from the official HTML text. Preserve punctuation, capitalization, doubled quote marks, page breaks shown as bracketed markers, and clock markers. The verifier collapses whitespace. Per-field hashes allow comparison without retaining debate or member data.

* report_heading is the Part B text heading naming H.R. 7567. report runs from the numbered report heading through the complete final operative sentence, excluding separator lines.
* offer_bill is the April 29 opening line beginning “on the state of the Union” and ending at H.R. 7567. For April 30 use the opening Speaker paragraph through the bill number. Use that same April 30 paragraph for record_bill.
* offer_page is the most recent double-bracket page marker before the offer. For Spartz use the opening [Pages H3299-H3311] header. before and after are the adjacent {time} markers surrounding the offer heading. midnight is the preceding {time} 0000 marker for overnight rows only, otherwise empty.
* floor runs from the numbered offer heading through the Chair's postponement sentence inclusive. Include the full intervening debate so a modification or different proceeding can block an ordinary match. Only digests and procedural observations are retained.
* question_page is the last page marker before the numbered unfinished-business heading. question spans that heading through the bracketed roll number inclusive. Stop before any individual votes. result_page is the page marker for the result. at is the result clock marker. result is just the sentence announcing agreement or rejection.
* clerk is the aggregate header beginning with # Roll Call, excluding navigation, XML and HTML links, ending at the not-voting count. No individual rows. Use independent Clerk header data, never derive it from Record totals.

Then run

    python -B verify.py "$QUEUE" "$D/fresh" --fresh "$SPANS"
    python -B -m unittest test_verify
    cmp accepted.ndjson "$D/fresh/accepted.ndjson"
    cmp queue.ndjson "$D/fresh/queue.ndjson"

Inspect any difference before accepting a new source revision. Fresh inputs never fall back to pinned observations. The CLI emits only metadata. A changed pilot passage blocks acceptance even when both texts change together. Additional discovery IDs can be supplied with repeated --also flags and corresponding packets in fresh mode. New matches remain candidate_exact_pending_source_review. Parser support is deliberately conservative for ordinary H.R. amendments with a single named presenter, printed report item, postponed recorded demand and standard Clerk Aye/No headers. Other formats require evidence-specific review. The candidate count is not a parser coverage claim.
