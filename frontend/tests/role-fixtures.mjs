// Layout fixtures only. No member positions or topic assignments from actual records.
export const context = { legislatorId: "leg_thomas_massie", evidenceMemberId: "leg_thomas_massie", memberBioguideId: "M001184", scope: "118", issue: "TEST_A" };
export const row = {
  canonical_action_id: "house:118:1:497", chamber: "house", session: 1,
  congress: 118, rollcall_number: 497, vote_date: "2023-09-28",
  question: "On Agreeing to the Amendment", measure_reference: { congress: 118, type: "hr", number: 4665 },
  source_url: "https://clerk.house.gov/evs/2023/roll497.xml",
};

export function introduction(p) {
  return { member_bioguide_id: p.member, document_id: p.action, date: p.date, stage: "IH",
    measure_id: p.key, source_url: p.source, source_sha256: p.sha256 };
}

export function amendment(roll) {
  return { ...row, canonical_action_id: "house:119:1:" + roll, congress: 119,
    rollcall_number: roll, vote_date: roll < 240 ? "2025-09-03" : "2025-09-10",
    measure_reference: { congress: 119, type: "hr", number: roll < 240 ? 4553 : 3838 },
    source_url: "https://clerk.house.gov/Votes/2025" + roll, action_label: "Fixture " + roll };
}

export function accountRow(roll) {
  return { ...row, canonical_action_id: "house:118:1:" + roll, rollcall_number: roll,
    action_label: "Account fixture " + roll, source_url: "https://clerk.house.gov/Votes/2023" + roll };
}

// Mark-free question fixtures. No claim that a profile has a reviewed row.
export function ruleRow(roll) {
  const [congress, session, number, day] = {
    293: [118, 1, 582, "2023-07-12"],
    188: [119, 1, 566, "2025-07-02"],
    40: [119, 2, 1014, "2026-01-22"],
    123: [119, 2, 1175, "2026-04-17"],
  }[roll];
  return {
    canonical_action_id: ["house", congress, session, roll].join(":"),
    chamber: "house", congress, session, rollcall_number: roll, vote_date: day,
    measure_reference: { congress, type: "hres", number }, vote_type: "rule",
    question: "On Agreeing to the Amendment", action_label: "Rule fixture " + roll,
    plain_english_summary: "Original explanation of the amendment.",
    source_url: "https://clerk.house.gov/Votes/" + day.slice(0, 4) + roll,
    final_result: roll === 123 ? "Failed" : "Agreed to",
  };
}

export function packageRow(roll) {
  const [congress, number, day] = {
    297: [118, 2670, "2023-07-13"],
    361: [118, 3935, "2023-07-20"],
    180: [119, 3944, "2025-06-25"],
  }[roll];
  return {
    canonical_action_id: "house:" + congress + ":1:" + roll,
    chamber: "house", congress, session: 1, rollcall_number: roll, vote_date: day,
    measure_reference: { congress, type: "hr", number }, vote_type: "amendment",
    question: "On Agreeing to the Amendment", action_label: "Package fixture " + roll,
    plain_english_summary: "Original package explanation.",
    source_url: "https://clerk.house.gov/Votes/" + day.slice(0, 4) + roll,
    final_result: "Agreed to",
  };
}

export function partRow(roll) {
  const [number, day, session] = {
    75: [21, "2023-01-27", 1],
    259: [277, "2023-06-14", 1],
    260: [277, "2023-06-14", 1],
    341: [3935, "2023-07-19", 1],
    287: [3564, "2023-06-23", 1],
    575: [4821, "2023-11-02", 1],
    144: [8038, "2024-04-20", 2],
  }[roll];
  return {
    canonical_action_id: "house:118:" + session + ":" + roll,
    chamber: "house", congress: 118, session, rollcall_number: roll, vote_date: day,
    measure_reference: { congress: 118, type: "hr", number }, vote_type: "amendment",
    question: "On Agreeing to the Amendment", action_label: "Part fixture " + roll,
    plain_english_summary: "Original part fixture.",
    source_url: "https://clerk.house.gov/Votes/" + day.slice(0, 4) + roll,
    final_result: [75, 259, 260, 287].includes(roll) ? "Failed" : "Agreed to",
  };
}

export const inspectionRow = {
  canonical_action_id: "house:118:2:220", chamber: "house", congress: 118, session: 2,
  rollcall_number: 220, vote_date: "2024-05-21", measure_reference: {congress:118, type:"hr", number:3019},
  question: "On Motion to Suspend the Rules and Pass, as Amended", final_result:"Passed",
  action_label:"Federal Prison Oversight Act", source_url:"https://clerk.house.gov/Votes/2024220",
  source_basis:["https://www.govinfo.gov/content/pkg/BILLS-118hr3019eh/html/BILLS-118hr3019eh.htm"],
};
