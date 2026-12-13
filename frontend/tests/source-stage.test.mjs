import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import test from "node:test";
import { amendmentStage, matchesStagePath } from "../lib/amendmentStage.mjs";
import stages from "../lib/amendmentStages.mjs";
import accountOffers from "../lib/accountOffers.mjs";
import { accountRow, amendment, context } from "./role-fixtures.mjs";

const read = (relative) => readFileSync(new URL(relative, import.meta.url), "utf8");
const hash = (value) => createHash("sha256").update(value).digest("hex");
const scope119 = { ...context, scope: "119" };

test("Health renewal history cannot transfer a later law to the earlier referral", () => {
  // Only the public renewalPins declaration from the unapplied Health checkpoint.
  const pins = JSON.parse(read("./renewal-sources.json"));
  assert.equal(hash("+const renewalPins = " + JSON.stringify(pins) + ";\n"),
    "6c9e6c6961638952feccbbc2abf4f7f7f64b45b819ba86259ddabef31552d468");
  const [referral, passage, law] = pins.map(({ house, version, url, sha256 }, i) => ({
    action: house, version, source: url, sha256,
    stage: ["senate-referral", "senate-passage", "enactment"][i],
  }));
  const later = [passage, law];
  assert.ok(matchesStagePath("senate-referral", [referral], structuredClone([referral])));
  assert.ok(matchesStagePath("enactment", later, structuredClone(later)));
  assert.ok(!matchesStagePath("enactment", [referral], [referral]));
  for (const path of [[law], [law, passage], [referral, law], [passage, law, law],
    [passage, { ...law, sha256: referral.sha256 }], [passage, { ...law, version: "118hr4531eh" }]]) {
    assert.ok(!matchesStagePath("enactment", later, path));
  }
  assert.ok(!matchesStagePath("enactment", [referral, law], [referral, law]));
  assert.ok(!matchesStagePath("recorded", later, later));
});

test("one text, two questions and an expressly modified offer stay distinct", () => {
  const bytes = read("../../checkpoints/record-questions/evidence.json");
  assert.equal(hash(bytes), "cad66aefbe4137b3df9d642ef9cfda6a8d67ddd3ffc49bc5843b919eb0db00e5");
  const evidence = JSON.parse(bytes);
  const step = (action, stage, key) => ({ action, stage, source: evidence[key].url, sha256: evidence[key].sha256 });
  // H.R. 2670. Both recorded questions share the Record item and amendment.
  const question = (n) => [step("2023"+n, "clerk", "clerk"+n), step("2023"+n, "recorded", "end"+n)];
  const first = question(311);
  const second = question(312);
  assert.equal(first[1].source, second[1].source);
  assert.ok(matchesStagePath("recorded", first, structuredClone(first)));
  assert.ok(!matchesStagePath("recorded", first, [first[0], { ...second[1], action: first[0].action }]));
  // H.R. 7567. All three steps share one Record item. The original page
  // instructions were modified by unanimous consent before the recorded vote.
  const path = ["scholten", "change", "modified"].map((key, i) =>
    step("2026150", ["offered", "modification", "modified"][i], key));
  const [offer, change, modified] = path;
  assert.ok(matchesStagePath("modified", path, structuredClone(path)));
  for (const wrong of [[offer, modified], [change, offer, modified], [offer, change, offer],
    [offer, change, step("2026150", "modified", "definition_eh")]]) {
    assert.ok(!matchesStagePath("modified", path, wrong));
  }
});

test("same bill title and identical later words cannot replace the offered passage", () => {
  const pin = stages.find((p) => p.action === "house:119:1:247");
  const row = { ...amendment(247), bill_title: "Fixture title" };
  const later = "https://www.govinfo.gov/content/pkg/BILLS-119hr3838eh/html/BILLS-119hr3838eh.htm";
  const adjacent = stages.find((p) => p.action === "house:119:1:251");
  for (const change of [{ text: adjacent.offer.text }, { source: later }, { stage: "substitute" },
    { stage: "reported" }, { operative_balance: 0 }, { source: null }]) {
    const stage = amendmentStage(scope119, row, { ...pin, offer: { ...pin.offer, ...change } });
    assert.equal(stage.offer, null);
    assert.equal(stage.decision, pin.decision);
  }
  for (const missing of [null, undefined, {}, { action: pin.action }]) {
    assert.equal(amendmentStage(scope119, row, missing), null);
  }
  const { offer, decision, ...identity } = pin;
  assert.equal(amendmentStage(scope119, row, identity), null);
  assert.equal(amendmentStage(scope119, row, { ...identity, decision }).offer, null);
  assert.equal(amendmentStage(scope119, row, { ...identity, offer }).decision, null);
  for (const binding of [{ question: "On Passage" }, { parent: "119hr4553" }, { stage: "EH" },
    { printed: "14" }, { recorded: "2025-09-11" }, { report: "119-254" }, { voteSources: [] }]) {
    assert.equal(amendmentStage(scope119, row, { ...pin, ...binding }), null);
  }
});

test("the reported print identifies an account but cannot establish a balance", () => {
  const { action, offer } = accountOffers[1];
  const print = { action, stage: "reported", source: offer.printSource };
  assert.ok(matchesStagePath("offered", [print, offer], [print, offer]));
  assert.ok(!matchesStagePath("offered", [print, offer], [print]));
  assert.ok(!matchesStagePath("operative-balance", [print, offer], [print, offer]));
  assert.ok(!matchesStagePath("reported", [{ ...print, source: offer.source }], [{ ...print, source: offer.source }]));
});

test("a conflicting governed projection cannot borrow the row's Clerk identity", () => {
  const row = accountRow(464);
  const projection = { canonical_action_id: row.canonical_action_id, vote_sources: [{ url: row.source_url }] };
  const resolve = (change) => amendmentStage(context, {
    ...row, governed_receipt_projection: { ...projection, ...change },
  });
  assert.equal(resolve({}).offer, accountOffers[1].offer);
  for (const change of [{ stage: "substitute" }, { vote_context: { question: "On Passage" } },
    { question: "On Motion to Recommit" }, { source_url: accountRow(465).source_url },
    { rollcall_number: 465 }, { measure_reference: amendment(247).measure_reference }]) {
    assert.equal(resolve(change), null);
  }
});
