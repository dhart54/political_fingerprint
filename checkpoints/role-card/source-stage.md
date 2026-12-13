# Receipt evidence by stage

The existing amendment detail gate checks the reviewed action, bill, floor
stage, date, question, report, printed number and Clerk sources. Conflicting
identity in a governed projection also disqualifies an extra floor role.
It does not rewrite the original receipt. No new reader fields are added.

Each optional field requires its own ordered evidence. The producer supplies
a candidate against an independent reviewed pin. Never construct the pin
from the candidate. The whole path must agree, including stage, action,
source, passage or hash and order. A source format check alone cannot
validate a passage. Paths describe evidentiary dependencies. File dates and
the latest document in a package cannot establish a chain of amendments.
No gate certifies sequence completeness from matching pins alone.

| Existing case | What the evidence supports | What stays out |
|---|---|---|
| [FY 2024 H.R. 4665](../prior-text/README.md) | Reported account and offered dollar instruction, separately recorded rejection | Operative balance, percentages, or a claim about law |
| [H.R. 3838, Roll 247](../eight/README.md) | Exact offered text and the distinct recorded question | Neighboring text, a substitute or later engrossed section standing in for the offer, even if the wording matches |
| [H.R. 7567, Roll 150](../record-questions/README.md) | Offer, consent to change page references, then modified instructions | Inferring modified wording from an earlier print or a later bill |
| H.R. 2670, Rolls 311 and 312 | Committee rejection and a separate House decision on the same text | Assigning the House decision to the earlier roll |
| Health renewal controls | H.R. 4531 Senate referral and, separately, H.R. 2483 Senate passage followed by Public Law 119-44 | Transferring the later law to the earlier measure or using it to establish the original House question |

Only the first two rows exercise existing card content. The other rows
are source controls. No substitute is authorized for display by this
checkpoint. An unproven field stays absent even if a sibling field passes.
The normal two-argument selector uses its bundled pins. An explicitly
missing producer packet returns no detail. No holds are relaxed.

## Offline checks

    cd frontend
    node --test tests/source-stage.test.mjs tests/amendment-stage.test.mjs tests/verified-role.test.mjs
    CHROMIUM_PATH=/usr/bin/chromium node tests/role-phone.cjs
    CHROMIUM_PATH=/usr/bin/chromium sh ../checkpoints/role-card/journey.sh

The Health fixture contains only the three source records from the
renewalPins declaration in 2026-12-13-health-renewal.patch. The test
reproduces that declaration's digest. The patch is unapplied and the
official XML and law hashes are inherited, with no fresh retrieval.
The Record tests pin the existing bounded evidence file. Browser tests use
synthetic rows without individual positions. The fallback check compares
server-rendered HTML after excluding the optional stage section.
