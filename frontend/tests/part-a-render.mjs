// Bundle in an isolated test directory with the automatic JSX runtime.
import assert from "node:assert/strict";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import Detail from "../components/AmendmentStageDetail.js";
import { scope, example } from "./part-a.test.mjs";
import { context, partRow } from "./role-fixtures.mjs";
import pin from "../lib/partAOffer.mjs";

function render(context, row) {
  return renderToStaticMarkup(createElement(Detail, {context, row}));
}
const html = render(scope, example);
assert.match(html, /The House agreed to the amendment/);
assert.doesNotMatch(html, /Committee of the Whole/);
for (const url of [pin.offer.source, pin.decision.source, pin.decision.resultSource]) {
  assert.ok(html.includes('href="' + url + '"'));
}
assert.equal(render(scope, {...example, bill_version:"EH"}), "");
assert.equal(render(scope, {...example, measure_id:"119hr2262"}), "");
assert.match(render(context, partRow(75)), /The Committee of the Whole rejected/);

import { substitute } from "./roll487.test.mjs";
import replacement from "../lib/roll487Offer.mjs";
const rejected = render(context, substitute);
assert.match(rejected, /The House rejected the amendment/);
assert.match(rejected, /Strike all after the enacting clause/);
for (const url of [replacement.offer.source, replacement.decision.source, replacement.decision.resultSource]) {
  assert.ok(rejected.includes('href="' + url + '"'));
}
assert.equal(render(context, {...substitute, part:"A"}), "");
