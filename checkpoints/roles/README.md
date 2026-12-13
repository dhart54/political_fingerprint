# Floor role audit · 39 accepted House questions

Unreleased procedural audit at 3bd2debb45ded0721b1b721659b410c5a331f1e6. The frozen scope contains exactly the 39 accepted rows, each with a distinct inherited amendment ID. The 441 discovery rows and holds 2023462, 2023485, 2023492 and 2026149 remain outside. One row per question, no member marks, attribution credit or publication.

## What is evidenced

| Mutually exclusive presenter observation | Questions |
| --- | ---: |
| Named designee at the offer | 3 |
| Report-named presenter who used “my amendment” | 19 |
| Other report-named presenter with an explicit amendment support cue | 7 |
| Other report-named presenter with direct presentation established | 10 |
| Missing or ambiguous offer identity within these 39 | 0 |

Each of the 36 direct cases requires the report name and jurisdiction, offer heading, actual first-person desk declaration, Chair's identification and later redesignation to agree. The words “my amendment” are a speaker's self-description. They cannot establish authorship, exclusive initiative, a formal sponsor identity or a personal vote. Explicit delegation takes precedence over later self-description. The last group includes five short appeals for support, adoption or passage that do not themselves name the amendment. These tags describe the cues checked, never absence of other activity.

**Separate observations.** Seven other speaker labels express support on six questions. These are bounded speech references, not seven additional amendment actions. The exact language rules are in audit.py and are deliberately narrow. Speaker labels without sufficient identifiers remain labels only. No question here is represented solely by debate or a recorded vote because the input required a matched offer. Whether an individual had only a vote, no action or a different role remains unassessed. No vote demand, voice result, tally or Clerk author label supplies a member mark.

**Status limitation.** The report says who may offer an amendment or designate someone. The Clerk supplies an amendment author label. The frozen BILLSTATUS projection checked one sponsor surname against that Clerk surname, with no sponsor-check flags on these 39. For 36 direct presentations this surname also matches the report designation. For three it matches the designee instead. The archive omits sponsor IDs. The [118th Congress XML](https://www.govinfo.gov/bulkdata/BILLSTATUS/118/hr/BILLSTATUS-118hr4665.xml) and [119th Congress XML](https://www.govinfo.gov/bulkdata/BILLSTATUS/119/hr/BILLSTATUS-119hr7567.xml) were inaccessible in this run. Independent status identity remains unresolved for all 39. A projected surname check cannot resolve a person. No substitution of a report designation for a status sponsor.

## Checkable examples

* [Report 118-216 Part D](https://www.govinfo.gov/content/pkg/CRPT-118hrpt216/html/CRPT-118hrpt216.htm) names Biggs for No. 10. [H4759](https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt1-PgH4719-3.htm) identifies Crane as Biggs's designee. [Roll 463](https://clerk.house.gov/Votes/2023463) uses Crane's name. On H4760 the same speaker directly offered No. 13, which names Crane in the report, [roll 464](https://clerk.house.gov/Votes/2023464). Gaetz speaking in support does not make him the offerer. The same-page No. 8 hold remains excluded.
* On H4761 Perry offered No. 15 for Biggs, [roll 465](https://clerk.house.gov/Votes/2023465). Perry's No. 18 on H4764 was a separate direct offer, [roll 467](https://clerk.house.gov/Votes/2023467). A later designee's motion during Greene's No. 42 does not change the opening offer.
* [Report 119-628 Part B](https://www.govinfo.gov/content/pkg/CRPT-119hrpt628/html/CRPT-119hrpt628.htm) lists Hageman for No. 22. [H3279 in the April 29 issue](https://www.govinfo.gov/content/pkg/CREC-2026-04-29/html/CREC-2026-04-29-pt1-PgH3169.htm) identifies Grothman as her designee after midnight April 30. [Roll 147](https://clerk.house.gov/Votes/2026147) records the question. A nearby offer by Grothman cannot replace No. 22.
* [H4835, No. 77](https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt2-PgH4826.htm) identifies Massie as presenter. Separate remarks by Lee of California and Titus establish support language. A colleague's reference to another person is insufficient to add an offerer. [Roll 497](https://clerk.house.gov/Votes/2023497) supplies only question metadata here.

[Role rows](roles.ndjson) carry report, Record, Clerk and status locators, page and printed identifiers. [Observations](observations.json) holds hashes for the pinned report and floor spans and for exact speaker turns and cue anchors. Offsets and lengths count Unicode characters in whitespace-collapsed Record text starting at the offer heading. Pages follow Record page markers. Only the first cue for each speaker label and kind is retained. The turn anchor covers the speaker label, the phrase anchor covers the qualifying words. The audit rejects repeated amendment IDs and routes multiple questions for separate procedural review. It tests this with the distinct 311 and 312 proceedings from the earlier checkpoint.

## Reproduction

Run here with Python 3.11+ and English date formatting, keeping the sibling checkpoint directories together.

    set -e
    sha256sum -c SHA256SUMS
    (cd ../hr4665 && sha256sum -c SHA256SUMS)
    (cd ../stage-verifier && sha256sum -c SHA256SUMS)
    D=$(mktemp -d)
    base64 -d ../bootstrap/amendment-index-public.zip.base64 > "$D/index.zip"
    echo "cefcbed38df5351bd87529724cb729a7b8f4ba5452e54b431b69b14bd8faeb7e  $D/index.zip" | sha256sum -c
    python -B -m zipfile -e "$D/index.zip" "$D/cold"
    (cd "$D/cold" && sha256sum -c SHA256SUMS && python -B -m unittest test_index.Snapshot && python -B amendment_index.py out --snapshot-only)
    export QUEUE="$D/cold/out/next.ndjson"
    python -B -m unittest test_audit.Snapshot
    python -B audit.py "$QUEUE" "$D/replay"
    cmp roles.ndjson "$D/replay/roles.ndjson"
    cmp summary.json "$D/replay/summary.json"

For re-extraction, follow the [Part D](../hr4665/README.md) and [Part B](../stage-verifier/README.md) public passage guides for only the rows in scope.ndjson. Combine those packets by roll in a temporary JSON object outside Git. SPANS must point to that file. This run reprocessed previously captured bounded public passages in a fresh workspace directory. It did not re-download every page. Do not include member lists or full Clerk pages.

    export SPANS
    python -B -m unittest test_audit
    python -B audit.py "$QUEUE" "$D/rechecked" --passages "$SPANS"
    cmp roles.ndjson "$D/rechecked/roles.ndjson"

A missing or changed packet yields an unresolved row without fallback. Optional --status-dir accepts previously authorized official BILLSTATUS files matching the frozen SHA-256 values. It reads amendment sponsor metadata only after the digest and bill checks. A status-enriched result would be a different comparison and must be reviewed separately. The live positive XML path could not be validated here.
