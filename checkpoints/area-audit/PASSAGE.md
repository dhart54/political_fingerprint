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

## Local passage references

Run `python -B locators.py` here to verify the generated excerpts against both audits. Use `--write` only to regenerate them. From frontend run `node --test tests/passage-sources.test.mjs` and `node tests/role-phone.cjs`. From the repository root run `MARK_FREE_ONLY=1 sh checkpoints/role-card/journey.sh areas` with installed dependencies and Chromium (set CHROMIUM_PATH for a system installation).

| House roll | Pinned document | Local reference |
| --- | --- | --- |
| 83 | H.R. 1048 EH | §2(a), proposed §117(a)(1) including both branches |
| 151 | H.R. 2483 EH | §103(a)(1)(B) and §103(c), change to §392A(e) authorization |
| 33 | H.R. 27 EH | §2, proposed Schedule I (e)(1), (3)–(4) and §7(a) |
| 23 | S. 5 ES | §2, conditions and detainer in separate extracts. House PDF pages 2 lines 13–21 and 3 lines 6–11 when that exact document is supplied. |

Read excerpt expands locally. The HTML extracts preserve the evidence files' joined lines and quotation marks. The PDF extracts retain printed line numbers. A document supplied only as later context cannot activate the excerpt. The external full-document anchors are unchanged. No section identifier, text fragment, page hash or search query is generated or trusted as an anchor.

The isolated browser replay checks actual quote content and viewport position after reopening each synthetic receipt at 320 and 360 px. The PDF variant is checked separately in static component rendering. External Clerk and GovInfo clicks in the journey use intercepted destinations. Live Chromium attempts for the four GovInfo bill HTML documents failed at tunnel connection, before document load. No external section or PDF landing was verified. Do not infer live navigation, member coverage or reader comprehension from this replay.

## Justice qualification on Roll 33

The reader question is whether omission from a published list would by itself settle coverage.
[House-engrossed H.R. 27](https://www.govinfo.gov/content/pkg/BILLS-119hr27eh/html/BILLS-119hr27eh.htm)
§2 would allow a list and says omission alone does not negate control for a qualifying substance.
Paragraph (3) separately excludes control by Attorney General action under §201 and express listing
in another schedule from this proposed treatment. The extracts omit the paragraph (2) definition.
They cannot classify a particular substance. Section 7(a) ties applicability to enactment.
The recorded action establishes House passage only.

Run `sh independence.sh >/dev/null` and `python -B -m unittest test_material` here.
The original comparison still uses (e)(1). Only the reader projection adds the qualifications.
The current and prior House bills share the same §2 digest, so require the 119th measure, EH
source, date, applicability text and Roll 33 chain. The official link opens the whole document.

## Health authorization on Roll 151

On June 4, 2025 the [House passed H.R. 2483](https://clerk.house.gov/Votes/2025151)
as a whole. H2457 records the final House question. The [numbered print](https://docs.house.gov/billsthisweek/20250602/RCP_H2483_xml%20(002).pdf)
119-4 page 5 lines 1–6 and [House text](https://www.govinfo.gov/content/pkg/BILLS-119hr2483eh/html/BILLS-119hr2483eh.htm)
§103(c) replace the PHSA §392A(e) authorization of $496,000,000 annually for FY2019–23
with $505,579,000 for each of FY2026–30. The separate §103(a) excerpt concerns program language.
The Part A amendments add text to titles II–IV. Section 103 is in title I.

[Public Law 119-44](https://www.govinfo.gov/content/pkg/PLAW-119publ44/html/PLAW-119publ44.htm),
December 1, 2025, 139 Stat. 671, independently confirms this clause. The earlier H.R. 4531
House text used FY2024–28 for the same annual amount. Neither the earlier proposal nor the
later law supplies the House citation. These provisions establish no particular amount
appropriated, obligated or spent, and no service delivery. No later appropriations were assessed.

Run `python -B -m unittest test_renewal test_house_passage` and `python -B locators.py` here.
From frontend run `node --test tests/passage-sources.test.mjs` and `node tests/role-phone.cjs`.
The latter checks static layout after scrolling to the disclosure. The original comparison
and the narrower §103(a) interpretation remain unchanged.

## FY2026 funding boundary and Roll 23 fallback

The bounded [FY2026 test](fy26-scope.md) has no program appropriation result.
The [GovInfo appropriations text requested](https://www.govinfo.gov/content/pkg/PLAW-119publ75/html/PLAW-119publ75.htm)
was unavailable for review. No account or program amount was extracted.
The annual authorization cannot supply an appropriation, allocation, outlay or service count.
A future match needs enacted or incorporated language tying a specific amount and year
exclusively to PHSA §392A, not an inference from a general injury account.

For the separate [Senate text before the House](https://www.govinfo.gov/content/pkg/BILLS-119s5es/html/BILLS-119s5es.htm),
compare [House copy](https://docs.house.gov/billsthisweek/20250120/s5_es.pdf) p. 2 lines 13–21
and p. 3 lines 6–11. Both conditions in (1)(E) are necessary. A qualifying arrest is
one alternative for (ii). Paragraph (3) distinguishes issuing the detainer from taking
custody if officials are not already detaining the person. This clause does not determine
what other authorities require or what happened to any individual.

## Federal Prison Oversight Act • House Roll 220

The sanitized [Clerk header](https://clerk.house.gov/Votes/2024220) records passage of
H.R. 3019 on May 21, 2024 on the motion to suspend the rules and pass as amended.
The [House text](https://www.govinfo.gov/content/pkg/BILLS-118hr3019eh/html/BILLS-118hr3019eh.htm)
and [Public Law 118-71](https://www.govinfo.gov/content/pkg/PLAW-118publ71/html/PLAW-118publ71.htm)
approved July 25 agree on these selected clauses. Section 2(a) adds 5 USC §413(e).
DOJ's Inspector General conducts periodic inspections of Bureau-operated correctional
facilities, excluding post-incarceration residential re-entry centers. Notice is optional.

| Provision | Trigger | Duty |
|---|---|---|
| §2(b) | Specific appropriations available to both DOJ and its Inspector General | Act takes effect 90 days later. Funding date unverified. |
| (2)(C), (E) | Risk methodology and protocols within 18 months of enactment | Risk-based schedule with more frequent inspections for higher-risk facilities. The 18 months concerns methodology, not completion of inspections. |
| (2)(D)(i) | Completion of a covered inspection or qualifying multi-facility group | Within six months the Inspector General must submit the final report to the Attorney General, specified committees, employee representatives and public. |
| (2)(F)(i) | Inspector General issues a (D) report | Bureau must respond in writing with a corrective action plan within 60 days. |

[DOJ OIG report 26-055](https://oig.justice.gov/sites/default/files/reports/26-055.pdf)
documents an unannounced visit at USP Canaan June 2–5, 2025. The report describes
its work as consistent with the Act and notes an appropriations lapse delayed
report completion and release. The [release announcement](https://oig.justice.gov/news/doj-oig-releases-inspection-bops-united-states-penitentiary-canaan)
is dated May 21, 2026. These establish one visit and publication. They do not establish
the effective date, statutory inspection completion date, submission to all recipients,
timeliness, corrective action or systemwide performance.

Replay `python -B -m unittest test_inspection test_owner_check` then `python -B locators.py`.
The two pinned packets cover selected extracts with wrapped whitespace joined.
Only statutory page and editorial note markers are removed in the deadline comparison.
The existing comparison inventory stays frozen. The native excerpt requires the
original House source and exact question. No profile is assigned from this test.

## Later evidence in the reader

The House action and original excerpt remain the anchor. Only verified subsequent events
receive their own dates and sources. Health has a December 1 enactment and a fiscal window.
No spending or delivery event is established. Justice has July 25 enactment, a conditional
effective date, an on-site interval and a distinct report announcement. Neither the visit
end nor the announcement supplies an inspection completion date.

The reader uses only the pinned event fields. Conflicting source metadata with the same
stage or URL withholds that event. It cannot add events, retime another event or change
the House excerpt. Missing execution evidence remains unknown. The synthetic negative
tests in `tests/passage-sources.test.mjs` and `tests/role-phone.cjs` use no individual votes.
