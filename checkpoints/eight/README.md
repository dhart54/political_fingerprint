# Eight House amendment exceptions · September 2025

At af31007a392da760ca655ae51aaf02fe8315cd39, before inspecting results,
select every reconcile row for 119hr4553 and 119hr3838 from the 55 flagged
questions. [Frozen scope](scope.ndjson) SHA-256
b427c7f8741f28aaea7f24f672780b0dca6f11e387c4a3bcbbbdd327e07c0c8b.

## What is independently supported

[Actions](actions.ndjson) carry Clerk and Record identities. [Proof](proof.json)
links official documents and pins each bounded passage. The Clerk evidence
is the approved frozen XML header projection, without individual marks.
The report, offer, resumed recorded question and disposition were independently
checked. All eight are decisions on amendments in Committee of the Whole.
In each case the initial voice call favored the ayes, proceedings were postponed
and the Clerk redesignated the amendment. The recorded result controls here.
No separate credit for a voice call or postponement. No final passage claim.

Seven newly matched questions plus one prior recovery. Six complete report
and floor bodies match after whitespace collapse, including five of the seven
new cases. All three adopted sections match their offered bodies in the
House-engrossed print. All eight remain held for formal identity. The public
index has no sponsor ID for these amendments. Status identifiers remain
inherited. Names in a report, speech or Clerk descriptor cannot fill the
formal field. No action credit, reader updates or changes to the earlier
energy cohort, 91-record inventory or historical controls.

### H.R. 4553 · September 3

[Report 119-232](https://www.govinfo.gov/content/pkg/CRPT-119hrpt232/html/CRPT-119hrpt232.htm)
and the [four offers](https://www.govinfo.gov/content/pkg/CREC-2025-09-03/html/CREC-2025-09-03-pt1-PgH3796.htm)
recover the missing printed keys. The last three page leads pointed to the
article start. Perry presented four separate pairs of instructions. Each
increased page 74 line 5 by the amount of its own reduction. Repeated
wording and a common destination do not identify the amendment.

| Roll | Clerk order | Print | Offer | Reduction page/line | Amount | Recorded result |
|---|---|---|---|---|---:|---|
|231|8|27|H3815|33/24|$35,000,000|Rejected|
|232|9|28|H3816|62/20|$13,319,727|Rejected|
|233|10|29|H3817|63/9|$2,063,381|Rejected|
|234|11|30|H3818|63/4|$16,003,526|Rejected|

[Recorded questions and announcements, H3823–26](https://www.govinfo.gov/content/pkg/CREC-2025-09-03/html/CREC-2025-09-03-pt1-PgH3821.htm).
All four bodies match exactly. No inference from the absence of any later text.

### H.R. 3838 · September 9–10

[Report 119-255 Part A](https://www.govinfo.gov/content/pkg/CRPT-119hrpt255/html/CRPT-119hrpt255.htm),
[September 9 offers](https://www.govinfo.gov/content/pkg/CREC-2025-09-09/html/CREC-2025-09-09-pt1-PgH3915.htm)
and [September 10 questions](https://www.govinfo.gov/content/pkg/CREC-2025-09-10/html/CREC-2025-09-10-pt1-PgH4215-3.htm)
supply the missing Part A on Rolls 250–252. Retain the original conflicts
in the frozen status projection. [Roll 247's offer](https://www.govinfo.gov/content/pkg/CREC-2025-09-10/html/CREC-2025-09-10-pt1-PgH4176-6.htm)
was on September 10. Its existing receipt digest, pages, result and
engrossed section are checked again. It contributes no new question.

| Roll | Print | Presenter | Offer | Report to offer | Recorded decision | House print |
|---|---|---|---|---|---|---|
|247|A15|Mace|H4180|Exact|Agreed|§549K|
|250|A7|Smith of New Jersey|H4120|Spacing hold|Rejected|Inapplicable|
|251|A9|Patronis|H4122|Exact|Agreed|§324|
|252|A11|Wilson of South Carolina|H4125|Spacing hold|Agreed|§1733G|

Roll 250 differs at hyphen breaks in Mid-Atlantic and low-level. Roll 252
differs in spacing after property.-- before The. These remain distinct
hashes. The [House print](https://www.govinfo.gov/content/pkg/BILLS-119hr3838eh/html/BILLS-119hr3838eh.htm)
comparison removes only the insertion direction and placeholder number,
then requires the specified numbered section heading and all remaining text.
The later match does not repair an earlier difference or establish enactment.

## Reproduction

Run `sh replay.sh` here with Python 3.11+, GNU coreutils and the bootstrap,
hr1 and record-questions siblings. Offline replay rebuilds the index, checks
the earlier digests and compares both outputs from pinned observations.

For independent extraction, set PACKETS to an absolute temporary JSON file
indexed by the eight roll keys. Use the fields under urls in proof.json and
the text fields under span_hashes. SHA-256 covers UTF-8 with whitespace
collapsed. Take report from the numbered heading through the text before
the divider, offer from its numbered heading through the five-minute time
allocation, question from the resumed numbered heading through the bracketed
roll identifier only. Skip all names and marks. Take end from the Chair's
“So the amendment was” through “as above recorded.” For the three accepted
amendments take engrossed from the numbered SEC. heading through the last
sentence before the next subtitle. Run the same script to repeat the
comparisons and nine substitution controls. Keep passages outside Git.
