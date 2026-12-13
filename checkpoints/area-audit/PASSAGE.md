# S. 5 · House passage, January 22, 2025

Run `python -B -m unittest test_passage` and `python -B passage.py` from this directory.
From frontend run `node --test tests/passage-sources.test.mjs lib/publicReceipt.test.mjs lib/officialVoteLinks.test.mjs`.
With the existing browser dependencies, `node tests/role-phone.cjs` checks offline 320px link order and fallback. This is a synthetic component check. The source destinations are checked separately through the official documents.

* s5.json pins the House schedule and Senate-engrossed copy, H. Res. 53 §2, closed rule, Clerk passage header and same-title H.R. 29 negative.
* s5-passage.json pins Congressional Record H277 (call and text), H284 (third reading and postponement), H285–286 (resumed passage, Roll 23 and outcome), and January 23 S333 (House message expressly confirms passage without amendment).
* In §2 the two extracts on conditions and the detainer match the Senate text, House copy and Record, enrolled text, and Public Law 119-1 approved January 29. The comparison joins wrapped lines and accounts for the Record quotation glyphs and detainer heading typography. No whole-document equality test. Digests cover the selected evidence files.

The native receipt recognizes the pinned HTML links and House PDF only for the exact question. It puts the Senate text first and labels supplied later documents separately. A later citation alone can lead to the independently verified House copy. Empty evidence never supplies a document. This does not verify the wording of any associated summary or alter topic or profile coverage.

## Three House-originated bills

In this directory run `python -B house_passage.py` or supply any one of 83, 151, 33 as an argument. Run `python -B -m unittest test_house_passage test_passage` and the frontend checks above. The pinned public extracts in house-passage.json supplement the existing Health evidence in ../stripped/health.json. No member positions are inputs.

All three recorded questions follow engrossment and third reading. Retain the exact House-engrossed (EH) links. These findings cover the quoted clauses and the recorded passage stage only.

* **Education, March 27, 2025, Roll 83.** H. Res. 242 and March 25 H1247–48 establish the deemed Rules Committee Print 119-1 substitute. Compare §2, proposed §117(a)(1), including (A)(i), (A)(ii) and (B). The $50,000 amount in (A)(i) does not apply to every disclosure. Amendment 4 proposed $1 at H1257. H1258 records a demand after an apparent voice majority. March 27 H1313–14 identifies the resumed question and rejection on Roll 80. H1315–16 records the return of the amended bill, agreement to further amendments and passage. The EH text retains $50,000.
* **Justice, February 6, 2025, Roll 33.** H. Res. 93 and H520 establish the deemed Part A amendment. Compare §2 through proposed schedule I (e)(1), including the exemption and other-schedule qualifications. H533–34 identifies the Part B amendment rejected on Roll 32. H534–35 records passage. No later Senate or law text is needed to establish this action.
* **Health, June 4, 2025, Roll 151.** Reuse the checked H. Res. 458, Print 119-4 p. 3, Part A amendment scope and EH §103(a)(1)(B) comparison. H2457 independently records the amended return, collective agreement, engrossment and passage. The replacement is in §392A(a)(2)(D) of the Public Health Service Act.

Only line wrapping, paired quotation glyphs, heading case and em dash typography are reconciled in the two new comparisons. The Clerk headers are independent of the Record extracts. The native vote-link check is scoped to these three canonical IDs. It filters mismatched destinations without adding links or revising summaries. The mismatched Roll 80 input is a synthetic regression case. No occurrence in live data is asserted.
