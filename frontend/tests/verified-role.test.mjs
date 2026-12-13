import assert from "node:assert/strict";
import test from "node:test";
import { roleDecision } from "../lib/verifiedRole.mjs";
import evidence from "../lib/roleEvidence.mjs";

import { context, row, introduction } from "./role-fixtures.mjs";

test("exact floor role is topic independent and carries two distinct official sources", () => {
  for (const issue of ["TEST_A", "TEST_B"]) {
    const { proof } = roleDecision({ ...context, issue }, row);
    assert.equal(proof.key, "118hamdt484");
    assert.equal(proof.role, "sponsor");
    assert.equal(proof.page, "H4835");
    assert.match(proof.presentation, /CREC-2023-09-28-pt2-PgH4826.htm$/);
    assert.match(proof.source, /BILLSTATUS-118hr4665.xml$/);
  }
});

test("other profile, stale response, missing envelope, conflict and wrong source withhold", () => {
  for (const changes of [{ evidenceMemberId: undefined }, { memberBioguideId: undefined },
    { memberBioguideId: "F000477" }, { evidenceBioguideId: "F000477" },
    { legislatorId: "leg_valerie_p_foushee", evidenceMemberId: "leg_valerie_p_foushee" },
    { legislatorId: "leg_valerie_p_foushee", evidenceMemberId: "leg_valerie_p_foushee", memberBioguideId: "F000477" }, { scope: "119" }]) {
    assert.equal(roleDecision({ ...context, ...changes }, row).proof, undefined);
  }
  for (const changes of [
    { stage: "IH" }, { session: 2 }, { chamber: "senate" }, { member_bioguide_id: "F000477" },
    { vote_date: "2023-09-29" }, { question: "On Passage" }, { amendment_id: "118hamdt485" },
    { canonical_action_id: "house:118:1:498" }, { rollcall_number: 498 }, { measure_reference: null },
    { vote_type: "procedural" }, { governed_receipt_control: {} }, { role: "cosponsor" },
    { source_url: "" }, { source_url: row.source_url + "?other" }, { source_url: "javascript:void(0)" },
    { raw_evidence: { ...row, source_url: "https://clerk.house.gov/Votes/2023498" } },
    { governed_receipt_projection: { canonical_action_id: row.canonical_action_id, vote_sources: [] } },
  ]) assert.equal(roleDecision(context, { ...row, ...changes }).proof, undefined);
});

test("only exact IH documents can show introduced roles, never their later votes", () => {
  const ctx = { ...context, scope: "119" };
  for (const [key,role] of [["119hconres38","sponsor"],["119hconres68","cosponsor"]]) {
    const document = introduction(evidence.find((x) => x.key === key));
    assert.equal(roleDecision(ctx, document, "introduction").proof.role, role);
    assert.equal(roleDecision(ctx, document).proof, undefined);
    for (const changes of [{ role: "designee" }, { document_id: "119hconres84ih", measure_id: "119hconres84" },
      { source_sha256: null }, { stage: "EH" }, { date: "2025-01-01" }, { vote_date: document.date },
      { source_url: null }, { member_bioguide_id: "F000477" }]) {
      assert.equal(roleDecision(ctx, { ...document, ...changes }, "introduction").proof, undefined);
    }
  }
});
