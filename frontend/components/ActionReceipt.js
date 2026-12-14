import { passageExcerpt } from "../lib/passageSources.mjs";
import { useId } from "react";
import { buildReceiptLink } from "../lib/receiptLink.mjs";
import {
  actionReceiptId,
  canonicalActionId,
} from "../lib/frontendPassA.mjs";
import { isProceduralContextRow } from "../lib/proceduralContext.mjs";
import {
  buildPublicReceipt,
  publicLimitations,
} from "../lib/publicReceipt.mjs";
import {
  getActionPresentation,
  getPublicChamberResult,
  publicActionStatusKind,
} from "../lib/selectedIssueExperience.mjs";
import VerifiedRoleLine from "./VerifiedRoleLine";
import { offerChange } from "../lib/amendmentStage.mjs";
import roll487 from "../lib/roll487Offer.mjs";
import AmendmentStageDetail from "./AmendmentStageDetail";
import SemanticIcon from "./SemanticIcon";
import OfficialContactDisclosure from "./OfficialContactDisclosure";
import { measureReferenceLabel } from "../lib/measureReference.mjs";

export default function ActionReceipt({
  contactContext = null,
  receiptContext = null,
  expanded,
  highlighted,
  onToggle,
  representativeName,
  row,
  showParentMeasure = true,
}) {
  const id = actionReceiptId(row);
  const actionId = canonicalActionId(row);
  const action = getActionPresentation(row);
  const measureLabel = measureReferenceLabel(row);
  const position = formatPosition(action.vote);
  return (
    <article
      className={`scroll-mt-28 border-b border-stone-200 last:border-b-0 ${
        highlighted ? "bg-teal-50/70 ring-2 ring-inset ring-teal-700/20" : ""
      }`}
      data-canonical-action-id={actionId}
      id={id}
      tabIndex={highlighted ? -1 : undefined}
    >
      <button
        aria-expanded={expanded}
        aria-label={`${expanded ? "Collapse" : "Expand"} ${action.title}${measureLabel ? `, associated measure ${measureLabel}` : ""}, ${formatDate(row.vote_date)}, ${position || "Individual vote not shown"}`}
        className="grid min-h-16 w-full grid-cols-[minmax(0,1fr)_auto_auto] items-start gap-x-3 gap-y-1 px-3 py-3 text-left sm:grid-cols-[7.5rem_minmax(0,1fr)_auto_auto] sm:px-4"
        onClick={onToggle}
        type="button"
      >
        <span className="col-span-2 text-sm font-medium text-stone-600 sm:col-span-1 sm:col-start-1 sm:row-start-1">
          {formatDate(row.vote_date)}
        </span>
        <span className="col-start-1 row-start-2 min-w-0 sm:col-start-2 sm:row-start-1">
          <span className="block text-base font-semibold leading-6 text-stone-950">
            {action.title}
          </span>
          {showParentMeasure && action.parentMeasure ? (
            <span className="mt-0.5 block text-sm leading-5 text-stone-600">
              Parent measure: {action.parentMeasure}
            </span>
          ) : null}
          {measureLabel ? <span className="mt-0.5 block text-sm leading-5 text-stone-600">
            Associated measure: {measureLabel}
          </span> : null}
          <span className="mt-0.5 block text-sm leading-5 text-stone-600">
            {formatChamber(row.chamber)} · Roll {row.rollcall_number || "not supplied"}
            {action.actionType ? ` · ${action.actionType}` : ""}
          </span>
          {!position ? (
            <span className="mt-1 block text-sm text-stone-600">Individual vote not shown</span>
          ) : null}
          {action.status ? <ActionStatus label={action.status} /> : null}
          {row.interpretation_review_state === "not_yet_in_reviewed_interpretation" ? (
            <span className="mt-1 block text-sm leading-5 text-stone-600">
              Not yet included in the reviewed interpretation
            </span>
          ) : null}
        </span>
        {position ? (
          <span className={`vote-pill vote-${normalize(position)} col-start-2 row-start-2 sm:col-start-3 sm:row-start-1`}>
            {position}
          </span>
        ) : null}
        <span
          aria-hidden="true"
          className="col-start-3 row-start-2 pt-1 text-lg leading-none text-stone-600 sm:col-start-4 sm:row-start-1"
        >
          {expanded ? "⌃" : "⌄"}
        </span>
      </button>
      {expanded ? (
        <ExpandedReceipt
          position={position}
          receiptContext={receiptContext}
          receiptLink={buildReceiptLink(receiptContext, row)}
          contactContext={contactContext}
          representativeName={representativeName}
          row={row}
        />
      ) : null}
    </article>
  );
}

function ActionStatus({ label }) {
  const kind = publicActionStatusKind(label);
  if (!kind) {
    return null;
  }
  return (
    <span
      className="mt-1 flex items-center gap-1.5 text-xs font-semibold leading-5 text-stone-600"
      data-action-status={kind}
    >
      <SemanticIcon kind={kind} />
      <span>{label}</span>
    </span>
  );
}

function ExpandedReceipt({ position, receiptContext, receiptLink, contactContext, representativeName, row }) {
  const receipt = buildPublicReceipt(row);
  const limitations = receipt.limitations.length
    ? receipt.limitations
    : publicLimitations([limitedContext(row)]);
  const sources = [...receipt.voteSources, ...receipt.actionSources.map(source => ({
    ...source, excerpt: passageExcerpt(row, source, receipt.voteSources),
  }))];
  const digest = receipt.voteSources.length === 1
    && roll487.voteSources.includes(receipt.voteSources[0].url)
    && roll487.voteSources.includes(receipt.voteSources[0].readableUrl || receipt.voteSources[0].url)
    && [row, row.raw_evidence, row.governed_receipt_projection].every(layer =>
      [layer, layer?.vote_context].every(item => !item || (
        item.governed_receipt_control?.status !== "noncounting_control"
        && (item.interpretation_status == null || item.interpretation_status === "interpreted")
      )))
    && offerChange(receiptContext, row);
  const wholeBill = row.final_result === "Passed" && sources.some(source =>
    source.excerpt?.action === "house:119:1:23" && source.excerpt.version === "ES")
    && [row, row.raw_evidence, row.governed_receipt_projection].every(layer =>
      [layer, layer?.vote_context].every(item => !item || (
        (item.stage == null || item.stage === "ES")
        && (item.version == null || item.version === "ES")
        && (item.interpretation_status == null || item.interpretation_status === "interpreted")
      )));
  const about = receipt.exactActionMeaning
    || receipt.proposedChange
    || receipt.policyQuestion;
  const proposal = receipt.exactActionMeaning
    ? receipt.proposedChange || receipt.policyQuestion
    : "";
  const result = formatReadableResult(row);
  const sectionCount = [
    about,
    proposal,
    position || result,
    limitations.length,
    sources.length,
  ].filter(Boolean).length;
  return (
    <div className="border-t border-stone-200 bg-stone-50/70 px-4 py-5 sm:px-5">
      <div className={`grid gap-x-6 md:grid-cols-2 xl:gap-x-0 xl:divide-x xl:divide-stone-200 ${DETAIL_GRID_COLUMNS[sectionCount] || "xl:grid-cols-5"}`}>
        <DetailSection heading="What this vote was about" value={about} />
        <DetailSection heading="What the proposal would do" value={proposal} />
        <VoteResultSection
          position={position}
          representativeName={representativeName}
          result={result}
        />
        <ContextSection values={limitations} />
        <SourcesSection sources={sources} digest={digest} />
      </div>
      {wholeBill && (
        <p data-passage-scope="" className="mt-3 text-sm leading-6">
          <strong>Final House passage</strong>{" "}The House passed S. 5 as a whole. This vote alone
          cannot establish a member’s view on section 2 or whether the bill became law.
        </p>
      )}
      <VerifiedRoleLine context={receiptContext} row={row} />
      <AmendmentStageDetail context={receiptContext} row={row} />
      {receiptLink ? <a className="source-link mt-4 inline-flex min-h-11 items-center text-sm" href={receiptLink}>
        Link to this vote
      </a> : null}
      {contactContext?.legislatorId ? <OfficialContactDisclosure
        key={contactContext.identity}
        legislatorId={contactContext.legislatorId}
        representativeName={representativeName}
      /> : null}
    </div>
  );
}

function DetailSection({ heading, value }) {
  if (!value) {
    return null;
  }
  return (
    <section className="min-w-0 border-t border-stone-200 py-4 first:border-t-0 first:pt-0 md:border-t-0 md:py-0 xl:px-5 xl:first:pl-0">
      <h4 className="text-sm font-semibold text-stone-950">{heading}</h4>
      <p className="mt-2 text-sm leading-6 text-stone-700">{value}</p>
    </section>
  );
}

function VoteResultSection({ position, representativeName, result }) {
  if (!position && !result) {
    return null;
  }
  return (
    <section className="min-w-0 border-t border-stone-200 py-4 first:border-t-0 first:pt-0 md:border-t-0 md:py-0 xl:px-5">
      {position ? (
        <>
          <h4 className="text-sm font-semibold text-stone-950">
            How {representativeName || "the representative"} voted
          </h4>
          <span className={`vote-pill vote-${normalize(position)} mt-2`}>{position}</span>
        </>
      ) : null}
      {result ? (
        <div className={position ? "mt-4" : ""}>
          <h4 className="text-sm font-semibold text-stone-950">Result</h4>
          <p className="mt-1 text-sm leading-6 text-stone-700">{result}</p>
        </div>
      ) : null}
    </section>
  );
}

function ContextSection({ values }) {
  if (!values.length) {
    return null;
  }
  return (
    <section className="min-w-0 border-t border-stone-200 py-4 first:border-t-0 first:pt-0 md:border-t-0 md:py-0 xl:px-5">
      <h4 className="text-sm font-semibold text-stone-950">Important context</h4>
      <ul className="mt-2 list-disc space-y-1 pl-4 text-sm leading-6 text-stone-700">
        {values.map((value) => <li key={value}>{value}</li>)}
      </ul>
    </section>
  );
}

function SourcesSection({ sources, digest }) {
  const sourceId = useId();
  if (!sources.length) {
    return null;
  }
  return (
    <section className="min-w-0 border-t border-stone-200 py-4 first:border-t-0 first:pt-0 md:border-t-0 md:py-0 xl:px-5">
      <h4 className="text-sm font-semibold text-stone-950">Official sources</h4>
      <div className="mt-2 flex flex-col items-start gap-3">
        {sources.map((source, index) => (
          <div key={`${source.url}-${index}`}>
            {index === 0 && digest?.digestResult && (
              <details data-digest-result="" className="mb-1 text-sm leading-6">
                <summary className="cursor-pointer font-semibold">Read result offline · Daily Digest</summary>
                <blockquote cite={digest.digestSource} className="my-2 border-l-2 border-stone-300 pl-3">
                  {digest.digestResult}
                </blockquote>
              </details>
            )}
            <a
              aria-describedby={source.accessNote ? `${sourceId}-${index}` : undefined}
              className="source-link inline-flex items-center gap-2 text-sm"
              href={source.readableUrl || source.url}
              rel="noreferrer"
              target="_blank"
            >
              <SemanticIcon
                className="h-5 w-5 shrink-0"
                kind={source.label === "Official vote" ? "vote-source" : "document-source"}
              />
              <span>{source.label}{source.excerpt && " · Full document"}</span>
            </a>
            {source.excerpt && (
              <details
                className="mt-1 scroll-mt-12 text-sm leading-5"
                data-passage={source.excerpt.action}
                onToggle={event => {
                  const panel = event.currentTarget;
                  if (panel.open) panel.scrollIntoView({ block: "start" });
                }}
              >
                <summary className="cursor-pointer py-2 font-medium">
                  Read excerpt · {source.excerpt.section}
                </summary>
                {source.excerpt.action === "house:119:1:23" && source.excerpt.version === "ES" && (
                  <p data-detainer-scope="" className="mb-2">
                    Section 2 would require a detainer when both the inadmissibility and offense
                    conditions apply. An arrest for a listed offense can satisfy the second condition
                    without a conviction. The separate duty here to take custody applies if federal,
                    state or local officials are not already detaining the person.
                  </p>
                )}
                {source.excerpt.action === "house:118:2:220" && (
                  <div data-inspection="" className="mb-3 space-y-2">
                    <p><a className="source-link" href={source.excerpt.law} target="_blank" rel="noreferrer">Public Law 118-71</a>{" "}
                      takes effect 90 days after specific funding becomes available to DOJ and its inspector general.
                      Higher-risk facilities get more frequent inspections.</p>
                    <p>The inspector general has six months from completion of an inspection or qualifying group
                      to submit the final report. The Bureau of Prisons has 60 days from report issuance to
                      respond with a corrective plan.</p>
                    <p><strong>One documented inspection</strong>{" "}DOJ’s inspector general inspected USP Canaan
                      on June 2–5, 2025. The <a className="source-link" href={source.excerpt.report}
                      target="_blank" rel="noreferrer">inspection report</a> was{" "}
                      <a className="source-link" href={source.excerpt.release} target="_blank" rel="noreferrer">released May 21, 2026</a>.
                      These dates alone cannot establish deadline compliance.</p>
                  </div>
                )}
                {source.excerpt.authorization && (
                  <p data-authorization="" className="mb-2">{source.excerpt.authorization}</p>
                )}
                <blockquote className="space-y-2 border-l-2 border-stone-300 pl-2">
                  {source.excerpt.paragraphs.map((text, i) => (
                    <p key={i} className="whitespace-pre-line">{text}</p>
                  ))}
                </blockquote>
              </details>
            )}
            {source.readableUrl ? (
              <a className="source-link mt-1 block text-sm" href={source.url} rel="noreferrer" target="_blank">
                Original vote source (XML)
              </a>
            ) : null}
            {source.accessNote ? <p className="mt-1 text-sm leading-6 text-stone-600" id={`${sourceId}-${index}`}>{source.accessNote}</p> : null}
          </div>
        ))}
      </div>
    </section>
  );
}

function limitedContext(row) {
  const governedControl = row.governed_receipt_control;
  if (governedControl?.status === "noncounting_control") {
    return governedControl.detail
      || "This action is non-counting and does not establish support or opposition.";
  }
  if (isProceduralContextRow(row)) {
    return "This procedural or context action does not establish support or opposition on the underlying policy.";
  }
  if (["ambiguous", "insufficient_evidence"].includes(normalize(row.interpretation_status))) {
    return "The available official material does not support a more specific account of this action.";
  }
  return "";
}

function formatReadableResult(row) {
  const supplied = getPublicChamberResult(row);
  const status = row.current_status
    ? `Current status: ${String(row.current_status).replaceAll("_", " ")}`
    : "";
  if (!supplied) {
    return status;
  }
  const result = String(supplied).replaceAll("_", " ");
  const readable = ["passed", "failed"].includes(result.toLowerCase())
    ? `${capitalize(result)} in the ${formatChamber(row.chamber)}`
    : capitalize(result);
  return [readable, status].filter(Boolean).join(" · ");
}

function formatPosition(value) {
  // Only explicit individual responses belong in a vote pill. Procedure,
  // chamber result and a separately verified role cannot supply a response.
  if (typeof value !== "string") return "";
  const normalized = normalize(value);
  if (normalized === "not_voting") return "Not Voting";
  return ["yea", "nay", "present", "aye", "yes", "no"].includes(normalized)
    ? capitalize(normalized)
    : "";
}

function formatChamber(value) {
  return String(value || "chamber").replace(/^\w/, (letter) => letter.toUpperCase());
}

function formatDate(value) {
  if (!value) {
    return "Date not supplied";
  }
  const parsed = new Date(`${String(value).slice(0, 10)}T00:00:00`);
  return Number.isNaN(parsed.valueOf())
    ? String(value).slice(0, 10)
    : new Intl.DateTimeFormat("en-US", {
        year: "numeric",
        month: "short",
        day: "numeric",
      }).format(parsed);
}

function capitalize(value) {
  return String(value || "").replace(/^\w/, (letter) => letter.toUpperCase());
}

function normalize(value) {
  return String(value || "").trim().toLowerCase().replaceAll(" ", "_");
}

const DETAIL_GRID_COLUMNS = {
  1: "xl:grid-cols-1",
  2: "xl:grid-cols-2",
  3: "xl:grid-cols-3",
  4: "xl:grid-cols-4",
  5: "xl:grid-cols-5",
};
