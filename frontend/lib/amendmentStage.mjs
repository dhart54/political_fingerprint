import accountOffers from "./accountOffers.mjs";
import stages from "./amendmentStages.mjs";
import { canonicalActionId } from "./frontendPassA.mjs";
import { floorConflict } from "./verifiedRole.mjs";
import { isProceduralContextRow } from "./proceduralContext.mjs";

// Partial evidence can only narrow the pinned fields. Never render supplied copy or URLs.
function matches(field, pin, action) {
  return Boolean(pin?.source && pin.action === action && pin.page && field &&
    Object.keys(pin).every((key) => field[key] === pin[key]));
}

export function amendmentStage(context, row, available) {
  if (!row || isProceduralContextRow(row)) return null;
  const action = canonicalActionId(row);
  const pin = stages.find((entry) => entry.action === action)
    || accountOffers.find((entry) => entry.action === action);
  if (!pin || floorConflict(context, row, pin)) return null;
  const packet = available === undefined ? pin : available;
  if (packet?.action !== action) return null;
  const offer = matches(packet.offer, pin.offer, action) && pin.offer.stage === "offered" && pin.offer.text
    ? pin.offer : null;
  const consistent = [row, row.raw_evidence, row.governed_receipt_projection].every((item) =>
    [item?.vote_context?.final_result, item?.final_result, item?.vote_result].every((value) =>
      value == null || String(value).toLowerCase().replaceAll("_", " ") === pin.decision?.result));
  const decision = consistent && matches(packet.decision, pin.decision, action)
    && pin.decision.stage === "recorded" && ["agreed to", "rejected"].includes(pin.decision.result)
    ? pin.decision : null;
  if (!offer && !decision) return null;
  const { printed, report, part, recorded } = pin;
  return { printed, report, part, recorded, offer, decision };
}
