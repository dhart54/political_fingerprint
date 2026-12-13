import assert from "node:assert/strict";
import test from "node:test";
import { context, row } from "./role-fixtures.mjs";
import { amendmentStage, offerChange } from "../lib/amendmentStage.mjs";
import receipt from "../lib/roll487Offer.mjs";

export const substitute = { ...row, canonical_action_id: "house:118:2:487", session: 2,
  rollcall_number: 487, vote_date: "2024-12-05", measure_reference: { congress: 118, type: "hr", number: 7198 },
  source_url: "https://clerk.house.gov/Votes/2024487", final_result: "Failed" };

test("Part B full replacement has its own decision and no formal attribution", () => {
  assert.equal(amendmentStage(context, substitute), receipt);
  assert.equal(receipt.decision.body, "House");
  assert.equal(receipt.decision.result, "rejected");
  assert.match(receipt.offer.text, /^Strike all after the enacting clause/);
  assert.equal(offerChange(context, substitute), null);
  assert.equal(amendmentStage(context, substitute, {...receipt, sponsor:"unsupported"}), null);
});

test("do not borrow adjacent No. 1, recommittal, passage, same-title bill or unverified amendment ID", () => {
  for (const patch of [{amendment_id:"118hamdt1232"}, {part:"A"}, {measure_id:"118hr5349"}, {measure_reference:{...substitute.measure_reference, number:5349}},
    {bill_version:"RH"}, {bill_version:"EH"}, {rollcall_number:488}, {rollcall_number:489},
    {question:"On Passage"}, {source_url:"https://clerk.house.gov/Votes/2024488"}]) {
    for (const item of [patch, {vote_context:patch}, {raw_evidence:{...substitute,...patch}},
      {governed_receipt_projection:{canonical_action_id:receipt.action,vote_sources:[{url:substitute.source_url}],vote_context:patch}}]) {
      assert.equal(amendmentStage(context, {...substitute,...item}), null);
    }
  }
  assert.equal(amendmentStage(context, {...substitute, amendment_id:"118hamdt1232"}), null);
});
