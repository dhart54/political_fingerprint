// Exact S. 5 question and stage controls in checkpoints/area-audit/passage.py.
// No date-based version inference or inference about a member.
const action = "house:119:1:23";
const clerk = "https://clerk.house.gov/Votes/202523";
const xml = "https://clerk.house.gov/evs/2025/roll023.xml";
const floor = "https://docs.house.gov/billsthisweek/20250120/s5_es.pdf";
const es = "https://www.govinfo.gov/content/pkg/BILLS-119s5es/html/BILLS-119s5es.htm";
const enrolled = "https://www.govinfo.gov/content/pkg/BILLS-119s5enr/html/BILLS-119s5enr.htm";
const law = "https://www.govinfo.gov/content/pkg/PLAW-119publ1/html/PLAW-119publ1.htm";
const stages = new Map([
  [es, "S. 5 · Senate text before the House"],
  [floor, "S. 5 · House floor copy of the Senate text"],
  [enrolled, "S. 5 · Enrolled after House passage"],
  [law, "Public Law 119-1 · Approved Jan 29, 2025"],
]);

function matches(item) {
  const ref = item.measure_reference;
  return item.canonical_action_id === action && item.chamber === "house" && item.congress === 119
    && ["1", 1].includes(item.session) && item.rollcall_number === 23 && item.vote_date === "2025-01-22"
    && item.question === "On Passage" && ref?.congress === 119 && ref.type === "s" && ref.number === 5
    && item.amendment_reference == null && item.amendment_id == null
    && (item.bill_version == null || item.bill_version === "ES")
    && (item.measure_id == null || item.measure_id === "119s5")
    && [item.final_result, item.vote_result].every(value => value == null || /^passed$/i.test(value))
    && (item.source_url == null || [clerk, xml].includes(item.source_url));
}

export function passageSources(row, sources) {
  if (row.canonical_action_id !== action && !(row.congress === 119 && row.chamber === "house"
      && ["1", 1].includes(row.session) && row.rollcall_number === 23)) return sources;
  const projection = row.governed_receipt_projection;
  const votes = projection?.vote_sources ?? [row.source_url];
  const valid = Array.isArray(votes) && votes.length > 0
    && votes.every(v => [clerk, xml].includes(v?.url ?? v?.source_url ?? v))
    && [row, row.raw_evidence, projection].every(item => !item || (
      matches({ ...row, ...item }) && matches({ ...row, ...item, ...item.vote_context })));
  const bound = [];
  const other = [];
  for (const source of sources) {
    if (stages.has(source.url)) {
      if (valid) bound.push({ ...source, label: stages.get(source.url) });
    } else if (!/BILLS-119(?:s5|hr29)[a-z]+\/|PLAW-119publ1\/|s5_es\.pdf/i.test(source.url)) {
      other.push(source);
    }
  }
  if (!bound.length) return other;
  // A later citation can remain as context. Never create a citation from an empty list.
  const first = bound.filter(s => s.url === es || s.url === floor);
  if (!first.length) first.push({ url: floor, label: stages.get(floor) });
  return [...first, ...bound.filter(s => s.url === enrolled || s.url === law), ...other];
}
