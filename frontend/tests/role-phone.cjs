// Local component check only. Render static HTML, without an API or external navigation.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const babel = require("next/dist/compiled/babel/core");
const React = require("react");
const { renderToStaticMarkup } = require("react-dom/server");
const { chromium } = require("@playwright/test");
const postcss = require("postcss");
const tailwind = require("@tailwindcss/postcss");

const load = require.extensions[".js"];
require.extensions[".js"] = (module, file) => {
  if (file.includes("/node_modules/")) return load(module, file);
  const { code } = babel.transformSync(fs.readFileSync(file, "utf8"), {
    babelrc: false, configFile: false,
    presets: [[require("next/dist/compiled/babel/preset-env"), { targets: { node: "current" }, modules: "commonjs" }],
      [require("next/dist/compiled/babel/preset-react"), { runtime: "automatic" }]],
  });
  module._compile(code, file);
};
const Receipt = require("../components/ActionReceipt.js").default;
const Line = require("../components/VerifiedRoleLine.js").default;
const evidence = require("../lib/roleEvidence.mjs").default;
const { context, row, introduction, amendment, ruleRow, packageRow } = require("./role-fixtures.mjs");
const render = (component, props) => renderToStaticMarkup(React.createElement(component, props));
const props = { receiptContext: context, row, expanded: true };
const card = render(Receipt, props);
{
  const [pin] = require("../lib/overnightOffers.mjs").default;
  const fixture = require("./role-fixtures.mjs").partRow(75);
  const show = patch => render(Receipt, { ...props, row: { ...fixture, ...patch } });
  const bound = show({});
  assert.match(bound, /Committee of the Whole rejected the amendment/);
  for (const value of [pin.printing, pin.offer.source, pin.decision.source, "Jan 26, 2023", "Jan 27, 2023"]) {
    assert.ok(bound.includes(value), value);
  }
  assert.doesNotMatch(bound, /data-verified-role|vote-pill|data-offer-change/);
  assert.equal(show({ vote_context: { printed: 67 } }), show({ individual_offer: null }));
}
for (const pin of require("../lib/printedOffers.mjs").default) {
  const fixture = { ...row, canonical_action_id: pin.action, vote_date: pin.recorded,
    session: Number(pin.action.split(":")[2]), rollcall_number: Number(pin.action.split(":")[3]),
    source_url: pin.voteSources[0], final_result: "Agreed to",
    measure_reference: { congress: 118, type: "hr", number: Number(pin.parent.slice(5)) } };
  const bound = render(Receipt, { ...props, row: fixture });
  assert.ok(bound.includes("Amendment No. " + pin.printed + " · House Report " + pin.report + ", Part " + pin.part));
  assert.match(bound, /Committee of the Whole agreed to the amendment/);
  assert.doesNotMatch(bound, /data-verified-role|vote-pill|data-en-bloc|139 noes/);
  if (pin.offer?.reference) assert.ok(bound.includes(pin.offer.reference.source));
  if (!pin.offer) assert.doesNotMatch(bound, /blockquote|Text offered/);
  assert.equal(bound.replace(/<section data-amendment-stage=.*?<\/section>/s, ""),
    render(Receipt, { ...props, row: { ...fixture, individual_offer: null } }));
}
for (const pin of require("../lib/individualOffers.mjs").default) {
  const fixture = { ...row, canonical_action_id: pin.action, vote_date: pin.recorded,
    rollcall_number: Number(pin.action.split(":").at(-1)), source_url: pin.voteSources[0],
    measure_reference: { congress: 118, type: "hr", number: Number(pin.parent.slice(5)) },
    final_result: "Failed", plain_english_summary: "Original explanation." };
  const bound = render(Receipt, { ...props, row: fixture });
  const original = render(Receipt, { ...props, row: { ...fixture, individual_offer: null } });
  assert.equal(bound.replace(/<section data-amendment-stage=.*?<\/section>/s, ""), original);
  assert.match(bound, /Committee of the Whole rejected/);
  assert.doesNotMatch(bound, /data-en-bloc|data-verified-role|vote-pill/);
  assert.ok(bound.includes(pin.offer.text) && bound.includes(pin.decision.source));
  if (pin.report) assert.match(bound, /House Report 118-108, Part A/);
  else {
    assert.ok(bound.includes(pin.printing));
    assert.doesNotMatch(bound, /House Report/);
  }
}
for (const pin of require("../lib/enBloc.mjs").default) {
  const fixture = packageRow(Number(pin.roll.slice(4)));
  const show = (row) => render(Receipt, { expanded: true, row,
    receiptContext: { ...context, scope: "all" } });
  const bound = show(fixture);
  const original = show({ ...fixture, en_bloc: null });
  assert.equal(bound.replace(/<section data-en-bloc=.*?<\/section>/s, ""), original);
  assert.equal(bound.match(/data-en-bloc=/g)?.length, 1);
  assert.doesNotMatch(bound, /vote-pill|data-verified-role|blockquote|data-amendment-stage/);
  assert.ok(bound.includes('data-component-numbers="">' + pin.componentNumbers.join(", ") + '</p>'));
  for (const number of pin.textHolds) {
    assert.equal(show({ ...fixture, en_bloc: { ...pin, component: { number, text: "unsupported" } } }), original);
  }
  const earlier = show({ ...fixture, en_bloc: { ...pin, later: null } });
  assert.match(earlier, /data-en-bloc/);
  assert.doesNotMatch(earlier, /data-en-gros/);
}
for (const roll of [293, 188, 40, 123]) {
  const fixture = ruleRow(roll);
  const show = (row) => render(Receipt, { expanded: true, row,
    receiptContext: { ...context, scope: "all" } });
  const bound = show(fixture);
  const original = show({ ...fixture, rule_bridge: null });
  assert.match(bound, /data-rule-bridge/);
  assert.match(bound, /Original explanation of the amendment/);
  assert.doesNotMatch(bound, /vote-pill|data-verified-role|data-amendment-stage/);
  assert.equal(bound.replace(/<section data-rule-bridge=.*?<\/section>/s, ""), original);
  assert.equal(show({ ...fixture, rule_bridge: { effect: "passage" } }), original);
  assert.ok(bound.includes(roll === 123 ? "Rule rejected" : "Rule adopted"));
}
// An exact role can survive without any member vote.
assert.match(card, /Individual vote not shown/);
assert.doesNotMatch(card, /vote-pill|How .*? voted|, Recorded"/);
// The roll-call API has no voice method flag. Preserve an explicit procedure
// from supplied copy, without inferring it from an empty mark or chamber result.
const procedure = { chamber: "house", action_label: "Fixture motion", vote_date: "2025-01-01",
  question: "The House agreed by voice vote. No individual votes were recorded." };
const voice = render(Receipt, { row: procedure, expanded: true });
assert.ok(voice.includes(procedure.question));
assert.match(voice, /Individual vote not shown/);
assert.doesNotMatch(voice, /vote-pill|How .*? voted|Not Voting|data-verified-role/);
for (const value of [undefined, null, "", " ", "unknown", "Recorded", "None", "sponsor", "voice_vote"]) {
  const missing = render(Receipt, { expanded: true, row: {
    action_label: "Fixture motion", vote_date: procedure.vote_date, position: value,
    chamber: "house", final_result: "Passed",
  } });
  assert.match(missing, /Individual vote not shown/);
  assert.match(missing, /Passed in the House/);
  assert.doesNotMatch(missing, /voice vote|vote-pill|How .*? voted|, Recorded"|Not Voting/);
}
const fallback = render(Receipt, { ...props, receiptContext: { ...context, evidenceMemberId: null } });
assert.equal(card.replace(/<p [^>]*data-verified-role="sponsor".*?<\/p>/, ""), fallback);
assert.equal(render(Receipt, { ...props, expanded: false }).includes("data-verified-role"), false);
const stageProps = { ...props, receiptContext: { ...context, scope: "119" }, row: amendment(231) };
const stageCard = render(Receipt, stageProps);
assert.ok(stageCard.includes("data-amendment-stage"));
assert.ok(!stageCard.includes("data-verified-role"));
assert.equal(stageCard.replace(/<section data-amendment-stage=.*?<\/section>/s, ""),
  render(Receipt, { ...stageProps, receiptContext: { ...stageProps.receiptContext, evidenceMemberId: null } }));
assert.ok(!render(Receipt, { ...stageProps, expanded: false }).includes("data-amendment-stage"));
// A stage conflict removes only the extra detail, never the producer's
// original reader wording. No member positions are present in this fixture.
const original = { canonical_action_id: stageProps.row.canonical_action_id,
  exact_action_meaning: "Original reviewed explanation.", policy_question: "Original question?",
  vote_sources: [{ url: stageProps.row.source_url }] };
const reviewed = (changes) => render(Receipt, { ...stageProps, row: { ...stageProps.row,
  governed_receipt_projection: { ...original, ...changes } } });
const compatible = reviewed({});
assert.ok(compatible.includes("Original reviewed explanation.") && compatible.includes("data-amendment-stage"));
for (const changes of [{ stage: "EH" }, { question: "On Passage" }, { rollcall_number: 232 }]) {
  assert.equal(reviewed(changes), compatible.replace(/<section data-amendment-stage=.*?<\/section>/s, ""));
}
const pending = render(Receipt, { ...stageProps, row: { ...amendment(231), vote_result: "pending" } });
assert.ok(pending.includes("Text offered") && !pending.includes("Committee of the Whole rejected"));
const other = { ...context, evidenceMemberId: "leg_valerie_p_foushee", legislatorId: "leg_valerie_p_foushee", memberBioguideId: "F000477" };
assert.equal(render(Receipt, { ...props, receiptContext: other }).includes("data-verified-role"), false);
const introductions = evidence.filter((x) => x.stage === "IH").map((x) => render(Line, {
  context: { ...context, scope: "119" }, row: introduction(x), kind: "introduction",
})).join("");

async function check() {
  const from = path.resolve("app/globals.css");
  const css = await postcss([tailwind()]).process(fs.readFileSync(from, "utf8"), { from });
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
  try {
    const page = await browser.newPage({ viewport: { width: 320, height: 680 }, offline: true });
    await page.setContent('<meta name="viewport" content="width=device-width"><style>'+css.css+'</style>'+card+introductions);
    const lines = page.locator("[data-verified-role]");
    assert.deepEqual(await lines.allTextContents(), [
      "Sponsor of H.Amdt. 484 · Presented on the House floor (H4835) · Sep 28, 2023",
      "Sponsor of H.Con.Res. 38 · At House introduction · Jun 17, 2025",
      "Cosponsor of H.Con.Res. 68 · At House introduction · Jan 7, 2026",
    ]);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 320);
    assert.equal(await lines.evaluateAll((nodes) => nodes.every((n) =>
      n.scrollWidth <= n.clientWidth && n.offsetHeight > 0 && n.getBoundingClientRect().right <= 320)), true);
    assert.deepEqual(await lines.locator("a").evaluateAll((links) => links.map((link) => link.href)),
      evidence.flatMap((x) => [x.source, x.presentation].filter(Boolean)));
    const { controls, pins, project } = require("./area-controls.mjs");
    const owner = { id: "fixture", token: "A" };
    const s5 = project(owner, controls[3], pins(owner, controls[3]));
    const floor = require("../../checkpoints/area-audit/s5.json").floor.url;
    const later = require("../../checkpoints/area-audit/s5-passage.json").enrolled.url;
    const show = async patch => {
      const markup = render(Receipt, { ...props, receiptContext: { ...context, scope: "119" },
        row: { ...s5, source_basis: [later], ...patch } });
      await page.setContent('<meta name="viewport" content="width=device-width"><style>'+css.css+'</style>'+markup);
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), page.viewportSize().width);
      return page.locator('a[target="_blank"]').evaluateAll(nodes => nodes.map(n => n.href));
    };
    assert.deepEqual(await show({}), [s5.source_url, floor, later]);
    assert.equal(await page.getByText("S. 5 · House floor copy of the Senate text").isVisible(), true);
    assert.equal(await page.getByText("S. 5 · Enrolled after House passage").isVisible(), true);
    assert.deepEqual(await show({ source_basis: [] }), [s5.source_url]);
    assert.deepEqual(await show({ vote_context: { rollcall_number: 22 } }), [s5.source_url]);
    const education = project(owner, controls[0], pins(owner, controls[0]));
    const adjacent = require("../../checkpoints/area-audit/house-passage.json")[83].rejected.clerk.url;
    assert.deepEqual(await show(education), [education.source_url, controls[0].text]);
    assert.deepEqual(await show({ ...education, source_url: adjacent }), [controls[0].text]);
    assert.equal(await page.getByText(education.plain_english_summary, { exact: true }).isVisible(), true);
    const pinsBySource = require("../lib/passageExcerpts.mjs").default;
    for (const width of [320, 360]) {
      const height = width === 320 ? 720 : 780;
      await page.setViewportSize({ width, height });
      const { partRow } = require("./role-fixtures.mjs");
      const replacement = require("../lib/roll487Offer.mjs").replacement;
      const insertion = require("../lib/offerChanges.mjs").default.find(x => x.operation === "insert");
      const substitute = { ...row, action_label: "Prove It Act of 2024", vote_type: "amendment",
        canonical_action_id: replacement.action, session: 2, rollcall_number: 487,
        vote_date: "2024-12-05", measure_reference: { congress: 118, type: "hr", number: 7198 },
        source_url: "https://clerk.house.gov/Votes/2024487", final_result: "Failed" };
      for (const [fixture, pin, label, result] of [
        [substitute, replacement, "whole-bill replacement", "The House rejected the amendment"],
        [partRow(144), insertion, "Targeted addition", "Committee of the Whole agreed to the amendment"],
      ]) {
        const display = patch => render(Receipt, { ...props, receiptContext: { ...context, issue: null },
          row: { ...fixture, ...patch } });
        const markup = display({});
        await page.setContent('<meta name="viewport" content="width=device-width"><style>'+css.css+'</style>'+markup);
        const panel = page.locator("[data-amendment-stage]");
        assert.ok((await panel.innerText()).includes(result));
        assert.ok((await panel.innerText()).includes(label));
        assert.equal(await panel.locator("[data-offer-change] a").getAttribute("href"), pin.source);
        if (pin === replacement) {
          const limit = panel.locator("[data-replacement-limit]");
          assert.match(await limit.innerText(), /whole replacement.*final passage.*became law.*training alone/);
          const bounds = await limit.boundingBox();
          assert.ok(bounds.height > 0 && bounds.y >= 0 && bounds.y + bounds.height <= height);
          assert.equal(await page.evaluate(() => window.scrollY), 0);
          for (const [label, href] of [["Official vote", fixture.source_url],
            ["Congressional Record, H6397", pin.decision.source],
            ["Result, H6398", pin.decision.resultSource], ["Daily Digest · Roll 487", pin.digestSource]]) {
            const link = page.getByRole("link", {name:label, exact:true});
            assert.equal(await link.getAttribute("href"), href);
            const box = await link.boundingBox();
            assert.ok(box.y >= 0 && box.y + box.height <= height && box.x >= 0 && box.x + box.width <= width, label);
          }
          console.log(width, height, "limit bottom", bounds.y + bounds.height);
          // Only this bare, mark-free static receipt is pinned. Never include the
          // surrounding app bundle or regenerate the digest without reviewing the HTML.
          const matchesReceipt = html => require("node:crypto").createHash("sha256").update(html).digest("hex")
            === "4cf5b52a1b98febd25256eec8eb0952c5bf2d1a733182835b7e7a39760f6f34f";
          assert.ok(matchesReceipt(markup));
          await require("./standalone-receipt.cjs")(browser, page, width, height);
          assert.ok(!matchesReceipt(markup + '<span hidden>synthetic owner</span>'));
          assert.ok(!matchesReceipt(markup.replace(fixture.source_url, fixture.source_url + "?redirect=1")));
          assert.deepEqual(await page.locator("article a").evaluateAll(links => links.map(link => link.href)),
            [fixture.source_url, pin.decision.source, pin.decision.resultSource, pin.digestSource,
              pin.source, pin.offer.source]);
          assert.equal(await page.locator("article :is(script,form,iframe,object,embed,[src],[srcset],[ping],[download])").count(), 0);
          assert.doesNotMatch(markup, /leg_|data-verified-role|vote-pill|M001184/);
          const digest = page.locator("[data-digest-result]");
          const summary = digest.locator("summary");
          const vote = page.getByRole("link", { name:"Official vote", exact:true });
          assert.match(await summary.ariaSnapshot(), /Read result offline · Daily Digest/);
          const labelBox = await summary.boundingBox();
          assert.ok(labelBox.y >= 0 && labelBox.y + labelBox.height <= (await vote.boundingBox()).y);
          const excerpt = digest.locator("blockquote");
          assert.equal(await excerpt.isVisible(), false);
          await digest.locator("summary").press("Enter");
          assert.equal(await excerpt.isVisible(), true);
          assert.equal(await excerpt.textContent(), pin.digestResult);
          assert.equal(await excerpt.getAttribute("cite"), pin.digestSource);
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
          await digest.locator("summary").press("Space");
          assert.equal(await excerpt.isVisible(), false);
          for (const bad of [{digestSource:""}, {digestSource:pin.source}, {digestResult:"Roll No. 489"}]) {
            assert.equal(display({offer_change:{...pin,...bad}}), display({offer_change:null}));
          }
          await page.keyboard.press("Tab");
          assert.equal(await vote.evaluate(el => el === document.activeElement), true);
          for (const bad of [{question:"On Passage"}, {rollcall_number:488}, {bill_version:"EH"},
            {source_url:null}, {source_url:"https://clerk.house.gov/Votes/2024488"},
            {interpretation_status:"ambiguous"}, {vote_context:{interpretation_status:"insufficient_evidence"}},
            {governed_receipt_control:{status:"noncounting_control"}}]) {
            assert.doesNotMatch(display(bad), /data-digest-result/);
          }
        } else assert.equal(await page.locator("[data-digest-result]").count(), 0);
        const offered = panel.locator("details").filter({hasText:"Text offered"});
        await offered.locator("summary").click();
        assert.equal(await offered.locator("blockquote").textContent(), pin.offer.text);
        assert.equal(await panel.locator("details a").first().getAttribute("href"), pin.offer.source);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
        if (pin === replacement) {
          const long = display({action_label:"Prove It Act of 2024 · Amendment No. 1 to H.R. 7198 (118th Congress)"});
          await page.setContent('<meta name="viewport" content="width=device-width"><style>'+css.css+'</style>'+long);
          const caveat = await page.locator("[data-replacement-limit]").boundingBox();
          assert.ok(caveat.y >= 0 && caveat.y + caveat.height <= height);
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
        }
        const fallback = display({offer_change:null});
        assert.match(fallback,/Text offered/);
        assert.doesNotMatch(fallback,/data-offer-change/);
        assert.equal(display({vote_context:{offer_change:{...pin, wording:"changed"}}}), fallback);
      }
      await show({source_basis:[later]});
      assert.equal(await page.locator("[data-detainer-scope]").count(), 0);
      assert.equal(await page.locator("[data-passage-scope]").count(), 0);
      for (const bad of [{final_result:undefined}, {question:"On Motion to Commit"},
        {vote_context:{stage:"ENR"}}, {vote_context:{rollcall_number:22}}, {bill_version:"ENR"}]) {
        await show({...s5, ...bad});
        assert.equal(await page.locator("[data-passage-scope]").count(),0);
      }
      for (const pin of pinsBySource) {
        if (pin.roll === 220) {
          const { inspectionRow } = require("./role-fixtures.mjs");
          const held = render(Receipt, {...props, row:{...inspectionRow, raw_evidence:{
            source_basis:[{url:pin.release, date:"2025-05-21"}],
          }}});
          assert.doesNotMatch(held, /data-event="release"|2026-05-21|released May/);
          assert.match(held, /data-event="visit"/);
          assert.match(held, /data-event="enactment"/);
          const markup = render(Receipt, {...props, row:inspectionRow});
          await page.setContent('<meta name="viewport" content="width=device-width"><style>'+css.css+'</style>'+markup);
          const panel = page.locator("[data-passage]");
          await panel.locator("summary").click();
          await panel.evaluate(el => el.scrollIntoView({block:"start"}));
          const detail = panel.locator("[data-follow-up]");
          assert.match(await detail.innerText(), /six months from completion[\s\S]*60 days from report issuance[\s\S]*90 days.*funding[\s\S]*USP Canaan[\s\S]*cannot establish deadline compliance/);
          assert.deepEqual(await panel.locator("blockquote p").allTextContents(), pin.paragraphs);
          assert.deepEqual(await page.locator('a[target="_blank"]').evaluateAll(nodes => nodes.map(n => n.href)),
            [inspectionRow.source_url, pin.source, pin.law, pin.report, pin.release]);
          assert.deepEqual(await detail.locator("time").evaluateAll(nodes => nodes.map(el => el.dateTime)),
            ["2024-07-25", "2025-06-02", "2025-06-05", "2026-05-21"]);
          const box = await detail.boundingBox();
          assert.ok(box.y >= 0 && box.y + box.height <= height, JSON.stringify(box));
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
          await page.evaluate(() => window.scrollTo(0, 0));
          continue;
        }
        const c = controls.find(item => item.roll === pin.roll);
        const patch = { ...project(owner, c, pins(owner, c)), source_basis: [pin.source] };
        assert.deepEqual(await show(patch), [c.clerk, pin.source, ...(pin.events || []).map(e => e.url)]);
        const scopeLine = page.locator("[data-passage-scope]");
        assert.equal(await scopeLine.count(), pin.roll === 23 ? 1 : 0);
        if (pin.roll === 23) assert.match(await scopeLine.innerText(), /passed S. 5 as a whole/);
        const details = page.locator("[data-passage]");
        assert.equal(await details.count(), 1);
        assert.equal(await details.locator("blockquote").isVisible(), false);
        await details.locator("summary").click();
        const quote = details.locator("blockquote");
        assert.equal(await quote.isVisible(), true);
        assert.deepEqual(await quote.locator("p").allTextContents(), pin.paragraphs);
        const custody = details.locator("[data-detainer-scope]");
        assert.equal(await custody.count(), pin.roll === 23 ? 1 : 0);
        if (pin.roll === 23) {
          assert.match(await custody.innerText(), /both the inadmissibility and offense.*without a conviction.*not already detaining/);
          await details.evaluate(el => el.scrollIntoView({ block: "start" }));
          const bounds = await custody.boundingBox();
          assert.ok(bounds.y >= 0 && bounds.y + bounds.height <= height);
        }
        const limit = details.locator("[data-authorization]");
        assert.equal(await limit.count(), pin.roll === 151 ? 1 : 0);
        if (pin.roll === 151) {
          assert.equal(await limit.innerText(), pin.authorization);
          assert.equal(await details.locator("[data-event]").count(), 1);
          const enacted = details.locator('[data-event="enactment"]');
          assert.equal(await enacted.locator("time").getAttribute("datetime"), "2025-12-01");
          assert.match(await enacted.innerText(), /Public Law 119-44.*FY2026–30/);
          assert.match(pin.authorization, /would authorize .505,579,000 each fiscal year from 2026 through 2030/);
          assert.match(pin.authorization, /does not show whether Congress appropriated funds/);
          // Static markup has no React onToggle. Check fit at its target scroll position.
          await details.evaluate(el => el.scrollIntoView({ block: "start" }));
          const bounds = await limit.boundingBox();
          const last = await enacted.boundingBox();
          assert.ok(bounds.y >= 0 && last.y + last.height <= height);
        }
        const box = await quote.boundingBox();
        assert.ok(box.x >= 0 && box.x + box.width <= width);
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
        assert.deepEqual(await show({ ...patch, interpretation_status: "ambiguous" }), [c.clerk, pin.source]);
        assert.equal(await details.count(), 0);
        assert.equal(await scopeLine.count(), 0);
      }
    }
    console.log("320px and 360px static excerpt content and horizontal fit passed");
    console.log("320px Education passage rejected the adjacent amendment link");
    console.log("320px Roll 23 source stages and withheld links passed");
    console.log("320px expanded receipt and two separate IH line fixtures passed");
  } finally {
    await browser.close();
  }
}
check().catch((err) => { console.error(err); process.exitCode = 1; });
