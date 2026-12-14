import excerpts from "./passageExcerpts.mjs";
import { isProceduralContextRow } from "./proceduralContext.mjs";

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

// House passage has its own recorded question even when an amendment cites
// the identical bill and date. Do not infer a missing vote link from the pin.
const housePassages = new Map([
  ["house:119:1:83", [83, 1048, "2025-03-27"]],
  ["house:119:1:151", [151, 2483, "2025-06-04"]],
  ["house:119:1:33", [33, 27, "2025-02-06"]],
]);

export function passageVoteSources(row, sources) {
  const pin = housePassages.get(row.canonical_action_id);
  if (!pin || !sources.length) return sources;
  const [roll, bill, day] = pin;
  const html = "https://clerk.house.gov/Votes/2025" + roll;
  const original = "https://clerk.house.gov/evs/2025/roll" + String(roll).padStart(3, "0") + ".xml";
  const allowed = url => url === html || url === original;
  const consistent = item => !item || (
    (item.canonical_action_id == null || item.canonical_action_id === row.canonical_action_id)
    && (item.rollcall_number == null || String(item.rollcall_number) === String(roll))
    && (item.vote_date == null || item.vote_date === day)
    && (item.chamber == null || item.chamber === "house")
    && (item.congress == null || item.congress === 119)
    && (item.session == null || String(item.session) === "1")
    && (item.question == null || item.question === "On Passage")
    && (item.source_url == null || allowed(item.source_url))
    && (item.measure_reference == null || (item.measure_reference.congress === 119
      && item.measure_reference.type === "hr" && item.measure_reference.number === bill)));
  if (![row, row.raw_evidence, row.governed_receipt_projection].every(item =>
    consistent(item) && consistent(item?.vote_context))) return [];
  return sources.filter(source => allowed(source.url));
}

// Only attach a local excerpt to an existing exact official document.
// Never interpret an incoming query or fragment as evidence of a landing.
export function passageExcerpt(row, source, votes) {
  const pin = excerpts.find(p => p.action === row?.canonical_action_id && p.source === source?.url);
  if (!pin || source.readableUrl || !votes?.length) return null;
  // A supplemental floor link added for a later citation isn't a producer text match.
  const supplied = row.governed_receipt_projection?.action_meaning_sources || row.source_basis;
  if (!Array.isArray(supplied)) return null;
  const originals = supplied.filter(s => (s?.url || s?.source_url || s) === pin.source);
  if (!originals.length || [source, ...originals].some(s =>
    [s.stage, s.version, s.bill_version].some(v => v != null && v !== pin.version)
    || (s.canonical_action_id != null && s.canonical_action_id !== pin.action))) return null;
  const inspection = pin.action === "house:118:2:220";
  const [, term, session] = pin.action.split(":");
  const congress = Number(term);
  const year = pin.date.slice(0, 4);
  const html = "https://clerk.house.gov/Votes/" + year + pin.roll;
  const xmlUrl = "https://clerk.house.gov/evs/" + year + "/roll" + String(pin.roll).padStart(3, "0") + ".xml";
  const allowed = url => url === html || (!inspection && url === xmlUrl);
  if (!votes.every(v => allowed(v.url) && (!v.readableUrl || allowed(v.readableUrl)))) return null;
  function matchesPin(item) {
    const ref = item.measure_reference;
    return item.canonical_action_id === pin.action && item.chamber === "house"
      && item.congress === congress && String(item.session) === session && item.rollcall_number === pin.roll
      && item.vote_date === pin.date && item.question === (pin.question ?? "On Passage")
      && ref?.congress === congress && String(ref.type) + ref.number === pin.measure
      && (item.measure_id == null || item.measure_id === congress + pin.measure)
      && [item.bill_version, item.version, item.stage].every(v => v == null || v === pin.version)
      && (!inspection || (item.final_result === "Passed" && allowed(item.source_url)
        && (item.vote_sources == null || (Array.isArray(item.vote_sources) && item.vote_sources.length > 0
          && item.vote_sources.every(v => allowed(v?.url ?? v?.source_url ?? v))))))
      && (item.source_url == null || allowed(item.source_url))
      && item.amendment_id == null && item.amendment_reference == null
      && (item.interpretation_status == null || item.interpretation_status === "interpreted")
      && !isProceduralContextRow(item)
      && [item.final_result, item.vote_result].every(v => v == null || /^passed$/i.test(v));
  }
  for (const item of [row, row.raw_evidence, row.governed_receipt_projection]) {
    if (!item) continue;
    const merged = { ...row, ...item };
    if (!matchesPin(merged) || !matchesPin({ ...merged, ...item.vote_context })) return null;
  }
  if (!pin.events) return pin;
  // Supplemental metadata can withhold a pinned event but never supply a new one.
  const references = [row, row.raw_evidence, row.governed_receipt_projection]
    .flatMap(layer => [layer, layer?.vote_context])
    .flatMap(layer => [layer?.source_basis, layer?.action_meaning_sources])
    .filter(Array.isArray).flat();
  const events = pin.events.filter(event => references.every(ref => {
    if (!ref || typeof ref !== "object") return true;
    if (ref.stage !== event.stage && ref.url !== event.url && ref.source_url !== event.url) return true;
    return (ref.url ?? ref.source_url) === event.url
      && (!ref.source_url || ref.source_url === event.url)
      && (!ref.readableUrl || ref.readableUrl === event.url)
      && (ref.canonical_action_id == null || ref.canonical_action_id === pin.action)
      && ["stage", "date", "through", "facility", "agency"].every(key =>
        !Object.hasOwn(ref, key) || ref[key] === event[key]);
  }));
  return Object.freeze({ ...pin, events: Object.freeze(events) });
}
