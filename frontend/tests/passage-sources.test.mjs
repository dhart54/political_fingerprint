import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { buildPublicReceipt } from "../lib/publicReceipt.mjs";
import { controls, pins, project } from "./area-controls.mjs";

const read = name => JSON.parse(readFileSync(new URL("../../checkpoints/area-audit/" + name, import.meta.url)));
const base = read("s5.json");
const proof = read("s5-passage.json");
const owner = { id: "fixture", token: "A" };
const fixture = c => project(owner, c, pins(owner, c));
const row = fixture(controls[3]);
const enr = proof.enrolled.url;
const later = proof.law.url;
const floor = base.floor.url;
const receipt = patch => buildPublicReceipt({ ...row, source_basis: [enr], ...patch });

test("floor question precedes later documents and preserves copy", () => {
  const result = receipt({ source_basis: [later, enr, enr] });
  assert.deepEqual(result.actionSources.map(s => s.url), [floor, later, enr]);
  assert.match(result.actionSources[0].label, /House floor copy/);
  assert.match(result.actionSources[1].label, /Public Law/);
  assert.match(result.actionSources[2].label, /Enrolled after House passage/);
  assert.equal(result.exactActionMeaning, row.plain_english_summary);
  assert.deepEqual(result.voteSources, [{ label: "Official vote", url: base.clerk.url }]);
  const governed_receipt_projection = { canonical_action_id: row.canonical_action_id,
    vote_sources: [{ url: row.source_url }], action_meaning_sources: [{ url: enr }, { url: base.senate.url }] };
  assert.deepEqual(receipt({ governed_receipt_projection }).actionSources.map(s => s.url), [base.senate.url, enr]);
  governed_receipt_projection.vote_sources = [];
  assert.deepEqual(receipt({ governed_receipt_projection }).actionSources, []);
});

test("no floor promotion on missing, conflicting or same-title evidence", () => {
  for (const patch of [{ source_basis: [] }, { source_basis: [base.control.url] },
    { source_basis: [enr + "?wrong"] }, { vote_date: "2025-01-29" }, { rollcall_number: 22 },
    { source_url: undefined }, { bill_version: "ENR" }, { amendment_id: "other" },
    { question: "On Motion to Commit" }, { final_result: "Failed" },
    { measure_reference: { congress: 119, type: "hr", number: 29 } },
    { vote_context: { source_url: controls[1].clerk } }, { raw_evidence: { rollcall_number: 22 } }]) {
    assert.deepEqual(receipt(patch).actionSources, []);
  }
});

test("other area controls retain their own exact links and labels", () => {
  for (const c of controls.slice(0, 3)) {
    assert.deepEqual(buildPublicReceipt(fixture(c)).actionSources, [{ label: "Bill or amendment text", url: c.text }]);
  }
});
