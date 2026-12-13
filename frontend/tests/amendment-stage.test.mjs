import assert from "node:assert/strict";
import { test } from "node:test";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import accountOffers from "../lib/accountOffers.mjs";
import { accountRow, amendment, context } from "./role-fixtures.mjs";
import stages from "../lib/amendmentStages.mjs";
import { amendmentStage } from "../lib/amendmentStage.mjs";
import { roleDecision } from "../lib/verifiedRole.mjs";

const ctx = { ...context, scope: "119" };
const row = amendment(231);
const [first, next] = stages;
const hash = (value) => createHash("sha256").update(value).digest("hex");
function checked(name, digest) {
  const bytes = readFileSync(new URL("../../checkpoints/eight/" + name, import.meta.url));
  assert.equal(hash(bytes), digest);
  return bytes.toString();
}

test("the projection is limited to eight recorded decisions and six verbatim offers", () => {
  const actions = checked("actions.ndjson", "c3b1a2bdf07c4a54b7af0188bf48c47f1006033e87417a29a62f89fc4faaa64c");
  const proof = JSON.parse(checked("proof.json", "b0ba7a35fe4709be3642d546d5481165eb79a475517b7b01c34fda4225711235"));
  const expected = actions.trim().split("\n").map((line) => {
    const r = JSON.parse(line);
    const p = proof[r.roll];
    const n = Number(r.roll.slice(4));
    const action = "house:119:1:" + n;
    assert.equal(r.question_match, "Clerk and Record");
    assert.equal(p.result, r.recorded_result);
    const item = { action, parent: r.measure, stage: "floor", question: r.question,
      recorded: r.recorded_date, voteSources: [r.clerk, "https://clerk.house.gov/evs/2025/roll" + n + ".xml"],
      report: r.report, part: r.part, printed: r.printed,
      decision: { action, stage: "recorded", result: p.result, page: p.disposition_page, source: p.urls.question_url } };
    const fixture = amendment(n);
    const selected = amendmentStage(ctx, fixture);
    assert.deepEqual(selected.decision, item.decision);
    assert.equal(roleDecision(ctx, fixture).proof, undefined);
    if (r.report_to_offer === "exact") {
      const text = selected.offer.text;
      assert.equal(hash(text), p.offered_sha256);
      assert.equal(hash(text), p.printed_sha256);
      item.offer = { action, stage: "offered", date: r.offer_date, page: r.offer_page, source: p.urls.offer_url, text };
    } else {
      assert.ok([250, 252].includes(n));
      assert.equal(selected.offer, null);
      assert.equal(amendmentStage(ctx, { ...fixture, vote_result: "pending" }), null);
    }
    return item;
  });
  assert.deepEqual(stages, expected);
  assert.equal(stages.filter((x) => x.offer).length, 6);
});

test("unbound actions, mixed profiles and wrong Clerk links have no detail", () => {
  for (const changes of [{ chamber: "senate" }, { stage: "EH" }, { vote_type: "motion" },
    { question: "On Passage" }, { rollcall_number: 232 }, { vote_date: "2025-09-04" },
    { measure_reference: amendment(250).measure_reference }, { member_id: "F000477" },
    { source_url: null }, { source_url: amendment(232).source_url }, { raw_evidence: amendment(232) },
    { amendment_id: "119hamdt70" }, { governed_receipt_control: {} }]) {
    assert.equal(amendmentStage(ctx, { ...row, ...changes }), null);
  }
  assert.equal(amendmentStage(context, row), null);
  assert.equal(amendmentStage(ctx, row, next), null);
  assert.deepEqual(amendmentStage(ctx, { ...row, role: "sponsor" }), amendmentStage(ctx, row));
});

test("a missing, pending, wrong-stage or swapped field cannot remove the other proof", () => {
  for (const field of ["offer", "decision"]) {
    const other = field === "offer" ? "decision" : "offer";
    for (const change of [{ source: "" }, { source: first[other].source }, { stage: "EH" },
      { page: null }, { action: next.action }, field === "offer" ? { text: first.offer.text + " " } : { result: "pending" }]) {
      const selected = amendmentStage(ctx, row, { ...first, [field]: { ...first[field], ...change } });
      assert.equal(selected[field], null);
      assert.equal(selected[other], first[other]);
    }
    assert.equal(amendmentStage(ctx, row, { ...first, [field]: next[field] })[field], null);
  }
  for (const change of [{ final_result: "pending" }, { vote_result: "agreed to" },
    { vote_context: { final_result: "passed" } }, { raw_evidence: { ...row, final_result: "pending" } }]) {
    const selected = amendmentStage(ctx, { ...row, ...change });
    assert.equal(selected.decision, null);
    assert.equal(selected.offer, first.offer);
  }
});

test("account wording is tied to the offered instruction independently of status", () => {
  for (const [i, pin] of accountOffers.entries()) {
    const fixture = accountRow(463 + i);
    assert.equal(amendmentStage(context, fixture).offer, pin.offer);
    for (const change of [{ printSource: null }, { account: "Similar account" }, { line: 99 },
      { printSource: pin.offer.printSource.replaceAll("rh", "eh") }, { dollars: "$0" }]) {
      const result = amendmentStage(context, fixture, { ...pin, offer: { ...pin.offer, ...change } });
      assert.equal(result.offer, null);
      assert.equal(result.decision, pin.decision);
    }
    const pending = amendmentStage(context, { ...fixture, vote_result: "pending" });
    assert.equal(pending.offer, pin.offer);
    assert.equal(pending.decision, null);
    assert.equal(amendmentStage(ctx, fixture), null);
  }
  assert.equal(amendmentStage(context, accountRow(462)), null);
});
