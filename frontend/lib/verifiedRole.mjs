import evidence from "./roleEvidence.mjs";
import { canonicalActionId } from "./frontendPassA.mjs";
import { measureReferenceLabel } from "./measureReference.mjs";

function matchesFloor(row, proof) {
  const measure = row.measure_reference;
  const [, congress, session, number] = proof.action.split(":");
  return canonicalActionId(row) === proof.action
    && (row.canonical_action_id == null || row.canonical_action_id === proof.action)
    && (!/^\w+:/.test(row.roll_call_id || "") || row.roll_call_id === proof.action)
    && row.chamber?.toLowerCase?.() === "house"
    && row.congress === Number(congress)
    && String(row.session) === session
    && row.rollcall_number === Number(number)
    && row.vote_date === proof.recorded
    && row.question === proof.question
    && (row.vote_context?.question == null || row.vote_context.question === proof.question)
    && [row.vote_type, row.vote_context?.vote_type].every((type) =>
      type == null || String(type).toLowerCase() === "amendment"
      || (proof.stage === "rule-amendment" && String(type).toLowerCase() === "rule"))
    && row.amendment_reference == null
    && (row.evidence_type == null || row.evidence_type === "roll_call_vote")
    && (row.document_id == null || row.document_id === proof.key)
    && (row.measure_id == null || row.measure_id === proof.parent)
    && measureReferenceLabel(row) !== ""
    && `${measure.congress}${measure.type}${measure.number}` === proof.parent
    && (row.amendment_id == null || row.amendment_id === proof.key)
    && (row.stage == null || row.stage === proof.stage);
}

// Same two profile pairs as REVIEW_PROFILES. Keep the server-only module out of the client.
const profileIds = new Map([
  ["leg_thomas_massie", "M001184"],
  ["leg_valerie_p_foushee", "F000477"],
]);

function sameMember(row, context) {
  return (row.legislator_id == null || row.legislator_id === context.legislatorId)
    && [row.member_id, row.member_bioguide_id, row.bioguide_id].every(
      (id) => id == null || id === context.memberBioguideId,
    );
}

function contextConflict(context, row, kind) {
  const member = context?.memberBioguideId;
  if (!row || !member || member !== profileIds.get(context.legislatorId)
      || context.legislatorId !== context.evidenceMemberId
      || (context.evidenceBioguideId != null && context.evidenceBioguideId !== member)
      || !sameMember(row, context)) {
    return { disposition: "member_conflict" };
  }
  const congress = kind === "vote" ? String(row.congress) : String(row.measure_id).slice(0, 3);
  if (context.scope != null && !["all", congress].includes(String(context.scope))) {
    return { disposition: "scope_conflict" };
  }
  return null;
}

export function floorConflict(context, row, proof) {
  const conflict = contextConflict(context, row, "vote");
  return conflict || floorEvidenceConflict(context, row, proof);
}

function floorEvidenceConflict(context, row, proof) {
  const projection = row.governed_receipt_projection;
  const raw = row.raw_evidence;
  if (!matchesFloor(row, proof) || row.governed_receipt_control
      || row.interpretation_review_state === "not_yet_in_reviewed_interpretation"
      || (raw && (!matchesFloor(raw, proof) || !sameMember(raw, context)))
      || (projection && (projection.canonical_action_id !== proof.action || !sameMember(projection, context)
        || !matchesFloor({ ...row, ...projection }, proof)))) {
    return { disposition: "action_conflict" };
  }
  const allowed = (url) => proof.voteSources.includes(url);
  if (!allowed(row.source_url) || (raw && !allowed(raw.source_url))
      || (projection && ((projection.source_url != null && !allowed(projection.source_url))
        || !Array.isArray(projection.vote_sources) || !projection.vote_sources.length
        || !projection.vote_sources.every((source) => allowed(source?.url))))) {
    return { disposition: "source_conflict" };
  }
  return null;
}

// Only the disposition belongs in operator tooling. Never use caller-supplied copy or URLs.
export function roleDecision(context, row, kind = "vote") {
  const conflict = contextConflict(context, row, kind);
  if (conflict) return conflict;
  const member = context.memberBioguideId;
  const action = kind === "vote" ? canonicalActionId(row) : row.document_id;
  const matches = evidence.filter((entry) => entry.member === member && entry.action === action);
  if (matches.length !== 1) return { disposition: "no_unique_receipt" };
  const [proof] = matches;
  if (row.role != null && row.role !== proof.role) return { disposition: "role_conflict" };

  if (kind === "introduction" && proof.stage === "IH") {
    if (row.stage !== "IH" || row.measure_id !== proof.key || row.date !== proof.date
        || row.rollcall_number != null || row.vote_date != null || row.roll_call_id != null
        || row.canonical_action_id != null || row.member_bioguide_id !== member || row.question != null) {
      return { disposition: "stage_conflict" };
    }
    if (row.source_url !== proof.source || row.source_sha256 !== proof.sha256) {
      return { disposition: "source_conflict" };
    }
  } else if (kind === "vote" && proof.stage === "floor") {
    const failure = floorEvidenceConflict(context, row, proof);
    if (failure) return failure;
  } else {
    return { disposition: "stage_conflict" };
  }
  return { disposition: "verified", proof };
}
