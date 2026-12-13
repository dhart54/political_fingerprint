// Synthetic profile associations only. No reviewed register, ballot or role.
// Source controls: checkpoints/{area-audit/{s5.json,area_audit.py},stripped/health.json}
// and https://repcloakroom.house.gov/floor/thursday-march-27th-2025/ (roll 83).
import assert from "node:assert/strict";
import { isDeepStrictEqual } from "node:util";
import { chromium, expect } from "@playwright/test";

const people = [
  ["leg_thomas_massie", "M001184", "Thomas Massie", "KY", "Alpha"],
  ["leg_valerie_p_foushee", "F000477", "Valerie Foushee", "NC", "Beta"],
].map(([id, bioguide_id, name_display, state, token]) =>
  ({ id, bioguide_id, name_display, state, token, chamber: "house" }));
const controls = [
  ["EDUCATION_WORKFORCE", "Education", 83, "03-27", "hr", 1048, "eh",
    "House text §2 would revise how colleges report foreign gifts and contracts.",
    "Passage alone does not show whether a college filed a disclosure."],
  ["HEALTH_SOCIAL", "Health", 151, "06-04", "hr", 2483, "eh",
    "House text §103(a)(1)(B) would replace “opioids” with “substances causing overdose” in one prevention provision.",
    "Passage alone does not show whether services were delivered."],
  ["JUSTICE_PUBLIC_SAFETY", "Justice", 33, "02-06", "hr", 27, "eh",
    "House text §2 would place fentanyl-related substances in Schedule I.",
    "House passage alone did not enact the bill."],
  ["IMMIGRATION_BORDER", "Immigration", 23, "01-22", "s", 5, "es",
    "Senate text §2 would require a detainer for people meeting listed inadmissibility and offense conditions, including certain arrests.",
    "The House result does not establish any individual detention."],
].map(([domain, label, roll, day, type, number, version, change, caveat]) => {
  const stage = "BILLS-119" + type + number + version;
  return { domain, label, roll, change, caveat, stage,
    text: "https://www.govinfo.gov/content/pkg/" + stage + "/html/" + stage + ".htm",
    clerk: "https://clerk.house.gov/Votes/2025" + roll,
    action: { canonical_action_id: "house:119:1:" + roll, chamber: "house", session: 1,
      congress: 119, rollcall_number: roll, vote_date: "2025-" + day, question: "On Passage",
      measure_reference: { congress: 119, type, number } } };
});

// Test producer only. Match each field against its own source and identity.
// A failed text join leaves the independent House outcome available and vice versa.
function pins(p, c) {
  const key = { owner: p.id, domain: c.domain, action: c.action };
  return {
    proposal: { ...key, stage: c.stage, url: c.text, value: c.change },
    result: { ...key, stage: "House passage", url: c.clerk, value: "Passed" },
    limit: { ...key, stage: "House passage", url: c.clerk, value: c.caveat },
  };
}
function project(p, c, input) {
  const expected = pins(p, c);
  const valid = (key) => isDeepStrictEqual(expected[key], input[key]);
  return { ...c.action, action_label: "Fixture " + p.token + " " + c.label,
    ...(valid("proposal") ? { plain_english_summary: c.change,
      source_basis: [{ label: "Bill or amendment text", url: c.text }] }
      : { interpretation_status: "insufficient_evidence" }),
    ...(valid("result") ? { final_result: "Passed", source_url: c.clerk } : {}),
    ...(valid("limit") ? { uncertainty_note: c.caveat } : {}),
  };
}

const origin = "http://127.0.0.1:3197";
const api = "http://127.0.0.1:3198";
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
// Only the anonymous mode supplies synthetic positions, never to real profiles.
const labels = ["Yea", "Nay", "Present", "Not Voting"];
function syntheticResponse(c, known) {
  const i = controls.indexOf(c);
  if (!known) return [{}, { position: null }, { position: "unknown" }, { position: " " }][i];
  return i % 2 ? { governed_receipt_projection: { member_action: labels[i] } }
    : { position: labels[i].toLowerCase() };
}
async function run(start, other, width, synthetic = false) {
  const profiles = [start, other];
  const context = await browser.newContext({ viewport: { width, height: 780 },
    isMobile: true, hasTouch: true, reducedMotion: "reduce", serviceWorkers: "block" });
  const page = await context.newPage();
  const errors = [], visits = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await context.route("**/*", async route => {
    const u = new URL(route.request().url());
    if (u.origin === origin) return route.continue();
    if (controls.some(c => [c.text, c.clerk].includes(u.href))) {
      visits.push(u.href);
      return route.fulfill({ contentType: "text/html", body: "<p>Offline source stub</p>" });
    }
    const reply = json => route.fulfill({ json, headers: { "access-control-allow-origin": origin } });
    if (u.origin === api) {
      if (u.pathname === "/legislators/search") return reply({ results:
        profiles.filter(p => p.name_display.endsWith(u.searchParams.get("q"))) });
      const [, prefix, id, resource, domain, suffix] = u.pathname.split("/");
      const p = profiles.find(x => x.id === id);
      const base = { legislator_id: id, scope: u.searchParams.get("scope") || "all" };
      if (prefix === "legislators" && p) {
        if (resource === "profile") return reply(p);
        if (resource === "editorial-presentations") return reply({ ...base, presentations: [] });
        if (resource === "positions" && !domain) return reply({ ...base,
          positions: controls.map(c => ({ domain: c.domain, total_votes: 1 })) });
        const c = controls.find(x => x.domain === domain);
        if (resource === "positions" && c && suffix === "evidence") {
          const input = structuredClone(pins(p, c));
          if (p === other) {
            if (c.roll === 83) input.proposal.owner = start.id;
            if (c.roll === 151) input.result.url = controls[0].clerk;
            if (c.roll === 33) delete input.limit;
            if (c.roll === 23) input.proposal.stage = "BILLS-119hr29eh";
          }
          const row = project(p, c, input);
          if (synthetic) Object.assign(row, syntheticResponse(c, p === start));
          return reply({ ...base, domain, evidence: [row] });
        }
      }
    }
    errors.push(u.pathname);
    return route.abort();
  });
  const button = name => page.getByRole("button", { name });
  async function select(p) {
    await page.getByLabel("Search by name", { exact: true }).fill(p.name_display.split(" ").at(-1));
    await button("Search names").tap();
    await button(new RegExp("Select " + p.name_display)).tap();
    await expect(page.locator("#representative-name")).toHaveText(p.name_display);
  }
  try {
    await page.goto(origin);
    await select(start);
    for (const p of [start, other]) {
      if (p === other) {
        await button("Switch representative").tap();
        await select(other);
      }
      for (const c of controls) {
        await button(new RegExp("Browse vote record for " + c.label)).tap();
        const name = "Fixture " + p.token + " " + c.label;
        const expected = synthetic && p === start ? labels[controls.indexOf(c)] : "";
        const summary = button(new RegExp("Expand .*" + name));
        const accessibleEnd = new RegExp(", " + (expected || "Individual vote not shown") + "$");
        await expect(summary).toHaveAccessibleName(accessibleEnd);
        await summary.tap({ timeout: 6000 });
        const card = page.locator('article[data-canonical-action-id="' + c.action.canonical_action_id + '"]');
        const link = card.getByText("Link to this vote", { exact: true });
        await expect(link).toBeVisible();
        const url = new URL(await link.getAttribute("href"), origin);
        assert.equal(url.origin, origin);
        assert.equal(url.searchParams.get("representative"), p.id);
        assert.equal(url.searchParams.get("issue"), c.domain);
        assert.equal(url.hash, "#action-receipt-house-119-1-" + c.roll);
        const textOK = p === start || ![83, 23].includes(c.roll);
        const outcomeOK = p === start || c.roll !== 151;
        const check = async () => {
          await expect(link).toBeVisible();
          await expect(card).toContainText(name);
          await expect(card.locator(":scope > button")).toHaveAccessibleName(accessibleEnd);
          const how = card.getByRole("heading", { name: /^How .* voted$/ });
          const pills = card.locator(".vote-pill");
          if (expected) {
            await expect(how).toHaveText("How " + p.name_display + " voted");
            await expect(pills).toHaveText([expected, expected]);
            await expect(card).not.toContainText("Individual vote not shown");
          } else {
            await expect(how).toHaveCount(0);
            await expect(pills).toHaveCount(0);
            await expect(card.getByText("Individual vote not shown", { exact: true })).toHaveCount(1);
          }
          await expect(page.locator("body")).not.toContainText("Fixture " + (p === start ? other : start).token);
          await expect(page.locator("[data-verified-role]")).toHaveCount(0);
          for (const [value, valid] of [[c.change, textOK], [c.caveat, p === start || c.roll !== 33],
            ["Passed in the House", outcomeOK], ["Unresolved evidence", !textOK]]) {
            if (valid) await expect(card).toContainText(value);
            else await expect(card).not.toContainText(value);
          }
          for (const x of controls) if (x !== c) await expect(card).not.toContainText(x.change);
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
          assert.deepEqual((await card.locator('a[target="_blank"]').evaluateAll(nodes =>
            nodes.map(n => n.href))).sort(), [textOK && c.text, outcomeOK && c.clerk].filter(Boolean).sort());
        };
        await check();
        await page.goto("about:blank");
        await page.goto(url.href);
        await expect(card.locator(":scope > button")).toBeInViewport();
        await check();
        if (p === start) for (const target of [c.text, c.clerk]) {
          const anchor = card.locator('a[href="' + target + '"]');
          const [popup] = await Promise.all([page.waitForEvent("popup"), anchor.tap()]);
          await expect(popup).toHaveURL(target);
          await expect(popup.locator("p")).toHaveText("Offline source stub");
          await popup.close();
        }
        console.log(width, expected || "withheld", p.token, c.label, p === start ? "complete fixture" : "partial fixture", "reopened");
      }
    }
    assert.deepEqual(visits, controls.flatMap(c => [c.text, c.clerk]));
    assert.deepEqual(errors, []);
  } catch (error) {
    console.error((await page.locator("body").innerText()).slice(-1000), errors);
    throw error;
  } finally { await context.close(); }
}
try {
  const anonymous = people.map(({ token }) => ({
    id: "leg_fixture_" + token.toLowerCase(), name_display: "Fixture " + token, chamber: "house", token,
  }));
  for (const [i, width] of [320, 360].entries()) {
    await run(people[i], people[1 - i], width);
    await run(anonymous[i], anonymous[1 - i], width, true);
  }
} finally { await browser.close(); }
