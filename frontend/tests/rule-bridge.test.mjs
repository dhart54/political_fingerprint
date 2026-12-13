import assert from "node:assert/strict";
import test from "node:test";
import { amendmentStage, matchesStagePath } from "../lib/amendmentStage.mjs";
import bridges from "../lib/ruleBridges.mjs";
import { context, ruleRow } from "./role-fixtures.mjs";

const ctx = { ...context, scope: "all" };
const cases = [
  [293, 294, "118hres582", "exclusion from consideration"],
  [188, 189, "119hres566", "procedure for concurrence motion"],
  [40, 41, "119hres1014", "deemed amendment to H.R. 7147"],
  [123, 124, "119hres1175", "failed proposal only"],
];

test("exact question paths support House XML, Clerk HTML and consistent projection routes", () => {
  assert.equal(bridges.length, cases.length);
  for (const [roll, companion, parent, boundary] of cases) {
    const row = ruleRow(roll);
    const { rule } = amendmentStage(ctx, row);
    assert.equal(rule.parent, parent);
    assert.equal(rule.boundary, boundary);
    assert.equal(rule.resolution[1].source, "https://clerk.house.gov/Votes/" + row.vote_date.slice(0, 4) + companion);
    assert.equal(rule.amendment.at(-1).result, row.final_result);
    assert.equal(rule.resolution.at(-1).stage, roll === 123 ? "rule-digest" : "adopted-rule");
    assert.equal(rule.resolution[1].result, roll === 123 ? "Failed" : "Passed");
    assert.ok(Object.isFrozen(rule.resolution[1]));
    assert.doesNotMatch(JSON.stringify(rule), /member|author|sponsor|position|bioguide/i);
    const xml = { ...row, vote_type: "amendment", source_url: rule.voteSources[1] };
    const projection = { canonical_action_id: row.canonical_action_id,
      vote_sources: [{ url: row.source_url }], action_meaning_sources: [{ url: rule.amendment[1].source }] };
    for (const item of [xml, { ...row, raw_evidence: xml, governed_receipt_projection: projection },
      { ...row, rule_bridge: structuredClone(rule) }]) {
      assert.equal(amendmentStage(ctx, item, structuredClone(rule)).rule, rule);
    }
  }
});

test("a failed lookup, substituted stage or related outcome cannot create a bridge", () => {
  for (const [roll] of cases) {
    const row = ruleRow(roll);
    const { rule } = amendmentStage(ctx, row);
    const other = bridges.find(x => x !== rule);
    assert.equal(amendmentStage(ctx, row, undefined), null);
    assert.equal(amendmentStage(ctx, row, null), null);
    assert.equal(amendmentStage(ctx, row, other), null);
    const combined = [...rule.amendment, ...rule.resolution];
    assert.equal(matchesStagePath(combined.at(-1).stage, combined, combined), false);
    for (const mutate of [
      x => delete x.resolution,
      x => x.resolution.reverse(),
      x => x.amendment.splice(1, 1),
      x => { x.amendment[0].stage = "adopted-rule"; },
      x => { x.amendment[1].sha256 = other.amendment[1].sha256; },
      x => { x.resolution[1].action = rule.action; },
      x => { x.resolution[1].date = "2025-07-02"; },
      x => { x.resolution[1].question = "On Passage"; },
      x => { x.resolution[1].result = "pending"; },
      x => { x.resolution[1].source = "https://clerk.house.gov/Votes/2025190"; },
      x => { x.resolution[2].source = ""; },
      x => { x.resolution = other.resolution; },
      x => { x.boundary = "bill passed"; },
      x => { x.member = "synthetic"; },
      x => { x.resolution.at(-1).source = "https://www.govinfo.gov/content/pkg/BILLS-119hr7147eh/html/BILLS-119hr7147eh.htm"; },
    ]) {
      const bad = structuredClone(rule);
      mutate(bad);
      assert.equal(amendmentStage(ctx, row, bad), null);
      assert.equal(amendmentStage(ctx, { ...row, rule_bridge: bad }), null);
    }
  }
});

test("underlying bill, adjacent rule, stale scope and conflicting overlays keep the original receipt", () => {
  const row = ruleRow(188);
  const { rule } = amendmentStage(ctx, row);
  for (const patch of [
    { vote_type: "final_passage" }, { question: "On Motion to Concur in the Senate Amendment" },
    { rollcall_number: 189 }, { vote_date: "2025-07-03" }, { stage: "EH" },
    { measure_reference: { congress: 119, type: "hr", number: 1 } },
    { vote_sources: [{ url: rule.resolution[1].source }] },
    { source_url: rule.resolution[1].source }, { source_url: null }, { final_result: "Passed" },
    { raw_evidence: ruleRow(40) }, { raw_evidence: { ...row, rule_bridge: null } },
    { vote_context: { final_result: "Failed" } }, { rule_bridge: undefined },
    { governed_receipt_control: { status: "noncounting_control" } },
    { governed_receipt_projection: { canonical_action_id: row.canonical_action_id,
      vote_sources: [{ url: row.source_url }], action_meaning_sources: [{ url: "https://clerk.house.gov/Votes/2025190" }] } },
  ]) assert.equal(amendmentStage(ctx, { ...row, ...patch }), null);
  assert.equal(amendmentStage({ ...ctx, evidenceMemberId: null }, row), null);
  assert.equal(amendmentStage(context, row), null);
});
