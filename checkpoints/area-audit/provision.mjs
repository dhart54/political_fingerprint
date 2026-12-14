import {createHash} from "node:crypto";

// Server-owned pins cover both the source projection and the separately
// reviewed interpretation. This checks bindings, never derives legal meaning.
const hash = b => createHash("sha256").update(b).digest("hex");
const text = x => typeof x === "string" && x.trim().length > 0;
const set = xs => Array.isArray(xs) && xs.every(text) && new Set(xs).size === xs.length;
const identity = ["issue","actor","role","measure","edition","date","action","stage","url"];
const held = reason => ({state:"held", reason, record:null});

export function admit(expected, source, raw) {
  if (!expected || expected.status !== "reviewed") return held("unreviewed");
  if (![source,raw].every(Buffer.isBuffer)) return held("missing");
  if (hash(source)!==expected.sourcePin || hash(raw)!==expected.pin) return held("changed");
  try {
    const r = JSON.parse(raw.toString("utf8"));
    if (r.sourcePin!==expected.sourcePin || r.status!=="reviewed" ||
        identity.some(k=>!text(r[k]) || expected[k]!==r[k])) return held("binding");
    // Only House bills in the reviewed Congresses. Senate relations use a separate path.
    if (!/^(118|119)hr[1-9]\d*$/.test(r.measure)) return held("scope");
    const pkg = "BILLS-"+r.measure+r.edition.toLowerCase();
    if (r.url!=="https://www.govinfo.gov/content/pkg/"+pkg+"/html/"+pkg+".htm") return held("scope");
    const ih = r.edition==="IH" && r.role==="primary" && r.stage==="introduced" &&
      /^[A-Z]\d{6}$/.test(r.actor) && r.action===r.measure+"ih" && !("question" in r);
    const eh = r.edition==="EH" && r.role==="chamber" && r.actor==="House" &&
      r.stage==="passed" && r.question==="On Passage" && /^house:(118|119):[12]:[1-9]\d*$/.test(r.action) &&
      r.action.split(":")[1]===r.measure.match(/^\d+/)?.[0];
    if (!(ih||eh) || !text(r.scope) || !text(r.time) || !text(r.section) ||
        !set(r.actions) || !r.actions.length || !Array.isArray(r.qualifications)) return held("scope");
    const ids = new Set();
    for (const q of r.qualifications) {
      if (!text(q.id) || ids.has(q.id) || !text(q.condition) || !text(q.section) ||
          !set(q.covers) || !q.covers.length || !set(q.unlisted)) return held("qualification");
      ids.add(q.id);
      const all = [...q.covers,...q.unlisted];
      if (!set(all) || all.length!==r.actions.length || all.some(x=>!r.actions.includes(x)))
        return held("partition");
    }
    // Reparse the sealed bytes for each decision. No global family lookup.
    return {state:"admitted",record:r};
  } catch { return held("invalid"); }
}

export function applies(expected, source, raw, request) {
  const {record:r} = admit(expected,source,raw);
  if (!r || identity.some(k=>request?.[k]!==r[k])) return "held";
  const q = r.qualifications.find(x=>x.id===request.id);
  if (!q || request.section!==q.section || request.condition!==q.condition) return "held";
  if (q.covers.includes(request.target)) return "conditional";
  return q.unlisted.includes(request.target) ? "not-listed" : "held";
}
