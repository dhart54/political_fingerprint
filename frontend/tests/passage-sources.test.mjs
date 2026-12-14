import { passageExcerpt } from "../lib/passageSources.mjs";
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

const house = read("house-passage.json");
test("the rejected threshold amendment is not the Education passage vote", () => {
  const education = fixture(controls[0]);
  const wrong = house[83].rejected.clerk.url;
  const result = buildPublicReceipt({ ...education, source_url: wrong });
  assert.deepEqual(result.voteSources, []);
  assert.deepEqual(result.actionSources, buildPublicReceipt(education).actionSources);
  assert.equal(result.exactActionMeaning, education.plain_english_summary);
  assert.deepEqual(buildPublicReceipt({ ...education, governed_receipt_projection: {
    vote_sources: [{ url: wrong }, { url: education.source_url }],
  } }).voteSources, [{ label: "Official vote", url: education.source_url }]);
});

test("Clerk passage links remain independent of text and cannot cross questions", () => {
  for (const c of controls.slice(0, 3)) {
    const packet = c.roll === 151 ? JSON.parse(readFileSync(
      new URL("../../checkpoints/stripped/health.json", import.meta.url))) : house[c.roll];
    assert.equal(c.clerk, packet.clerk.url);
    assert.equal(c.text, packet.eh.url);
    const item = fixture(c);
    const votes = patch => buildPublicReceipt({ ...item, ...patch }).voteSources;
    assert.deepEqual(votes({ source_basis: [] }), [{ label: "Official vote", url: c.clerk }]);
    const url = "https://clerk.house.gov/evs/2025/roll" + String(c.roll).padStart(3, "0") + ".xml";
    assert.equal(votes({ source_url: url })[0].readableUrl, c.clerk);
    for (const other of controls.filter(x => x !== c)) {
      assert.deepEqual(votes({ source_url: other.clerk }), []);
      assert.deepEqual(votes({ raw_evidence: other.action }), []);
    }
    for (const patch of [{ source_url: null }, { vote_context: { question: "On Agreeing to the Amendment" } },
      { vote_date: "2025-01-01" }, { rollcall_number: c.roll - 1 },
      { governed_receipt_projection: { vote_sources: [{ url: c.clerk + "?wrong" }] } }]) {
      assert.deepEqual(votes(patch), []);
    }
  }
});

test("local references bind a verified passage independently of URL fragments", async () => {
  const snippets = ["$50,000 or more", "substances causing overdose", "Unless specifically exempted", "shall issue a detainer"];
  for (const [i, c] of controls.entries()) {
    const item = fixture(c);
    const { actionSources, voteSources } = buildPublicReceipt(item);
    const get = (patch, url = c.text) => passageExcerpt({ ...item, ...patch }, { url }, voteSources);
    const bound = passageExcerpt(item, actionSources[0], voteSources);
    assert.ok(bound.paragraphs.join(" ").includes(snippets[i]));
    assert.equal(bound.source, c.text);
    assert.ok(Object.isFrozen(bound.paragraphs));
    assert.equal(passageExcerpt(item, actionSources[0], []), null);
    for (const url of [c.text + "#sec2", c.text + "?section=2", c.text + "#:~:text=Act",
      c.text.replaceAll("eh", "rh").replaceAll("5es", "5enr"), controls[(i + 1) % 4].text]) {
      assert.equal(get({}, url), null);
    }
    for (const patch of [{ interpretation_status: "insufficient_evidence" },
      { raw_evidence: { interpretation_status: "ambiguous" } }, { vote_context: { rollcall_number: 80 } },
      { governed_receipt_control: { status: "noncounting_control" } },
      { source_basis: [{ url: c.text, stage: "ENR" }] }, { source_basis: [] },
      { bill_version: "ENR" }, { measure_reference: controls[(i + 1) % 4].action.measure_reference }]) {
      assert.equal(get(patch), null);
    }
  }
  const pdf = url => passageExcerpt({ ...row, source_basis: [url] }, { url }, [{ url: row.source_url }]);
  assert.equal(passageExcerpt({ ...row, source_basis: [enr] }, { url: floor }, [{ url: row.source_url }]), null);
  assert.equal(pdf(floor + "#page=1"), null);
  assert.equal(pdf(floor + "#page=3"), null);
  assert.equal(pdf(floor + "?page=2"), null);
  assert.equal(pdf(enr), null);
  assert.equal(pdf(later), null);
  assert.deepEqual(pdf(floor).paragraphs, [base.floor.page2.join("\n"), base.floor.page3.join("\n")]);
});

test("Roll 33 qualifications stay with House passage even when another §2 is identical", () => {
  const c = controls[2];
  const item = fixture(c);
  const { actionSources, voteSources } = buildPublicReceipt(item);
  const get = (patch, votes = voteSources) => passageExcerpt({ ...item, ...patch }, actionSources[0], votes);
  const pin = get({ vote_context: { stage:"EH" } });
  assert.equal(pin.action, "house:119:1:33");
  assert.equal(pin.paragraphs.length, 4);
  assert.match(pin.paragraphs[1], /section 201.*other than this schedule/);
  assert.match(pin.paragraphs[2], /may by order publish.*does not negate/);
  assert.match(pin.paragraphs[3], /SEC\. 7\..*enactment of this Act/);
  for (const conflict of [{ stage:"ENR" }, { version:"RH" }, { rollcall_number:32 },
    { question:"On Agreeing to the Amendment" }, { measure_id:"118hr467" }]) {
    for (const patch of [{ vote_context:conflict }, { raw_evidence:conflict },
      { governed_receipt_projection:{ vote_context:conflict } }]) assert.equal(get(patch), null);
  }
  assert.equal(passageExcerpt(item, { ...actionSources[0], version:"ENR" }, voteSources), null);
  assert.equal(get({}, [{ ...voteSources[0], readableUrl: c.clerk.slice(0,-1) + "2" }]), null);
});

test("Roll 151 annual authorization cannot come from the prior bill or the later law", () => {
  const item = fixture(controls[1]);
  const { actionSources, voteSources } = buildPublicReceipt(item);
  const pin = passageExcerpt(item, actionSources[0], voteSources);
  assert.match(pin.paragraphs[1], /392A\(e\).*\$505,579,000 for each of fiscal years 2026 through 2030/);
  const evidence = read("renewal.json");
  assert.equal(pin.paragraphs[1], evidence.later.authorization);
  for (const {url} of [evidence.earlier, evidence.print, evidence.law]) {
    const replaced = { ...item, source_basis:[url] };
    assert.equal(passageExcerpt(replaced, {url}, voteSources), null);
    assert.equal(passageExcerpt(replaced, actionSources[0], voteSources), null);
  }
  assert.equal(passageExcerpt(item, actionSources[0], [{url:evidence.clerk.url}]), null);
});

test("oversight inspection evidence requires exact amended suspension and its House text", async () => {
  const { inspectionRow } = await import("./role-fixtures.mjs");
  function excerpt(patch) {
    const row = {...inspectionRow, ...patch};
    const { actionSources, voteSources } = buildPublicReceipt(row);
    return passageExcerpt(row, actionSources[0], voteSources);
  }
  const bound = excerpt({});
  assert.equal(bound.roll, 220);
  assert.match(bound.report, /26-055\.pdf$/);
  assert.match(bound.release, /penitentiary-canaan$/);
  for (const bad of [{question:"On Passage"}, {session:1}, {source_url:null}, {final_result:"Failed"},
    {source_url:"https://clerk.house.gov/Votes/2025220"}, {vote_context:{stage:"ENR"}},
    {raw_evidence:{measure_id:"119hr3019"}}, {source_basis:[bound.law]}, {source_basis:[bound.report]},
    {source_basis:[controls[2].text]}, {interpretation_status:"ambiguous"}]) assert.equal(excerpt(bad), null);
});

test("only a corroborated later event survives an agency, stage, date or source conflict", async () => {
  const { inspectionRow } = await import("./role-fixtures.mjs");
  const get = (item, ref) => {
    const { actionSources, voteSources } = buildPublicReceipt(item);
    const row = ref ? {...item, raw_evidence:{vote_context:{source_basis:[ref]}}} : item;
    return passageExcerpt(row, actionSources[0], voteSources);
  };
  const justice = get(inspectionRow);
  const [law, visit, release] = justice.events;
  assert.deepEqual(justice.events.map(e => [e.stage, e.date, e.through]), [
    ["enactment","2024-07-25",undefined], ["visit","2025-06-02","2025-06-05"],
    ["release","2026-05-21",undefined]]);
  assert.ok(justice.events.every(Object.isFrozen));
  for (const [target, patch] of [[visit,{agency:"BOP"}], [visit,{facility:"Berlin"}],
    [visit,{through:release.date}], [release,{date:"2025-05-21"}],
    [release,{canonical_action_id:"house:118:2:221"}], [release,{stage:"completion"}],
    [law,{date:justice.date}], [law,{url:justice.source}]]) {
    const partial = get(inspectionRow, {...target, ...patch});
    assert.deepEqual(partial.events, justice.events.filter(event => event !== target));
    assert.deepEqual(partial.paragraphs, justice.paragraphs);
  }
  const item = fixture(controls[1]);
  const health = get(item);
  assert.deepEqual(health.events.map(e => [e.stage,e.date]), [["enactment","2025-12-01"]]);
  assert.equal(health.events[0].url, read("renewal.json").law.url);
  const conflict = get(item, law);
  assert.deepEqual(conflict.events, []);
  assert.equal(conflict.authorization, health.authorization);
  assert.deepEqual(get(item, visit).events, health.events);
});
