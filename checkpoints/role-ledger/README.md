# Sponsor identity and floor roles

Unreleased evidence checkpoint based on 39e747c0e1636b1d5c4d034f6508af6316421110.
Run `sh replay.sh` here with Python 3.11+, zoneinfo and GNU coreutils. Keep sibling
bootstrap, roles, hr4665, stage-verifier and record-questions directories together.
The run verifies both archives, rebuilds the snapshot, checks prior role receipts,
parses both original status files offline and byte-compares the four ledger outputs.
It reuses pinned Record observations and does not fetch new documents.

## Units and limits

[Joined questions](joined.ndjson) inherit exact stage checks and passage hashes from
[roles](../roles/README.md). Each row links the official report, Record, Clerk and
BILLSTATUS source. Look up the amendment under bill/amendments/amendment by Congress,
type and number. The ID comes only from its single sponsors/item/bioguideId.
Check amended bill, printed report designation, status offer date/order/page,
speaker and state, House roll URL, session, local Eastern date and question.
Repeated XML references to that roll yield one action. A second roll on the same
amendment needs separate procedural review. Source drift aborts replay.
39 previously unresolved formal identities now resolve to 21 distinct IDs.
The broader discovery set remains 441 unprocessed, four strict holds
(2023462, 2023485, 2023492, 2026149), and 39 accepted.

[Masks](masks.json) use own for an exact sponsor-ID match and peer for a different
resolved sponsor. Neither describes a personal vote. A direct or delegated mask
filters those same IDs by independently evidenced presentation. The floor label
itself carries no ID. These overlapping filters must never be summed.

| Filter | Questions | M001184 own / peer | F000477 own / peer |
|---|---:|---:|---:|
| Formal sponsor | 39 | 1 / 38 | 0 / 39 |
| Direct presentation | 36 | 1 / 35 | 0 / 36 |
| Direct with explicit support cue | 21 | 1 / 20 | 0 / 21 |
| Explicit designee | 3 | 0 / 3 | 0 / 3 |

[Roll 497](https://clerk.house.gov/Votes/2023497), H.Amdt.484, Part D 77,
H4835 and H4842 links Thomas Massie's ID to one formal sponsorship and a direct
presentation. The support cue adds no action. No sponsor match for Valerie
Foushee here says nothing about activity outside this set. Crane for Biggs
(463), Perry for Biggs (465), and Grothman for Hageman (2026147) each have
the presenter as formal sponsor and a different report principal. Preserve
both. Even “my amendment” cannot cancel an explicit delegation. No authorship
inference. All 39 amendment cosponsor fields are unavailable. Seven additional
support labels on six questions lack verified speaker IDs. Neither group
supplies negative evidence, additional sponsors or initiative counts.

## Separate historical controls

[Controls](controls.ndjson) follow the provenance selectors in the earlier
what-they-led-reader and amendment-initiative patches, without applying them.
Both masks show the same unresolved control pool by source class. No assignment
to either profile from a label, adjacent question, related vote or filename.

* The two introduced bills (119 H.R.7733 and 6789) identify Mrs. Foushee as
  introducer. GovInfo lists Valerie P. Foushee (NC) under Sponsors, separately
  from 10 and 2 cosponsor names respectively. The Clerk profile corroborates
  the name and jurisdiction. The rendered bill fields do not supply an ID.
* The Judiciary docket records Massie of KY offering H.R.2640 ANS #6 and
  passage by voice. The corrected PDF was unavailable for recheck. No
  individual vote or subsequent text outcome follows from that entry.
* Of four prior floor controls, H4518 and H4520 give separate Massie desk
  declarations (Part A 8 and 9). H5518 and H5519 remain calibration metadata
  only. All four lack a fresh complete join here.

[Span pins](spans.json) are SHA-256 of UTF-8 rendered selections with whitespace
collapsed. To recheck, pass a dictionary keyed by those pins as the second
argument to controls(calibration_bytes, passages). Use the IH introducer line
through “Committee on the Judiciary”, the details Sponsors heading through
the cosponsor list, the Clerk Markdown name heading through the district and
party line, the docket bullet through its added timestamp with link rendered
as [PDF], and each numbered offer heading through its first “obligated or
expended for” sentence. The ordinary offline run checks the pins and replays
observations only. The seven controls are outside the exact 39.

For a native reader, first freeze an independent inventory of both IDs across
the same Congress and dates using official sponsor and cosponsor histories,
including withdrawals. Track eligible, retrieved, ID-confirmed and stage-checked
totals separately for bills, committee offers and floor actions. Reconcile these
seven controls first against source-identified records. Join by stable action ID
and show the role, date, exact version and source together only after validation.
Keep vote evidence independent. No member marks, scoring or reader changes here.
