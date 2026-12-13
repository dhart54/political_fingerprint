import assert from "node:assert/strict";
import test from "node:test";
import { amendmentStage } from "../lib/amendmentStage.mjs";
import individual from "../lib/individualOffers.mjs";
import { context } from "./role-fixtures.mjs";

function fixture(pin) {
  return {
    canonical_action_id: pin.action, chamber: "house", congress: 118, session: 1,
    rollcall_number: Number(pin.action.split(":").at(-1)), vote_date: pin.recorded,
    vote_type: "amendment", question: "On Agreeing to the Amendment",
    measure_reference: { congress: 118, type: "hr", number: Number(pin.parent.slice(5)) },
    source_url: pin.voteSources[0], final_result: "Failed",
  };
}

test("three distinct rejected offers, no formal role or package", () => {
  for (const pin of individual) {
    const row = fixture(pin);
    assert.equal(amendmentStage(context, row), pin);
    assert.equal(amendmentStage(context, { ...row, source_url: pin.voteSources[1] }), pin);
    assert.equal(pin.decision.result, "rejected");
    assert.equal(pin.scope, "individual-amendment");
    assert.doesNotMatch(JSON.stringify(pin), /sponsor|bioguide|member_id/i);
    assert.ok(Object.isFrozen(pin.offer));
  }
  assert.equal(individual.length, 3);
  assert.match(individual[1].offer.text, /failed to vote on passage/);
  assert.equal(individual[2].report, null);
});

test("same presenter, related print, voice and grouped dispositions are not substitutes", () => {
  for (const pin of individual) {
    const row = fixture(pin);
    for (const patch of [{ report: "118-141" }, { part: "B" }, { package_number: 5 }, { printed: 35 }, { component_numbers: [10, 11] },
      { en_bloc: {} }, { vote_type: "final_passage" }, { individual_offer: null },
      { final_result: "Agreed to" }, { source_url: pin.offer.source }, { stage: "EH" },
      { member_id: "F000477" }, { raw_evidence: { ...row, source_url: pin.printing } }]) {
      assert.equal(amendmentStage(context, { ...row, ...patch }), null);
    }
    for (const other of individual.filter(x => x !== pin)) {
      assert.equal(amendmentStage(context, row, { ...pin, offer: other.offer }), null);
      assert.equal(amendmentStage(context, row, { ...pin, decision: other.decision }), null);
    }
    for (const patch of [{ source: pin.printing }, { stage: "reported" },
      { text: "did not pass a joint resolution" }]) {
      assert.equal(amendmentStage(context, row, { ...pin, offer: { ...pin.offer, ...patch } }), null);
    }
  }
});
