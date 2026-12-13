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

export default function AmendmentStageDetail({ context, row }) {
  const stage = amendmentStage(context, row);
  if (!stage) return null;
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
