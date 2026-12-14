import test from "node:test";
import assert from "node:assert/strict";
import { selectAction } from "./action_receipt.mjs";

// Public legislative metadata and bounded clause summaries. No network required.
const ih = {
  issue: "HEALTH_SOCIAL", measure: "119hr10088", edition: "IH",
  action: "119hr10088ih", date: "2026-08-13",
  participant: { bioguide: "F000477", role: "introduced", referral: "House Energy and Commerce" },
  collective: null,
  subject: "single-use medical devices",
  proposal: "HHS through FDA would study safe and effective reprocessing, including liability evaluation.",
  report: { sender: "HHS", recipient: "Congress", trigger: "enactment", withinYears: 1, section: "1(h)" },
  source: "https://www.govinfo.gov/content/pkg/BILLS-119hr10088ih/html/BILLS-119hr10088ih.htm",
  sections: ["1(a)", "1(b)", "1(c)", "1(d)(5)", "1(h)"],
  limit: "Study only. No device approval or change in liability established."
};
const eh = {
  issue: "JUSTICE_PUBLIC_SAFETY", measure: "119hr6260", edition: "EH",
  action: "house:119:2:169", date: "2026-05-14", participant: null,
  collective: { question: "On Passage", result: "Passed", source: "https://clerk.house.gov/Votes/2026169" },
  subject: "posting monetary bail, criminal bail bonds and federal immigration bail bonds",
  proposal: "Would expressly include those activities in 18 USC 1033(f)(1)(A).",
  report: null,
  source: "https://www.govinfo.gov/content/pkg/BILLS-119hr6260eh/html/BILLS-119hr6260eh.htm",
  sections: ["2"],
  limit: "Definition only. No general prohibition, enactment or enforcement established."
};
const raw = row => JSON.stringify(row);
const request = ({ issue, measure, action, edition, participant }) =>
  ({ issue, measure, action, edition, participantId: participant?.bioguide ?? null });

test("two reviewed public records, separate actors and stages", () => {
  for (const row of [ih, eh]) {
    const result = selectAction(request(row), raw(row));
    assert.deepEqual(result, { state: "admitted", record: row });
  }
});

test("unavailable, duplicated or changed sources emit no evidence", () => {
  for (const data of [null, "", "{}", raw([ih, ih]), raw(eh),
    raw(ih).replace("{", '{"report":null,'), raw({ ...ih, report: null }),
    raw({ ...ih, report: { ...ih.report, recipient: undefined } }),
    ...["FDA", ih.participant.referral].map(recipient => raw({ ...ih, report: { ...ih.report, recipient } })),
    raw({ ...ih, report: { ...ih.report, trigger: "referral" } }),
    raw({ ...ih, report: { ...ih.report, withinYears: 2 } }),
    raw({ ...ih, participant: { ...ih.participant, role: "cosponsor" } }),
    raw({ ...ih, proposal: "Device approval" }), raw({ ...ih, source: eh.source }),
    raw({ ...ih, sections: ["1(a)"] }), raw({ ...ih, extra: true })]) {
    assert.equal(selectAction(request(ih), data).record, null);
  }
  for (const patch of [{ report: ih.report }, { participant: ih.participant },
    { date: ih.date }, { collective: { ...eh.collective, result: "Enacted" } },
    { collective: { ...eh.collective, source: "https://clerk.house.gov/Votes/2026170" } }]) {
    assert.equal(selectAction(request(eh), raw({ ...eh, ...patch })).record, null);
  }
});

test("deny wrong scope even for intact bytes", () => {
  for (const patch of [{ issue: eh.issue }, { issue: "__proto__" }, { measure: "118hr10088" },
    { edition: "EH" }, { action: eh.action }, { participantId: "unknown" }, { participantId: null }]) {
    assert.equal(selectAction({ ...request(ih), ...patch }, raw(ih)).record, null);
  }
  assert.equal(selectAction({ ...request(eh), participantId: "F000477" }, raw(eh)).record, null);
  assert.equal(selectAction(null, raw(eh)).record, null);
});
