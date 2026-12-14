import { createHash } from "node:crypto";

// Closed public summaries, not hashes of upstream documents. Only the exact
// compact JSON strings in the sibling test are admitted. Review any new pin
// independently. The caller supplies the expected identity from a separate
// selection, never by copying fields from the untrusted evidence.
const pins = new Map([
  ["119hr10088ih", "9e76fff1bcf6e7cdaad2d410538a1d10f92179666cab3cc9194660dc6da2703c"],
  ["house:119:2:169", "9cfa177c760d942dae44cd55253a57915a79f9b76f9a50f10c6cb2a938257dac"]
]);
const held = reason => ({ state: "held", reason, record: null });

function validRole(r) {
  if (r.edition === "IH") {
    const report = r.report;
    return r.collective === null && r.participant?.role === "introduced" &&
      report?.sender === "HHS" && report.recipient === "Congress" &&
      report.trigger === "enactment" && report.withinYears === 1 &&
      report.section === "1(h)" && r.sections.includes(report.section);
  }
  return r.edition === "EH" && r.participant === null && r.report === null &&
    r.collective?.question === "On Passage" && r.collective.result === "Passed";
}

export function selectAction(expected, raw) {
  if (!pins.has(expected?.action)) return held("unknown-action");
  if (typeof raw !== "string" || !raw) return held("source-unavailable");
  // Check before parsing so duplicate keys and silently overwritten values fail.
  const hash = createHash("sha256").update(raw, "utf8").digest("hex");
  if (hash !== pins.get(expected.action)) return held("source-mismatch");
  const row = JSON.parse(raw);
  if (["issue", "measure", "action", "edition"].some(k => expected[k] !== row[k]) ||
      expected.participantId !== (row.participant?.bioguide ?? null)) {
    return held("scope-mismatch");
  }
  if (!validRole(row)) return held("role-or-report-mismatch");
  return { state: "admitted", record: row };
}
