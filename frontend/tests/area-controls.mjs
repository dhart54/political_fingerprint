// Synthetic profile associations only. No reviewed register, ballot or role.
// Source controls: checkpoints/{area-audit/{s5.json,area_audit.py},stripped/health.json}
// and https://repcloakroom.house.gov/floor/thursday-march-27th-2025/ (roll 83).
import { isDeepStrictEqual } from "node:util";

const controls = [
  ["EDUCATION_WORKFORCE", "Education", 83, "03-27", "hr", 1048, "eh",
    "House text §2 would revise how colleges report foreign gifts and contracts.",
    "Passage alone does not show whether a college filed a disclosure."],
  ["HEALTH_SOCIAL", "Health", 151, "06-04", "hr", 2483, "eh",
    "House text §103(a)(1)(B) would replace “opioids” with “substances causing overdose” in one prevention provision.",
    "Passage alone does not show whether services were delivered."],
  ["JUSTICE_PUBLIC_SAFETY", "Justice", 33, "02-06", "hr", 27, "eh",
    "House text §2 would place fentanyl-related substances in Schedule I.",
    "House passage alone did not enact the bill."],
  ["IMMIGRATION_BORDER", "Immigration", 23, "01-22", "s", 5, "es",
    "Senate text §2 would require a detainer for people meeting listed inadmissibility and offense conditions, including certain arrests.",
    "The House result does not establish any individual detention."],
].map(([domain, label, roll, day, type, number, version, change, caveat]) => {
  const stage = "BILLS-119" + type + number + version;
  return { domain, label, roll, change, caveat, stage,
    text: "https://www.govinfo.gov/content/pkg/" + stage + "/html/" + stage + ".htm",
    clerk: "https://clerk.house.gov/Votes/2025" + roll,
    action: { canonical_action_id: "house:119:1:" + roll, chamber: "house", session: 1,
      congress: 119, rollcall_number: roll, vote_date: "2025-" + day, question: "On Passage",
      measure_reference: { congress: 119, type, number } } };
});

// Test producer only. Match each field against its own source and identity.
// A failed text join leaves the independent House outcome available and vice versa.
function pins(p, c) {
  const key = { owner: p.id, domain: c.domain, action: c.action };
  return {
    proposal: { ...key, stage: c.stage, url: c.text, value: c.change },
    result: { ...key, stage: "House passage", url: c.clerk, value: "Passed" },
    limit: { ...key, stage: "House passage", url: c.clerk, value: c.caveat },
  };
}
function project(p, c, input) {
  const expected = pins(p, c);
  const valid = (key) => isDeepStrictEqual(expected[key], input[key]);
  return { ...c.action, action_label: "Fixture " + p.token + " " + c.label,
    ...(valid("proposal") ? { plain_english_summary: c.change,
      source_basis: [{ label: "Bill or amendment text", url: c.text }] }
      : { interpretation_status: "insufficient_evidence" }),
    ...(valid("result") ? { final_result: "Passed", source_url: c.clerk } : {}),
    ...(valid("limit") ? { uncertainty_note: c.caveat } : {}),
  };
}

export { controls, pins, project };
