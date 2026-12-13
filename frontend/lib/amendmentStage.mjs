import accountOffers from "./accountOffers.mjs";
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

export function amendmentStage(context, row, available) {
  if (!row || isProceduralContextRow(row)) return null;
  const action = canonicalActionId(row);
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
