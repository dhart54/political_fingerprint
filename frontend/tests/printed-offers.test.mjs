import assert from "node:assert/strict";
import test from "node:test";
import { amendmentStage } from "../lib/amendmentStage.mjs";
import pins from "../lib/printedOffers.mjs";
import { context } from "./role-fixtures.mjs";

function fixture(pin) {
  return { canonical_action_id: pin.action, congress: 118, session: Number(pin.action.split(":")[2]),
    chamber: "house", rollcall_number: Number(pin.action.split(":")[3]), vote_date: pin.recorded,
    question: "On Agreeing to the Amendment", vote_type: "amendment", final_result: "Agreed to",
    source_url: pin.voteSources[0], measure_reference: { congress: 118, type: "hr", number: Number(pin.parent.slice(5)) } };
}

test("Clerk order differs from the report key without changing the question", () => {
  assert.deepEqual(pins.map(p => [p.clerkOrder, p.part, p.printed]), [["2","B","2"],["5","A","10"],["19","B","43"]]);
  for (const pin of pins) {
    const row = fixture(pin);
    assert.equal(amendmentStage(context, { ...row, clerk_order: pin.clerkOrder, printed: pin.printed }), pin);
    assert.equal(amendmentStage(context, { ...row, source_url: pin.voteSources[1] }), pin);
    assert.equal(pin.decision.result, "agreed to");
    assert.doesNotMatch(JSON.stringify(pin), /member|bioguide|sponsor|tally|aggregate/i);
    for (const patch of [{ final_result: "Failed" }, { package_number: 4 }, { clerk_order: 99 },
      { report: "118-99" }, { part: pin.part === "B" ? "A" : "B" }, { source_url: pin.printing },
      { vote_context: { clerk_order: 99 } }, { individual_offer: null }]) {
      assert.equal(amendmentStage(context, { ...row, ...patch }), null);
    }
    if (pin.clerkOrder !== pin.printed) {
      assert.equal(amendmentStage(context, { ...row, printed: pin.clerkOrder }), null);
    }
  }
});

test("reference, digest and stage cannot supply an offer or fill a held body", () => {
  const [, faa, held] = pins;
  assert.match(faa.offer.text, /^Strike section 546/);
  assert.match(faa.offer.reference.source, /#page=63$/);
  assert.equal(held.offer, undefined);
  for (const pin of [faa, held]) {
    for (const offer of [pins[0].offer, { ...faa.offer, text: faa.offer.reference.label },
      { ...faa.offer, reference: { ...faa.offer.reference, source: faa.decision.source } }]) {
      assert.equal(amendmentStage(context, fixture(pin), { ...pin, offer }), null);
    }
  }
});
