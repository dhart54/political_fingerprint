import assert from "node:assert/strict";
import test from "node:test";
import changes from "../lib/offerChanges.mjs";
import { amendmentStage, offerChange } from "../lib/amendmentStage.mjs";
import { context, partRow } from "./role-fixtures.mjs";

test("at-offer comparisons retain separate recorded decisions and contain no tally", () => {
  const [faa, nunn] = changes;
  assert.match(faa.wording, /up to 150 additional hours/);
  assert.match(faa.offer.text, /^Strike section 546/);
  assert.match(nunn.wording, /every 2 years thereafter, the President/);
  assert.match(nunn.offer.text, /30 days after the date of the enactment/);
  for (const [roll, pin] of [[341, faa], [144, nunn]]) {
    assert.equal(offerChange(context, partRow(roll)), pin);
    assert.ok(Object.isFrozen(pin.decision));
    assert.equal(pin.decision.stage, "recorded");
    assert.doesNotMatch(JSON.stringify(pin), /"tally"|139 noes|191 noes|243 ayes/);
  }
  for (const roll of [287, 575]) assert.equal(offerChange(context, partRow(roll)), null);
  const held = { ...partRow(144), rollcall_number: 268, canonical_action_id: "house:118:2:268",
    vote_date: "2024-06-13", measure_reference: { congress: 118, type: "hr", number: 8070 },
    source_url: "https://clerk.house.gov/Votes/2024268" };
  assert.equal(offerChange(context, held), null);
  assert.equal(amendmentStage(context, held).offer, undefined);
});

test("wrong action, text, version, chronology or absent source never fills from another stage", () => {
  for (const [roll, pin, other] of [[341, changes[0], changes[1]], [144, changes[1], changes[0]]]) {
    const row = partRow(roll);
    const original = amendmentStage(context, row);
    for (const patch of [{ parent: other.parent }, { action: other.action }, { version: "EH" },
      { source: "" }, { source: pin.offer.source }, { wording: pin.wording + " " },
      { operation: other.operation }, { stageSource: null }, { chronology: "" }, { preceding: "" },
      { stage: "enacted" }, { at: "2024-05-01" }, { offer: other.offer }, { decision: other.decision }]) {
      const bad = { ...pin, ...patch };
      assert.equal(offerChange(context, row, bad), null);
      assert.equal(offerChange(context, { ...row, offer_change: bad }), null);
      assert.equal(amendmentStage(context, { ...row, offer_change: bad }), original);
    }
    assert.equal(offerChange(context, row, undefined), null);
    for (const patch of [{ bill_version: "IH" }, { base_source: other.source }, { base_source: null },
      { raw_evidence: { ...row, offer_change: null } }, { source_url: other.source },
      { member_id: "F000477" }, { measure_id: other.parent }]) {
      assert.equal(offerChange(context, { ...row, ...patch }), null);
    }
  }
});

test("no-vote exception stays separate from the adjacent offer, the Digest and later law", () => {
  const row = partRow(260);
  const pin = offerChange(context, row);
  const stage = amendmentStage(context, row);
  assert.equal(pin.operation, "exception");
  assert.equal(pin.version, "118-6");
  assert.equal(pin.decision.result, "rejected");
  assert.match(pin.wording, /shall be deemed not to be approved/);
  assert.match(pin.offer.text, /failed to vote on passage/);
  assert.equal(offerChange(context, partRow(259)), null);
  assert.equal(offerChange(context, partRow(259), pin), null);
  const neighbor = amendmentStage(context, partRow(259));
  for (const patch of [
    { source: "" }, { stage: "enacted" }, { parent: "118hr21" }, { version: "RH" },
    { offer: neighbor.offer }, { decision: neighbor.decision }, { chronology: "" },
    { wording: pin.wording.replaceAll("not take effect", "take effect") },
    { offer: { ...pin.offer, text: "Congress does not pass a joint resolution" } },
    { decision: { ...pin.decision, result: "agreed to" } },
  ]) {
    const input = { ...row, offer_change: { ...pin, ...patch } };
    assert.equal(offerChange(context, input), null);
    assert.equal(amendmentStage(context, input), stage);
  }
  assert.equal(offerChange(context, { ...row, final_result: "Passed" }), null);
  assert.equal(offerChange(context, { ...row, measure_id: "118hr21" }), null);
});
