import { passageSources, passageVoteSources } from "./passageSources.mjs";
import { readableOfficialVoteUrl } from "./officialVoteLinks.mjs";

// Temporary exact legacy compatibility until this mixed limitation's authored copy is accepted.
// Explicit governed treatment remains authoritative and bypasses this pending-review set.
const LEGACY_PENDING_LIMITATION_REVIEW = new Set([
  "This candidate does not establish motive, ideology, a broad issue position, or a synthesis conclusion.",
]);
// Only complete, unmistakably process-only legacy statements. No token classifier.
const PURE_PROCESS = /^(?:About this interpretation: )?Human-reviewed on \d{4}-\d{2}-\d{2}\.?$/i;
const PURE_PROCESS_COPY = new Set(["Review candidate accepted in the launch ratification milestone."]);
const STRUCTURALLY_INTERNAL = /(?:^|[\\/])(?:backend|docs|frontend|scripts)[\\/]|\.json\b|\b(?:candidate_content_)?sha-?256\b|\b(?:interpretation|content)[_ -]digest\b|\b[a-f0-9]{40,}\b|\b(?:implementation[_ -]?id|[a-z0-9-]+-implementation|acceptance[_ -](?:receipt|ref)|delegated[_ -]acceptance|launch[_ -]ratification|ratification[_ -](?:receipt|ref)|semantic[_ -]ir[_ -]acceptance)\b/i;
const GENERIC_EPISODE_PROCESS = /^this action is one independently expandable part of the related policy episode\.?$/i;
const ALLOWED_ACTION_SOURCE_LABELS = new Set([
  "Bill or amendment text",
  "Congressional Record",
  "Executive order",
  "U.S. Code",
  "Official cost estimate",
  "Official report",
  "Official law text",
]);

export function buildPublicReceipt(row = {}) {
  const projection = row.governed_receipt_projection || null;
  const fields = deduplicateReceiptFields({
    exactActionMeaning:
      projection?.exact_action_meaning
      || row.plain_english_summary
      || row.interpretation_reason
      || "",
    proposedChange: projection ? "" : row.policy_effect || row.what_happened || "",
    policyQuestion:
      projection?.policy_question
      || row.question
      || row.description
      || "",
  });
  return {
    ...fields,
    representativeVote: projection?.member_action || row.position || "",
    episodeRelationship: publicEpisodeRelationship(
      projection?.episode_relationship || row.episode_relationship,
    ),
    limitations: publicLimitations(
      projection?.caveats,
      row.uncertainty_note,
      projection || {},
    ),
    voteSources: passageVoteSources(row, publicSources(
      projection?.vote_sources || (row.source_url ? [row.source_url] : []),
      "vote",
    )),
    actionSources: passageSources(row, publicSources(
      projection?.action_meaning_sources || row.source_basis,
      "action",
    )),
  };
}

export function publicLimitations(values, fallback = "", governed = {}) {
  if (Object.hasOwn(governed, "public_caveats")) {
    if (!Array.isArray(governed.public_caveats) || governed.public_caveats.some((x) => typeof x !== "string")) {
      throw new TypeError("public_caveats must be an explicit string list");
    }
    return governed.public_caveats.map((x) => x.trim()).filter(Boolean).filter((x) => !STRUCTURALLY_INTERNAL.test(x));
  }
  if (Object.hasOwn(governed, "limitation_treatments")) {
    if (!Array.isArray(governed.limitation_treatments)) throw new TypeError("limitation treatments must be a list");
    const copy = governed.limitation_treatments.flatMap((entry) => {
      if (!entry || typeof entry.source_text !== "string" || !entry.source_text.trim()
          || !["public", "internal"].includes(entry.treatment)
          || typeof entry.public_copy !== "string"
          || (entry.treatment === "public" ? !entry.public_copy.trim() : entry.public_copy !== "")) {
        throw new TypeError("invalid governed limitation treatment");
      }
      return entry.treatment === "public" ? [entry.public_copy] : [];
    });
    return publicLimitations([], "", { public_caveats: copy });
  }
  const supplied = Array.isArray(values) && values.length ? values : [fallback];
  return supplied
    .filter((value) => typeof value === "string")
    .map((value) => value.trim())
    .filter(Boolean)
    .filter(isVoterRelevantLimitation);
}

export function publicSources(values, kind = "action") {
  const seen = new Set();
  return (Array.isArray(values) ? values : [])
    .map((source) => normalizeSource(source, kind))
    .filter(Boolean)
    .filter((source) => {
      if (seen.has(source.url)) {
        return false;
      }
      seen.add(source.url);
      return true;
    });
}

function isVoterRelevantLimitation(value) {
  return !LEGACY_PENDING_LIMITATION_REVIEW.has(value)
    && !STRUCTURALLY_INTERNAL.test(value)
    && !PURE_PROCESS.test(value)
    && !PURE_PROCESS_COPY.has(value);
}

function publicEpisodeRelationship(value) {
  if (typeof value !== "string") {
    return "";
  }
  const normalized = value.trim();
  if (
    !normalized
    || GENERIC_EPISODE_PROCESS.test(normalized)
    || STRUCTURALLY_INTERNAL.test(normalized)
    || /^[a-z0-9]+(?:[-_:][a-z0-9]+){2,}$/i.test(normalized)
  ) {
    return "";
  }
  return normalized;
}

function deduplicateReceiptFields(fields) {
  const seen = new Set();
  return Object.fromEntries(
    ["exactActionMeaning", "proposedChange", "policyQuestion"].map((key) => {
      const value = typeof fields[key] === "string" ? fields[key].trim() : "";
      const identity = normalizeFieldIdentity(value);
      if (!identity || seen.has(identity)) {
        return [key, ""];
      }
      seen.add(identity);
      return [key, value];
    }),
  );
}

function normalizeFieldIdentity(value) {
  return String(value || "")
    .normalize("NFKC")
    .toLowerCase()
    .replace(/[\p{P}\p{S}]+/gu, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function normalizeSource(source, kind) {
  const url = typeof source === "string"
    ? source
    : source?.url || source?.source_url;
  if (typeof url !== "string" || !/^https?:\/\//.test(url)) {
    return null;
  }
  const readableUrl = kind === "vote" ? readableOfficialVoteUrl(url) : null;
  return {
    label: kind === "vote" ? "Official vote" : publicActionSourceLabel(source, url),
    url,
    ...(readableUrl ? { readableUrl } : {}),
    ...(congressApiUrl(url) ? { accessNote: "This Congress API link requires an API key and may not open directly in your browser." } : {}),
  };
}

function publicActionSourceLabel(source, url) {
  const supplied = typeof source === "object" && source !== null
    ? source.public_label
    : null;
  return ALLOWED_ACTION_SOURCE_LABELS.has(supplied)
    ? supplied
    : actionSourceLabel(url);
}

function actionSourceLabel(url) {
  const api = congressApiUrl(url);
  if (api) {
    if (/\/actions\/?$/i.test(api.pathname)) return "Legislative actions (Congress API)";
    if (/^\/v3\/amendment\/\d+\/(?:hamdt|samdt|suamdt)\/\d+\/?$/i.test(api.pathname)) return "Amendment description (Congress API)";
    return "Congress API record";
  }
  const normalized = url.toLowerCase();
  if (normalized.includes("cbo.gov")) {
    return "Official cost estimate";
  }
  if (normalized.includes("/amendment/") || normalized.includes("hamdt")) {
    return "Bill or amendment text";
  }
  if (normalized.includes("/bill/") || normalized.includes("/bills/")) {
    return "Bill or amendment text";
  }
  if (
    normalized.includes("committee-report")
    || normalized.includes("rulesreport")
    || normalized.includes("/crpt/")
  ) {
    return "Official report";
  }
  if (normalized.includes("/plaws/") || normalized.includes("public-law")) {
    return "Official law text";
  }
  return "Bill or amendment text";
}

function congressApiUrl(value) {
  try {
    const url = new URL(value);
    return url.hostname.toLowerCase() === "api.congress.gov" ? url : null;
  } catch {
    return null;
  }
}
