import test from "node:test";
import assert from "node:assert/strict";
import { amendmentStage } from "../lib/amendmentStage.mjs";
import { roleDecision } from "../lib/verifiedRole.mjs";
import packages from "../lib/enBloc.mjs";
import { context, packageRow } from "./role-fixtures.mjs";

const ctx = { ...context, scope: "all" };

test("three package decisions, references only, no component effects or credit", () => {
  const holds = [[240,245,246,247,248,257,260,264,270,275,279,289,290], [85,88,93,101], []];
  assert.equal(packages.length, 3);
  for (const [i, roll] of [297, 361, 180].entries()) {
    const row = packageRow(roll);
    const { enBloc, later } = amendmentStage(ctx, row);
    assert.equal(enBloc.package, [5,4,2][i]);
    assert.equal(enBloc.componentNumbers.length, [55,17,7][i]);
    assert.ok(Object.isFrozen(enBloc.componentNumbers));
    assert.deepEqual(enBloc.textHolds, holds[i]);
    for (const n of enBloc.textHolds) assert.ok(enBloc.componentNumbers.includes(n));
    assert.ok(enBloc.componentNumbers.every(Number.isInteger));
    assert.equal(later.stage, "house-en-gros");
    assert.notEqual(later.source, enBloc.decision);
    assert.equal(roleDecision(ctx, row).disposition, "no_unique_receipt");
    assert.doesNotMatch(JSON.stringify(enBloc), /"text"|sponsor|member|position|enactment/i);
    assert.deepEqual(amendmentStage(ctx, { ...row, source_url: enBloc.voteSources[1] }), { enBloc, later });
  }
});

test("an upstream extract, mixed action or component cannot own a package decision", () => {
  for (const pin of packages) {
    const row = packageRow(Number(pin.roll.slice(4)));
    for (const patch of [
      { rollcall_number: 999 }, { vote_type: "final_passage" }, { stage: "enactment" },
      { source_url: pin.report }, { source_url: pin.later.source }, { final_result: "Passed" },
      { package_number: 28 }, { component_number: pin.componentNumbers[0] },
      { member_id: "F000477" }, { raw_evidence: { ...row, en_bloc: null } },
      { source_basis: [pin.later.source] }, { vote_sources: [pin.designation] },
      { governed_receipt_projection: { canonical_action_id: pin.action,
        vote_sources: [{ url: row.source_url }], component_id: 1 } },
    ]) assert.equal(amendmentStage(ctx, { ...row, ...patch }), null);
    for (const bad of [
      undefined, null, { report: pin.report, record: pin.record },
      { ...pin, package: 28 }, { ...pin, action: "house:119:1:181" },
      { ...pin, componentNumbers: [...pin.componentNumbers, pin.componentNumbers[0]] },
      { ...pin, componentNumbers: pin.componentNumbers.slice(1) },
      { ...pin, componentProof: "" }, { ...pin, decision: pin.designation },
      { ...pin, decisionHash: null }, { ...pin, sponsor: "synthetic" },
      { ...pin, stage: "offered" }, { ...pin, text: "adopted" },
    ]) {
      assert.equal(amendmentStage(ctx, row, bad), null);
      assert.equal(amendmentStage(ctx, { ...row, en_bloc: bad }), null);
    }
  }
});

test("withhold only the independent House stage if its evidence fails", () => {
  const row = packageRow(297);
  const { later, ...base } = packages[0];
  for (const bad of [undefined, null, packages[1].later, { ...later, source: base.decision },
    { ...later, stage: "enactment" }, { ...later, sha256: "" }]) {
    const packet = { ...base, later: bad };
    assert.deepEqual(amendmentStage(ctx, row, packet), { enBloc: base, later: null });
    assert.deepEqual(amendmentStage(ctx, { ...row, en_bloc: packet }), { enBloc: base, later: null });
  }
});
