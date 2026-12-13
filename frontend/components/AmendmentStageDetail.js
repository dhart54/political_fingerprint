import { amendmentStage } from "../lib/amendmentStage.mjs";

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

export default function AmendmentStageDetail({ context, row }) {
  const stage = amendmentStage(context, row);
  if (!stage) return null;
  if (stage.rule) return <RuleDetail rule={stage.rule} />;
  const { printed, report, part, recorded, offer, decision } = stage;
  return (
    <section data-amendment-stage="" className="mt-3 min-w-0 text-sm leading-6 text-stone-700">
      <h4 className="font-semibold">
        Amendment No. {printed} · House Report {report}{part && `, Part ${part}`}
      </h4>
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
          The Committee of the Whole {decision.result} the amendment in a recorded vote on{" "}
          <time dateTime={recorded}>{date.format(new Date(recorded))}</time>.{" "}
          <RecordLink field={decision} />
        </p>
      )}
      {offer && (
        <details key={stage.report + "-" + printed} className="mt-1">
          <summary className="cursor-pointer font-medium">
            Text offered on <time dateTime={offer.date}>{date.format(new Date(offer.date))}</time>
          </summary>
          <blockquote className="my-2 border-l-2 border-stone-300 pl-3">{offer.text}</blockquote>
          <RecordLink field={offer} />
        </details>
      )}
    </section>
  );
}
