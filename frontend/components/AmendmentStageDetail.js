import { amendmentStage, offerChange } from "../lib/amendmentStage.mjs";

const date = new Intl.DateTimeFormat("en-US", {
  month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
});

function RecordLink({ field }) {
  return (
    <a className="source-link" href={field.source} target="_blank" rel="noreferrer">
      Congressional Record, {field.page}
    </a>
  );
}

const boundaries = {
  "exclusion from consideration":
    "Under this rule, the House could not consider amendment 60 in Part B of House Report 118–141 during debate on H.R. 2670. The House did not vote here on the proposal itself.",
  "procedure for concurrence motion":
    "The rule set up a vote without an intervening motion on whether to accept the Senate amendment to H.R. 1. The House decided that question separately.",
  "deemed amendment to H.R. 7147":
    "Adopting the rule added language to H.R. 7147 to repeal Senate data notification requirements. Passing the bill required a separate vote.",
  "failed proposal only":
    "The proposed rule change would have substituted Rules Committee Print 119–25 for the text of H.R. 8035. Neither the amendment nor the rule passed.",
};

function RuleDetail({ rule }) {
  const amendment = rule.amendment.at(-1);
  const outcome = rule.resolution[1];
  const adopted = outcome.result === "Passed";
  const description = boundaries[rule.boundary];
  if (!description) return null;
  return (
    <section data-rule-bridge="" className="mt-3 min-w-0 text-sm leading-6 text-stone-700">
      <h4 className="font-semibold">Amendment to H. Res. {rule.parent.split("hres")[1]}</h4>
      <p>
        The House {amendment.result === "Agreed to" ? "agreed to" : "rejected"} the amendment on{" "}
        <time dateTime={amendment.date}>{date.format(new Date(amendment.date))}</time>.
      </p>
      <p>{description}</p>
      <p>
        <a className="source-link" href={rule.amendment[1].source} target="_blank" rel="noreferrer">
          Floor proposal, {rule.page}
        </a>{" · "}
        <a className="source-link" href={outcome.source} target="_blank" rel="noreferrer">
          Rule {adopted ? "adopted" : "rejected"}, Roll {outcome.action.split(":").at(-1)}
          {" · "}{date.format(new Date(outcome.date))}
        </a>{" · "}
        <a className="source-link" href={rule.resolution.at(-1).source} target="_blank" rel="noreferrer">
          {adopted ? "Adopted rule text" : "Daily Digest"}
        </a>
      </p>
    </section>
  );
}

function PackageDetail({ group, later }) {
  return (
    <section data-en-bloc={group.action} className="mt-3 min-w-0 text-sm leading-6 text-stone-700">
      <h4 className="font-semibold">One vote on {group.componentNumbers.length} amendments</h4>
      <p>
        On {date.format(new Date(group.recorded))}, the Committee of the Whole agreed to{" "}
        <a className="source-link" href={group.decision} target="_blank" rel="noreferrer">
          package {group.package}
        </a> as a group. This roll gives no separate result for any amendment.
      </p>
      <details>
        <summary className="cursor-pointer py-2">Which amendments were included?</summary>
        <p>
          <a className="source-link" href={group.designation} target="_blank" rel="noreferrer">
            Offered {date.format(new Date(group.offered))}
          </a>{" · "}
          <a className="source-link" href={group.report} target="_blank" rel="noreferrer">
            House Report {group.reportLabel}
          </a>
        </p>
        <p data-component-numbers="">{group.componentNumbers.join(", ")}</p>
      </details>
      {later && <p data-en-gros="">
        On {date.format(new Date(later.date))}, the House{" "}
        <a className="source-link" href={later.source} target="_blank" rel="noreferrer">
          accepted the reported amendments together
        </a>. That step alone did not make them law.
      </p>}
    </section>
  );
}

const comparisons = {
  "house:118:2:487": {
    operation: "replace",
    bill: "Section 2 concerned regulatory flexibility analysis.",
    label: "Proposed whole-bill replacement",
    edit: "Replace everything after the enacting clause while keeping the same title. Section 2 would require training at least every four years for agency staff who write, review, approve or analyze regulations or guidance.",
  },
  "house:118:1:341": {
    operation: "delete",
    bill: "Section 546 would let qualifying airline pilot applicants count up to 150 additional hours in an approved full-flight simulator training course toward required experience.",
    label: "Proposed deletion",
    edit: "Remove section 546, including that extra simulator credit, and renumber the next section.",
  },
  "house:118:2:144": {
    operation: "insert",
    bill: "Section 3 called for the President to report on certain Iranian officials’ assets within 180 days of enactment and every two years after that, with exceptions.",
    label: "Targeted addition to section 3",
    edit: "Also require Treasury to report to Congress and brief committees within 30 days of enactment on certain blocked assets worth more than $5 million each and on Iran sanctions licenses and exemptions.",
  },
  "house:118:1:260": {
    operation: "exception",
    bill: "A major federal rule would generally need a joint resolution of approval enacted before it could take effect.",
    label: "Proposed exception",
    edit: "Let the rule take effect if either chamber took no vote on approval by the bill’s deadline of 70 session or legislative days. The amendment left in place a clause saying the rule could not take effect without approval by that deadline.",
  },
};

function ChangeDetail({ change }) {
  const copy = comparisons[change?.action];
  if (!copy || copy.operation !== change.operation) return null;
  return (
    <div data-offer-change={change.operation} className="my-2 space-y-1">
      <p><strong>In the bill</strong>{" "}{copy.bill}</p>
      <p><strong>{copy.label}</strong>{" "}{copy.edit}</p>
      <p>
        <a className="source-link" href={change.source} target="_blank" rel="noreferrer">
          {change.locator}
        </a>
      </p>
    </div>
  );
}

export default function AmendmentStageDetail({ context, row }) {
  const stage = amendmentStage(context, row);
  if (!stage) return null;
  if (stage.enBloc) return <PackageDetail key={stage.enBloc.action} group={stage.enBloc} later={stage.later} />;
  if (stage.rule) return <RuleDetail rule={stage.rule} />;
  const { printed, report, part, recorded, offer, decision } = stage;
  const change = offerChange(context, row);
  const replacement = change?.operation === "replace";
  return (
    <section data-amendment-stage="" className="mt-3 min-w-0 text-sm leading-6 text-stone-700">
      <h4 className="font-semibold">
        Amendment No. {printed} · {report ? <>House Report {report}{part && `, Part ${part}`}</> :
          <a className="source-link" href={stage.printing} target="_blank" rel="noreferrer">Record preprint</a>}
      </h4>
      {!replacement && <ChangeDetail change={change} />}
      {offer?.account && (
        <p>
          The amendment proposed reducing FY 2024 funding for{" "}
          <a className="source-link" href={offer.printSource} target="_blank" rel="noreferrer">
            {offer.account}
          </a>{" "}
          by {offer.dollars}{offer.offsetSource && (
            <> and increasing the{" "}
              <a className="source-link" href={offer.offsetSource} target="_blank" rel="noreferrer">
                spending reduction account
              </a>{" "}
              by the same amount</>
          )}.{" "}
          <RecordLink field={offer} />
        </p>
      )}
      {decision && (
        <p>
          {decision.body === "House" ? "The House" : "The Committee of the Whole"} {decision.result} the amendment in a recorded vote on{" "}
          <time dateTime={recorded}>{date.format(new Date(recorded))}</time>.{" "}
          {replacement && (
            <span data-replacement-limit="" className="block">
              This vote covered the whole replacement. It did not decide final passage, establish
              what became law or show a member’s view on training alone.
            </span>
          )}
          <RecordLink field={decision} />
          {decision.resultPage && <>{replacement ? <br /> : " · "}<a className="source-link" href={decision.resultSource}
            target="_blank" rel="noreferrer">Result, {decision.resultPage}</a></>}
          {change?.operation === "exception" && " This vote left the proposed exception out of the bill."}
          {change?.operation === "insert" && " The vote on this addition cannot establish a member’s position on the whole bill."}
          {change && decision.result === "agreed to" && " This vote alone did not make the proposal law."}
        </p>
      )}
      {replacement && <>
        <p>
          <a className="source-link" href={change.digestSource} target="_blank" rel="noreferrer">
            Daily Digest · Roll 487
          </a>
        </p>
        <details data-digest-result="">
          <summary className="cursor-pointer font-medium">Read the Daily Digest excerpt</summary>
          <blockquote cite={change.digestSource} className="my-2 border-l-2 border-stone-300 pl-3">
            {change.digestResult}
          </blockquote>
        </details>
        <ChangeDetail change={change} />
      </>}
      {offer && (
        <details key={stage.report + "-" + printed} className="mt-1">
          <summary className="cursor-pointer font-medium">
            Text offered on <time dateTime={offer.date}>{date.format(new Date(offer.date))}</time>
          </summary>
          <blockquote className="my-2 border-l-2 border-stone-300 pl-3">{offer.text}</blockquote>
          <RecordLink field={offer} />
          {offer.reference && <p>
            <a className="source-link" href={offer.reference.source} target="_blank" rel="noreferrer">
              {offer.reference.label}
            </a>
          </p>}
        </details>
      )}
    </section>
  );
}
