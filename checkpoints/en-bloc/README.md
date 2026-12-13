# Three recorded en bloc questions

Run `sh checkpoints/en-bloc/replay.sh` from the repository. This verifies the frozen index, replays the prior question partition and checks the pinned official extracts and component fingerprints offline. It does not refetch or recompare full text by default. The scope is every remaining en bloc discrepancy at b7b87d0c. The result moves 38 to 41 identified questions out of 55, with 14 unresolved. No review, formal sponsorship, ballot or reader coverage changes.

|Clerk roll|Offer in House Record|Printed numbers|Recorded decision in Committee of the Whole|Later House agreement en gros|Strict matches|
|---|---|---|---|---|---|
|2023 297|July 12 H3465, package 5|118-141 B, 236–290|July 13 H3503–04|July 14 H3598–99|42/55|
|2023 361|July 20 H3863, package 4 (Clerk order 28)|118-147 A, 60–61, 85, 87–94, 99–104|July 20 H3871–72|July 20 H3873|13/17|
|2025 180|June 25 H2953, package 2|119-167, 1, 14, 15, 19, 25, 28, 32|June 25 H2957|June 25 H2958|7/7|

Each roll agreed to one package. The initial voice result was followed by a recorded demand, postponement and redesignation. The governing rules barred division. H.Res. 530 allowed pro forma amendments for debate and Carter offered as designee. H.Res. 583 authorized further consideration after H.Res. 582. The later House excerpts show collective agreement to amendments reported back. They establish neither an individual decision on any component nor its survival unchanged in engrossed or enacted text.

`proof.json` gives official links, Clerk headers and procedural excerpts. PDF spacing is flattened, extraction control characters removed and a page footer elided. For H.Res. 530 use the Record and adoption Digest. The separate EH document was inaccessible. The inherited amendment IDs remain upstream metadata. Only the whole package returned by replay passes `accepts`. This is a source audit with no native UI wiring.

## Rechecking text

During preparation the report and Record HTML bodies were compared separately for all 79 designations, with the ordered headings also checked in the House PDF. Each component in components.json carries the printed number, House heading page and two SHA-256 values over UTF-8 bodies. Collapse whitespace runs and trim only. Edits are [zero-based Record character offset, Record fragment, report fragment]. Hold every difference even for a space, section blank or letter case. Only 62 printed bodies match the offered package texts under this test. The other 17 retain their membership and distinct fingerprints. No digest certifies later codification.

For independent comparison supply a directory to replay.sh containing bounded offer and report extracts only. Per roll key K use htK.json (Record HTML), hoK.json (House PDF) and repK.json (report HTML), arrays of [line index, zero-based PDF page as string or empty string, trimmed line]. Use the record, floor and report URLs in proof.json. Preserve line order, printed punctuation, blank lines, report separators and HTML page markers. Start HTML at the named package heading, PDF at its first numbered amendment and report at the first designated numbered heading in the specified part. Stop after the last designated body before debate, another part or another entry. Include intervening nonmembers in the report. Use rendered preformatted text, with headings starting on their own lines. The parser discards heading material through the report debate time and removes Record page markers. Extraction differences fail closed against the frozen fingerprints. Never supply roll lists.
