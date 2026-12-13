# House role inventory · bounded source replay

Baseline 8244e543dc9c816d9438a69bd1de984763f95f21. No authorized full sponsor
and cosponsor index was available in the source checkpoints. Both profiles use
the same inclusive civil dates, January 3, 2023 through January 2, 2025 for
118 and January 3, 2025 through December 2, 2026 for 119. The latter ends on
the newest available bill status update day. Dates filter the event, without
asserting daily source coverage. Outside the ten frozen documents everything
is unverified. The sources were previously selected for other work, including
a single topic collection. This sample cannot estimate activity or compare
members, topics or Congresses.

## Eligible evidence

Include both parent bills and **every** direct amendment in the two authorized
BILLSTATUS originals, independent of recorded questions and floor outcomes.
Include every tracked file matching `*_BILLS-*ih.xml` at baseline (eight
119th concurrent resolutions). No profiles, member marks or editorial
decisions serve as input. The status archive, manifest and XML fingerprints
are checked using the existing ledger loader. [Print pins](prints.json) pair
the recorded Congress.gov locators with the file paths and SHA-256 from the
content-addressed evidence filenames. The XML header, action date, stage and
legislative number are checked offline. No live refresh.

| Eligible unit | Documents or amendments | Sponsor IDs | Explicit cosponsor lists | Unverified cosponsor fields |
|---|---:|---:|---:|---:|
| 118 H.R.4665 | 1 | 1 | 0 | 1 |
| 118 attached amendments | 50 | 50 | 0 | 50 |
| 119 H.R.7567 | 1 | 1 | 0 | 1 |
| 119 attached amendments | 31 | 31 | 0 | 31 |
| 119 House concurrent resolutions at introduction | 8 | 8 | 6 | 2 |

There are no eligible 118th IH resolution files here. The six observed lists
carry 35 printed name-ID occurrences. A missing element stays null, including
84 and 108. Later accessions and withdrawals are outside this inventory.
A sponsor match comes from sponsors/item/bioguideId on that exact XML node,
or form/action/action-desc/sponsor/@name-id in IH. A cosponsor match requires
cosponsor/@name-id in that same IH action. No inheritance across stages.
[Profile masks](inventory.json) partition each role separately into own,
other_listed (only different IDs in the observed field), and unverified.
No inference about other activity follows from a nonmatch.

* M001184 matches H.Amdt.484 (118), already checked against Roll 497.
  [H.Con.Res.38 IH](https://www.congress.gov/119/bills/hconres38/BILLS-119hconres38ih.xml)
  has that ID as sponsor on June 17, 2025.
  [H.Con.Res.68 IH](https://www.congress.gov/119/bills/hconres68/BILLS-119hconres68ih.xml)
  has that ID as cosponsor on January 7, 2026, with a different sponsor.
* F000477 has no ID match among those 91 sponsor fields or six printed lists.
  The two earlier bill controls are outside this sample.

[Records](records.ndjson) distinguish 39 prior floor checks, 8 verified IH
prints, 40 status-only units and 4 strict text holds. A status ID never
promotes an offer. Prior receipt hashes refer to the exact canonical row in
[the ledger](../role-ledger/joined.ndjson). No overlapping question credit.

[Queue](queue.ndjson) includes 85 incomplete units with separate needs and
seven [prior controls](../role-ledger/controls.ndjson) outside the denominator.
Each control retains the prior row digest. Both IH bills need ID-bearing
sponsor evidence, Judiciary ANS #6 needs exact offerer and text verification,
and four floor offers need their own ID and stage joins. All remain held for
both profiles. Positive, swapped and wrong-stage control inputs are simulated
only in tests. They supply no historical evidence.

## Reproduce from a clean checkout

Run from this directory with Python 3.11+, English locale and IANA zoneinfo.

    set -e
    sha256sum -c SHA256SUMS
    sh ../role-ledger/replay.sh
    python -B -m unittest test_inventory
    work=$(mktemp -d)
    python -B inventory.py "$work/result"
    for name in inventory.json records.ndjson queue.ndjson; do
        cmp "$name" "$work/result/$name"
    done

For a changed source pool, freeze a new inventory version and compare
coverage independently. Preserve this baseline and all stage holds.
