import roll487, { replacement } from "./roll487Offer.mjs";
import partA from "./partAOffer.mjs";
import overnight from "./overnightOffers.mjs";
import changes from "./offerChanges.mjs";
import reportParts from "./reportParts.mjs";
import printedOffers from "./printedOffers.mjs";
import individual from "./individualOffers.mjs";
import packages from "./enBloc.mjs";
import accountOffers from "./accountOffers.mjs";
import bridges from "./ruleBridges.mjs";
import stages from "./amendmentStages.mjs";
import { canonicalActionId } from "./frontendPassA.mjs";
import { floorConflict } from "./verifiedRole.mjs";
import { isProceduralContextRow } from "./proceduralContext.mjs";

// Compare only to independently reviewed pins. Sequence and field presence are
// significant, including two edits whose arithmetic happens to cancel.
function sameEvidence(pin, supplied) {
  if (pin === null || typeof pin !== "object") return pin === supplied;
  if (!supplied || typeof supplied !== "object" || Array.isArray(pin) !== Array.isArray(supplied)) return false;
  if (Array.isArray(pin) && supplied.length !== pin.length) return false;
  const keys = Object.keys(pin);
  return keys.length === Object.keys(supplied).length && keys.every((key) =>
    Object.hasOwn(supplied, key) && sameEvidence(pin[key], supplied[key]));
}

// Source formats admitted by the reviewed receipts. The prefix is only a
// type check. The entire URL and passage must still equal the pinned step.
const gov = "https://www.govinfo.gov/content/pkg/";
const record = gov + "CREC-";
const status = "https://www.govinfo.gov/bulkdata/BILLSTATUS/";
const formats = new Map([
  ["reported", /^https:\/\/www\.govinfo\.gov\/content\/pkg\/BILLS-\d+hr\d+rh\//],
  ["reported-rule", /^https:\/\/www\.govinfo\.gov\/content\/pkg\/BILLS-\d+hres\d+rh\//],
  ["adopted-rule", /^https:\/\/www\.govinfo\.gov\/content\/pkg\/BILLS-\d+hres\d+eh\//],
  ["rule-digest", record],
  ["offered", record], ["modification", record], ["modified", record],
  ["recorded", record], ["clerk", "https://clerk.house.gov/Votes/"],
  ["senate-referral", status], ["senate-passage", status], ["enactment", gov + "PLAW-"],
]);

// Ordered requirements come from an independent pin, never from candidate
// timestamps. No registered claim for an operative balance or legal effect.
export function matchesStagePath(claim, expected, supplied) {
  if (!Array.isArray(expected) || !expected.length || expected.at(-1)?.stage !== claim) return false;
  for (const step of expected) {
    const format = formats.get(step?.stage);
    if (!format || !step.action || step.action !== expected[0].action || typeof step.source !== "string"
        || !(typeof format === "string" ? step.source.startsWith(format) : format.test(step.source))) return false;
  }
  return sameEvidence(expected, supplied);
}

function identity(packet) {
  return Object.fromEntries(Object.entries(packet).filter(([key]) => key !== "offer" && key !== "decision"));
}

function fieldPath(field) {
  const path = [];
  for (const source of [field?.printSource, field?.offsetSource]) {
    if (source != null) path.push({ stage: "reported", action: field.action, source });
  }
  path.push(field);
  return path;
}

function matchesField(pin, packet, key, claim) {
  const field = pin[key];
  return field?.action === pin.action && field.page && Object.hasOwn(packet, key)
    && matchesStagePath(claim, fieldPath(field), fieldPath(packet[key]));
}

// The amendment and resolution have different action IDs. Validate each ordered
// path on its own, then the exact pair. Adjacency is never a join criterion.
function ruleDetail(context, row, pin, packet) {
  if (floorConflict(context, row, pin) || !sameEvidence(pin, packet)) return null;
  const amendment = pin.amendment.at(-1);
  const resolution = pin.resolution[1];
  const adopted = resolution.result === "Passed";
  if (amendment.action !== pin.action || resolution.action === pin.action
      || !matchesStagePath("clerk", pin.amendment, packet.amendment)
      || !matchesStagePath(adopted ? "adopted-rule" : "rule-digest", pin.resolution, packet.resolution)) {
    return null;
  }
  // A supplied overlay cannot silently borrow the bundled path after a failed
  // lookup. Only the extra detail is withheld. Leave the original copy alone.
  const sources = new Set([...pin.amendment, ...pin.resolution].map(step => step.source));
  for (const item of [row, row.raw_evidence, row.governed_receipt_projection]) {
    if (!item) continue;
    if (Object.hasOwn(item, "rule_bridge") && !sameEvidence(pin, item.rule_bridge)) return null;
    if (item.vote_sources != null && (!Array.isArray(item.vote_sources) || !item.vote_sources.length
        || !item.vote_sources.every(source => pin.voteSources.includes(source?.url ?? source)))) return null;
    for (const value of [item.vote_context?.final_result, item.final_result, item.vote_result]) {
      if (value != null && String(value).toLowerCase().replaceAll("_", " ") !== amendment.result.toLowerCase()) {
        return null;
      }
    }
    for (const list of [item.action_meaning_sources, item.source_basis]) {
      if (list != null && (!Array.isArray(list) || !list.length
          || !list.every(source => sources.has(source?.url ?? source)))) return null;
    }
  }
  return { rule: pin };
}

// Only the complete package owns a decision. A separate House proceeding
// cannot fill a missing committee step or inherit the committee source.
function packageDetail(context, row, pin, packet) {
  if (floorConflict(context, row, pin)) return null;
  const { later, ...decision } = pin;
  let showLater = true;
  function matchesPackage(value) {
    if (!value || typeof value !== "object" || Array.isArray(value)) return false;
    const { later: supplied, ...core } = value;
    if (!sameEvidence(later, supplied)) showLater = false;
    return sameEvidence(decision, core);
  }
  if (!matchesPackage(packet)) return null;
  const sources = new Set([pin.designation, pin.record, pin.report, pin.rule, pin.decision]);
  for (const item of [row, row.raw_evidence, row.governed_receipt_projection]) {
    if (!item) continue;
    if (Object.hasOwn(item, "en_bloc") && !matchesPackage(item.en_bloc)) return null;
    if ([item.package_number, item.vote_context?.package_number].some(
      number => number != null && number !== pin.package)) return null;
    if (item.component_number != null || item.component_id != null || item.rule_bridge != null
        || (item.component_numbers != null && !sameEvidence(pin.componentNumbers, item.component_numbers))) return null;
    if ([item.vote_context?.final_result, item.final_result, item.vote_result].some(
      value => value != null && String(value).toLowerCase().replaceAll("_", " ") !== "agreed to")) return null;
    for (const [list, allowed] of [[item.vote_sources, new Set(pin.voteSources)],
      [item.action_meaning_sources, sources], [item.source_basis, sources]]) {
      if (list != null && (!Array.isArray(list) || !list.length
          || !list.every(source => allowed.has(source?.url ?? source)))) return null;
    }
  }
  return { enBloc: decision, later: showLater ? later : null };
}

// Descriptors and Clerk order are distinct. Do not borrow a package,
// another floor action or a report summary for these individual questions.
function individualDetail(context, row, pin, packet) {
  if (floorConflict(context, row, pin) || !sameEvidence(pin, packet)) return null;
  const sources = [pin.authority, pin.printing, pin.offer?.source, pin.offer?.reference?.source,
    pin.decision.source, pin.decision.resultSource].filter(Boolean);
  const outcomes = pin.decision.result === "agreed to" ? ["agreed to"] : ["failed", "rejected"];
  for (const item of [row, row.raw_evidence, row.governed_receipt_projection]) {
    if (!item) continue;
    // A matching outer roll cannot repair a different question inside the receipt.
    const vote = item.vote_context;
    const [, congress, session] = pin.action.split(":");
    if ((pin === partA || pin === roll487) && [item, vote].some(d => d && (
      d.amendment_id != null || d.amendment_reference != null || d.document_id != null ||
      (d.measure_id != null && d.measure_id !== pin.parent)
      || (d.measure_reference != null && (d.measure_reference.congress !== Number(congress)
        || d.measure_reference.type !== "hr" || String(d.measure_reference.number) !== pin.parent.slice(5)))
      || (d.stage != null && d.stage !== pin.stage)
      || (d.bill_version != null && (pin !== roll487 || d.bill_version !== replacement.version))
      || (d.base_source != null && (pin !== roll487 || d.base_source !== replacement.source))
      || (d.question != null && d.question !== pin.question)
      || (d.congress != null && d.congress !== Number(congress))
      || (d.session != null && String(d.session) !== session)
    ))) return null;
    if (vote != null && (typeof vote !== "object" || Array.isArray(vote)
        || (vote.canonical_action_id != null && vote.canonical_action_id !== pin.action)
        || (vote.rollcall_number != null && vote.rollcall_number !== row.rollcall_number)
        || (vote.vote_date != null && vote.vote_date !== pin.recorded)
        || (vote.source_url != null && !pin.voteSources.includes(vote.source_url))
        || (vote.report != null && vote.report !== pin.report)
        || (vote.printed != null && String(vote.printed) !== pin.printed))) return null;
    if ([item, vote].some(detail => detail && (
      (detail.offer_date != null && detail.offer_date !== pin.offer?.date)
      || (detail.offer_source != null && detail.offer_source !== pin.offer?.source)))) return null;
    if (item.en_bloc != null || item.package_number != null || item.vote_context?.package_number != null
        || item.component_number != null || item.component_id != null || item.component_numbers != null
        || item.rule_bridge != null || (item.report != null && item.report !== pin.report)
        || [item.part, item.report_part, item.vote_context?.part, item.vote_context?.report_part].some(
          value => value != null && value !== pin.part)
        || (pin.clerkOrder != null && [item.clerk_order, item.vote_context?.clerk_order].some(
          value => value != null && String(value) !== pin.clerkOrder))
        || (item.printed != null && String(item.printed) !== pin.printed)
        || (Object.hasOwn(item, "individual_offer") && !sameEvidence(pin, item.individual_offer))) return null;
    for (const [list, allowed] of [[item.vote_sources, pin.voteSources],
      [item.action_meaning_sources, sources], [item.source_basis, sources]]) {
      if (list != null && (!Array.isArray(list) || !list.length
          || !list.every(source => allowed.includes(source?.url ?? source)))) return null;
    }
    if ([item.vote_context?.final_result, item.final_result, item.vote_result].some(
      result => result != null && !outcomes.includes(String(result).toLowerCase().replaceAll("_", " ")))) return null;
  }
  return pin;
}

export function amendmentStage(context, row, available) {
  if (!row) return null;
  const action = canonicalActionId(row);
  const group = packages.find(entry => entry.action === action);
  if (group) return packageDetail(context, row, group, arguments.length === 2 ? group : available);
  const bridge = bridges.find(entry => entry.action === action);
  if (bridge) return ruleDetail(context, row, bridge, arguments.length === 2 ? bridge : available);
  if (isProceduralContextRow(row)) return null;
  const single = individual.find(entry => entry.action === action)
    || printedOffers.find(entry => entry.action === action)
    || (action === partA.action && partA)
    || (action === roll487.action && roll487)
    || overnight.find(entry => entry.action === action)
    || reportParts.find(entry => entry.action === action);
  if (single) return individualDetail(context, row, single, arguments.length === 2 ? single : available);
  const pin = stages.find((entry) => entry.action === action)
    || accountOffers.find((entry) => entry.action === action);
  if (!pin || floorConflict(context, row, pin)) return null;
  // The native two-argument call uses the bundled projection. An explicit
  // failed lookup (even undefined) must never silently refill a producer gap.
  const packet = arguments.length === 2 ? pin : available;
  if (!packet || !sameEvidence(identity(pin), identity(packet))) return null;
  const offer = matchesField(pin, packet, "offer", "offered")
    && pin.offer.date <= pin.recorded && pin.offer.text
    ? pin.offer : null;
  const consistent = [row, row.raw_evidence, row.governed_receipt_projection].every((item) =>
    [item?.vote_context?.final_result, item?.final_result, item?.vote_result].every((value) =>
      value == null || String(value).toLowerCase().replaceAll("_", " ") === pin.decision?.result));
  const decision = consistent && matchesField(pin, packet, "decision", "recorded")
    && ["agreed to", "rejected"].includes(pin.decision.result)
    ? pin.decision : null;
  if (!offer && !decision) return null;
  const { printed, report, part, recorded } = pin;
  return { printed, report, part, recorded, offer, decision };
}

// Require the same independent question and offered text as the ordinary receipt.
// Invalid change evidence suppresses only this comparison.
export function offerChange(context, row, available) {
  if (!row) return null;
  const action = canonicalActionId(row);
  const pin = action === replacement.action ? replacement : changes.find(entry => entry.action === action);
  if (!pin || (arguments.length > 2 && !sameEvidence(pin, available))) return null;
  const stage = amendmentStage(context, row);
  if (!stage || stage.parent !== pin.parent || stage.recorded !== pin.at
      || stage.scope !== "individual-amendment" || pin.stage !== "before-offer"
      || !sameEvidence(pin.offer, stage.offer) || !sameEvidence(pin.decision, stage.decision)
      || !pin.wording || !pin.chronology || !pin.source || !pin.stageSource || !pin.preceding) return null;
  const outcomes = stage.decision.result === "rejected" ? ["failed", "rejected"] : ["agreed to"];
  const layers = [row, row.raw_evidence, row.governed_receipt_projection];
  for (const item of layers.flatMap(layer => [layer, layer?.vote_context])) {
    if (!item) continue;
    const ref = item.measure_reference;
    if ((item.measure_id != null && item.measure_id !== pin.parent)
        || (ref != null && (ref.congress !== row.congress || ref.type !== "hr"
          || String(ref.number) !== pin.parent.slice(5)))
        || (item.stage != null && item.stage !== stage.stage)
        || (item.question != null && item.question !== stage.question)
        || (item.congress != null && item.congress !== row.congress)
        || (item.session != null && String(item.session) !== String(row.session))
        || (item.vote_result != null && !outcomes.includes(String(item.vote_result).toLowerCase().replaceAll("_", " ")))
        || (Object.hasOwn(item, "offer_change") && !sameEvidence(pin, item.offer_change))
        || (Object.hasOwn(item, "bill_version") && item.bill_version !== pin.version)
        || (Object.hasOwn(item, "base_source") && item.base_source !== pin.source)) return null;
  }
  return pin;
}
