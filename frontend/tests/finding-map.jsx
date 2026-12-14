// Test-only consumer of the already admitted, stripped projection. Never a route.
import React, {useState} from "react";
import {createRoot} from "react-dom/client";
import ActionReceipt from "../components/ActionReceipt";

function FindingMap({finding}) {
  const [open, setOpen] = useState(null);
  if (!finding) return <p role="status">Insufficient verified evidence for this comparison.</p>;
  return <section className="mx-auto max-w-xl p-4 text-sm leading-6 text-stone-800">
    <p>Test fixture · Ukraine Security Assistance Initiative (USAI)</p>
    <h2 className="my-2 text-lg font-semibold">{finding.claim}</h2>
    <p>{finding.exception} {finding.limit}</p>
    {finding.evidence.map(({row,reason,offer,question,result,basis},i) => {
      const id = row.canonical_action_id;
      return <div key={id} className="mt-4">
        <p>{reason}</p>
        <ActionReceipt row={row} expanded={open === id} onToggle={() => setOpen(open === id ? null : id)} />
        {open === id && <nav aria-label={row.action_label} className="flex flex-wrap gap-x-4">
          {[[offer,"Offered text"],[question,"Recorded question"],[result,"Result"],
            [basis[0],i === 0 ? "Extension §1223" : "Program allocation"],
            [basis[1],i === 0 ? "Authority §1250" : "Terms §8148"]].map(([url,label]) =>
            <a className="source-link inline-flex min-h-11 items-center" key={url}
              href={url} target="_blank" rel="noreferrer">{label}</a>)}
        </nav>}
      </div>;
    })}
  </section>;
}

const root = createRoot(document.querySelector("main"));
window.selectFixture = index => root.render(<FindingMap key={index} finding={FIXTURES[index]} />);
window.selectFixture(0);
