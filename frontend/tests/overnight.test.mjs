import test from "node:test";
import assert from "node:assert/strict";
import { context, partRow } from "./role-fixtures.mjs";
import { amendmentStage, offerChange } from "../lib/amendmentStage.mjs";
import overnight from "../lib/overnightOffers.mjs";

test("H.R. 21 separates the offer, voice procedure and resumed question", () => {
  const [pin] = overnight;
  const row = { ...partRow(75), clerk_order: 48, printed: 68, offer_date: "2023-01-26",
    vote_context: { vote_date: "2023-01-27", rollcall_number: 75, printed: 68 } };
  assert.equal(amendmentStage(context, row), pin);
  assert.equal(offerChange(context, row), null);
  for (const patch of [{ printed: 67 }, { printed: 48 }, { clerk_order: 68 },
    { offer_date: row.vote_date }, { offer_source: pin.decision.source },
    { vote_date: row.offer_date }, { final_result: "Agreed to" },
    { source_url: "https://clerk.house.gov/Votes/202374" }, { member_bioguide_id: "F000477" }]) {
    assert.equal(amendmentStage(context, { ...row, ...patch }), null);
  }
});

test("nested conflicts cannot borrow the outer roll across individual receipts", () => {
  for (const roll of [75, 341, 144, 260]) {
    const row = partRow(roll);
    const pin = amendmentStage(context, row);
    assert.ok(pin);
    if (roll !== 75) assert.ok(offerChange(context, row));
    for (const vote_context of [{ printed: 999 }, { rollcall_number: roll - 1 },
      { vote_date: "2023-01-01" }, { report: "118-999" }, { source_url: pin.offer.source },
      { canonical_action_id: "house:118:1:74" }]) {
      for (const patch of [{ vote_context }, { raw_evidence: { ...row, vote_context } },
        { governed_receipt_projection: { canonical_action_id: pin.action,
          vote_sources: [{ url: row.source_url }], vote_context } }]) {
        assert.equal(amendmentStage(context, { ...row, ...patch }), null);
        assert.equal(offerChange(context, { ...row, ...patch }), null);
      }
    }
  }
});
