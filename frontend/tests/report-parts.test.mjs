import assert from "node:assert/strict";
import test from "node:test";
import { amendmentStage } from "../lib/amendmentStage.mjs";
import pins from "../lib/reportParts.mjs";
import { context, partRow } from "./role-fixtures.mjs";

test("Clerk conflict stays outside the projection even with a caller correction", () => {
  assert.equal(pins.length, 2);
  for (const part of ["A", "B", undefined]) {
    assert.equal(amendmentStage(context, { ...partRow(575), part }), null);
  }
  const [housing, report] = pins;
  assert.equal(housing.part, "B");
  assert.equal(housing.offer, undefined);
  assert.equal(housing.decision.result, "rejected");
  assert.equal(report.part, "E");
  assert.match(report.offer.text, /al-Shabaab\.$/);
  assert.match(report.offer.source, /PgH2561-10.htm$/);
  assert.equal(report.decision.result, "agreed to");
});

test("different profile, report stage or source cannot supply another receipt", () => {
  for (const pin of pins) {
    const row = partRow(Number(pin.action.split(":").at(-1)));
    const other = pins.find(x => x !== pin);
    const deemed = pin.part === "B" ? "A" : "D";
    assert.equal(amendmentStage(context, row), pin);
    assert.equal(amendmentStage(context, row, undefined), null);
    assert.equal(amendmentStage({ ...context, evidenceMemberId: "leg_valerie_p_foushee" }, row), null);
    for (const patch of [
      { part: deemed }, { report_part: deemed }, { vote_context: { part: deemed } },
      { member_id: "F000477" }, { source_url: other.voteSources[0] },
      { action_meaning_sources: [other.printing] }, { source_basis: [other.decision.source] },
      { raw_evidence: { ...row, part: deemed } }, { individual_offer: { ...pin, offer: other.offer } },
      { governed_receipt_projection: { canonical_action_id: pin.action, report_part: deemed,
        vote_sources: [{ url: row.source_url }] } },
    ]) assert.equal(amendmentStage(context, { ...row, ...patch }), null);
  }
});
