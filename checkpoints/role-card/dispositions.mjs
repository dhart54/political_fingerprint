// Offline source routing only. Do not consume reader traffic or member votes.
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import evidence from "../../frontend/lib/roleEvidence.mjs";

const queue = readFileSync(new URL("../role-inventory/queue.ndjson", import.meta.url));
if (createHash("sha256").update(queue).digest("hex") !==
    "381112c8cb912720259740ff135666cb72352738fe57067b7cf0899f04e35db0") {
  throw new Error("Inventory queue drift");
}
for (const { key, needs } of queue.toString().trim().split("\n").map(JSON.parse)) {
  // A verified sponsor does not close a missing cosponsor field on the same object.
  console.log(JSON.stringify({ key, disposition: "withhold_unverified_fields", needs }));
}
for (const { member, action, stage, role } of evidence) {
  console.log(JSON.stringify({ member, action, stage, role,
    disposition: stage === "IH" ? "introduced_document_only" : "exact_vote_binding_required" }));
}
