# S. 5 · House passage, January 22, 2025

Run `python -B -m unittest test_passage` and `python -B passage.py` from this directory.
From frontend run `node --test tests/passage-sources.test.mjs lib/publicReceipt.test.mjs lib/officialVoteLinks.test.mjs`.
With the existing browser dependencies, `node tests/role-phone.cjs` checks offline 320px link order and fallback. This is a synthetic component check. The source destinations are checked separately through the official documents.

* s5.json pins the House schedule and Senate-engrossed copy, H. Res. 53 §2, closed rule, Clerk passage header and same-title H.R. 29 negative.
* s5-passage.json pins Congressional Record H277 (call and text), H284 (third reading and postponement), H285–286 (resumed passage, Roll 23 and outcome), and January 23 S333 (House message expressly confirms passage without amendment).
* In §2 the two extracts on conditions and the detainer match the Senate text, House copy and Record, enrolled text, and Public Law 119-1 approved January 29. The comparison joins wrapped lines and accounts for the Record quotation glyphs and detainer heading typography. No whole-document equality test. Digests cover the selected evidence files.

The native receipt recognizes the pinned HTML links and House PDF only for the exact question. It puts the Senate text first and labels supplied later documents separately. A later citation alone can lead to the independently verified House copy. Empty evidence never supplies a document. This does not verify the wording of any associated summary or alter topic or profile coverage.
