// Test-only consumer of the already admitted, stripped projection. Never a route.
import React, {useState} from "react";
import {createRoot} from "react-dom/client";
import ActionReceipt from "../components/ActionReceipt";

function FindingMap({finding}) {
  const [open, setOpen] = useState(null);
  if (!finding) return <p role="status">Insufficient verified evidence for this comparison.</p>;
  return <section className="mx-auto max-w-xl p-4 text-sm leading-6 text-stone-800">
    <p>Test fixture · {finding.topic || "Ukraine Security Assistance Initiative (USAI)"}</p>
    <h2 className="my-2 text-lg font-semibold">{finding.claim}</h2>
    <p>{finding.exception} {finding.limit}</p>
    {finding.outside && <>
      <button type="button" className="source-link min-h-11 text-left" aria-controls="qualification"
        onClick={() => {
          setOpen(finding.evidence.find(item => item.qualification).row.canonical_action_id);
          requestAnimationFrame(() => {
            const target = document.querySelector("#qualification");
            if (!target) return;
            target.focus({preventScroll:true});
            target.scrollIntoView({block:"start"});
          });
        }}>Check which acts H.R. 2494 lists</button>
      <p className="text-stone-700">Outside this question · <a className="source-link"
        href={finding.outside} target="_blank" rel="noreferrer">H.R. 3019 §2</a> covers prison inspections.</p>
    </>}
    {finding.evidence.map(({row,reason,offer,question,result,basis,role,qualification,links,wording},i) => {
      const id = row.canonical_action_id;
      const navigation = open === id && <nav aria-label={row.action_label} className="flex flex-wrap gap-x-4">
          {(links || [[offer,"Offered text"],[question,"Recorded question"],[result,"Result"],
            [basis[0],i === 0 ? "Extension §1223" : "Program allocation"],
            [basis[1],i === 0 ? "Authority §1250" : "Terms §8148"]]).map(([url,label]) =>
            <a className="source-link inline-flex min-h-11 items-center" key={url}
              href={url} target="_blank" rel="noreferrer">{label}</a>)}
        </nav>;
      return <div key={id} className="mt-4" id={qualification ? "qualification" : undefined}
        tabIndex={qualification ? -1 : undefined}>
        <p>{role && <strong>{role} · </strong>}{reason}</p>
        {links && navigation}
        {open === id && wording && <details>
          <summary className="cursor-pointer min-h-11 py-2">Read the cited text here</summary>
          <blockquote className="whitespace-pre-line border-l-2 pl-2" cite={links[0][0]}>{wording}</blockquote>
        </details>}
        <ActionReceipt row={row} expanded={open === id} onToggle={() => setOpen(open === id ? null : id)} />
        {!links && navigation}
      </div>;
    })}
  </section>;
}

const root = createRoot(document.querySelector("main"));
window.selectFixture = index => root.render(<FindingMap key={index} finding={FIXTURES[index]} />);
window.selectFixture(0);
