import test from "node:test";
import assert from "node:assert/strict";
import { context, row } from "./role-fixtures.mjs";
import { amendmentStage, offerChange } from "../lib/amendmentStage.mjs";
import pin from "../lib/partAOffer.mjs";

export const scope = { ...context, scope: "119" };
export const example = { ...row, congress: 119, session: 2, rollcall_number: 29,
  canonical_action_id: "house:119:2:29", vote_date: "2026-01-15",
  measure_reference: { congress: 119, type: "hr", number: 2988 },
  source_url: "https://clerk.house.gov/Votes/202629" };

test("Part A is the House amendment, with no new role or operative balance", () => {
  for (const source_url of pin.voteSources) {
    assert.equal(amendmentStage(scope, { ...example, source_url }), pin);
  }
  assert.equal(pin.decision.body, "House");
  assert.equal(pin.decision.resultPage, "H905");
  assert.equal(offerChange(scope, example), null);
  assert.equal(amendmentStage(context, example), null);
  assert.equal(amendmentStage(scope, example, { ...pin, decision: { ...pin.decision, body: "Committee" } }), null);
});

test("no adjacent measure, prior version, unverified alias or later passage", () => {
  for (const bad of [{ measure_id: "119hr2262" }, { measure_reference: { ...example.measure_reference, number: 2262 } },
    { bill_version: "RH" }, { bill_version: "EH" }, { stage: "reported" }, { part: "B" },
    { rollcall_number: 31 }, { question: "On Passage" }, { source_url: "https://clerk.house.gov/Votes/2026029" }]) {
    for (const outer of [bad, {vote_context:bad}, {raw_evidence:{...example,...bad}},
      {governed_receipt_projection:{canonical_action_id:pin.action,vote_sources:[{url:example.source_url}],vote_context:bad}}]) {
      assert.equal(amendmentStage(scope, { ...example, ...outer }), null);
    }
  }
});
