import { roleDecision } from "../lib/verifiedRole.mjs";

const displayDate = new Intl.DateTimeFormat("en-US", {
  month: "short", day: "numeric", year: "numeric", timeZone: "UTC",
});

export default function VerifiedRoleLine({ context, row, kind = "vote" }) {
  const { proof } = roleDecision(context, row, kind);
  if (!proof) return null;

  const floor = proof.stage === "floor";
  const label = floor
    ? `H.Amdt. ${proof.key.split("hamdt")[1]}`
    : `H.Con.Res. ${proof.key.split("hconres")[1]}`;
  return (
    <p className="mt-3 min-w-0 text-sm leading-6 text-stone-700" data-verified-role={proof.role}>
      <a className="source-link" href={proof.source} target="_blank" rel="noreferrer">
        {proof.role === "sponsor" ? "Sponsor" : "Cosponsor"} of {label}
      </a>
      {" · "}
      {floor ? (
        <a className="source-link" href={proof.presentation} target="_blank" rel="noreferrer">
          Presented on the House floor ({proof.page})
        </a>
      ) : "At House introduction"}
      {" · "}<time dateTime={proof.date}>{displayDate.format(new Date(proof.date))}</time>
    </p>
  );
}
