// Local navigation instrumentation only. No human score or response capture.
import assert from "node:assert/strict";
import { createInterface } from "node:readline/promises";
import { chromium, expect } from "@playwright/test";
import { controls, pins, project } from "./area-controls.mjs";

const root = "http://127.0.0.1:3197";
const api = "http://127.0.0.1:3198";
const profile = { id: "leg_fixture_alpha", token: "Alpha", chamber: "house", name_display: "Fixture Alpha" };
const variants = ["Education", "Health", "Justice and Public Safety", "Immigration"];
const slot = process.env.COLD_SLOT;
if (slot) assert.ok(/^[A-D]$/.test(slot) && process.stdin.isTTY, "Use one slot A-D in an interactive terminal");
const limit = 60000;
const timely = ms => Number.isFinite(ms) && ms >= 0 && ms <= limit;
assert.deepEqual([-1, 0, 59999, 60000, 60000.01, NaN].map(timely), [false, true, true, true, false, false]);
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined, headless: !slot });

async function run(i) {
  const c = controls[i];
  assert.ok(variants[i].startsWith(c.label));
  const context = await browser.newContext({ viewport: { width: 360, height: 780 },
    isMobile: true, hasTouch: true, reducedMotion: "reduce", serviceWorkers: "block" });
  const page = await context.newPage();
  const events = [], faults = [];
  const sources = new Set(controls.flatMap(x => [x.text, x.clerk]));
  let start, timer, terminal;
  const log = (kind, value) => {
    const ms = performance.now() - start;
    if (timely(ms)) events.push({ ms: Math.ceil(ms), kind, value });
  };
  page.on("pageerror", () => faults.push("client"));
  page.on("framenavigated", frame => {
    if (frame === page.mainFrame() && frame.url().startsWith(root + "/")) log("route", frame.url().slice(root.length));
  });
  // Observe native expansion, including keyboard activation. Never log search input.
  await page.exposeFunction("receiptOpened", id => {
    if (controls.some(x => x.action.canonical_action_id === id)) log("expanded", id);
  });
  await page.addInitScript(() => {
    new MutationObserver(changes => {
      for (const { target } of changes) {
        if (target.matches('article[data-canonical-action-id] > button[aria-expanded="true"]')) {
          window.receiptOpened(target.parentElement.dataset.canonicalActionId);
        }
      }
    }).observe(document, { subtree: true, attributeFilter: ["aria-expanded"] });
  });
  context.on("page", popup => popup.on("domcontentloaded", () => {
    if (sources.has(popup.url())) log("stub-loaded", popup.url());
  }));
  await context.route("**/*", route => {
    const u = new URL(route.request().url());
    if (u.origin === root) {
      if (route.request().isNavigationRequest()) log("local-document", u.pathname);
      return route.continue();
    }
    if (sources.has(u.href)) return route.fulfill({ contentType: "text/html",
      body: "<p>Offline practice link. No external document loaded.</p>" });
    const reply = json => route.fulfill({ json, headers: { "access-control-allow-origin": root } });
    if (u.origin === api) {
      if (u.pathname === "/legislators/search") {
        const query = (u.searchParams.get("q") || "").trim().toLowerCase();
        return reply({ results: query && profile.name_display.toLowerCase().includes(query) ? [profile] : [] });
      }
      const base = { legislator_id: profile.id, scope: u.searchParams.get("scope") || "all" };
      const prefix = "/legislators/" + profile.id + "/";
      if (u.pathname === prefix + "profile") return reply(profile);
      if (u.pathname === prefix + "editorial-presentations") return reply({ ...base, presentations: [] });
      if (u.pathname === prefix + "positions") return reply({ ...base,
        positions: controls.map(x => ({ domain: x.domain, total_votes: base.scope === "118" ? 0 : 1 })) });
      const item = controls.find(x => u.pathname === prefix + "positions/" + x.domain + "/evidence");
      if (item) {
        const row = project(profile, item, pins(profile, item));
        assert.ok(!("position" in row || "governed_receipt_projection" in row));
        return reply({ ...base, domain: item.domain, evidence: base.scope === "118" ? [] : [row] });
      }
    }
    faults.push("blocked");
    return route.abort();
  });

  async function navigate() {
    await page.goto(root + "/");
    const button = name => page.getByRole("button", { name });
    await page.getByLabel("Search by name", { exact: true }).fill("Alpha");
    await button("Search names").tap();
    await button(/Select Fixture Alpha/).tap();
    await expect(page.locator("#representative-name")).toHaveText(profile.name_display);
    await button(new RegExp("Browse vote record for " + c.label)).tap();
    await button(new RegExp("Expand .*Fixture Alpha " + c.label)).tap();
    const card = page.locator('article[data-canonical-action-id="' + c.action.canonical_action_id + '"]');
    for (const phrase of [c.change, c.caveat, "Passed in the House", "Individual vote not shown"]) {
      await expect(card).toContainText(phrase);
    }
    await expect(card.locator(".vote-pill, [data-verified-role]")).toHaveCount(0);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
    const link = card.getByRole("link", { name: /Bill or amendment text/i });
    await expect(link).toHaveAttribute("href", c.text);
    await expect(card.getByRole("link", { name: /Official vote/i })).toHaveAttribute("href", c.clerk);
    const [popup] = await Promise.all([page.waitForEvent("popup"), link.tap()]);
    await expect(popup).toHaveURL(c.text);
    await expect(popup.locator("p")).toHaveText("Offline practice link. No external document loaded.");
    return "automation-ended";
  }

  try {
    if (slot) {
      terminal = createInterface({ input: process.stdin, output: process.stdout });
      await terminal.question("Operator only. Enter to start the timed practice task. ");
    }
    const utc = new Date().toISOString();
    start = performance.now();
    const deadline = new Promise(resolve => {
      timer = setTimeout(() => resolve("cutoff"), limit);
    });
    const practice = async () => {
      console.log("In the practice record for Fixture Alpha, find an action about " + variants[i] +
        ". Explain what would change, what the House decided, what you can tell about the individual's vote," +
        " and one limit on the conclusion. Open the official text supporting the change.");
      const stop = terminal.question("Enter when finished. ");
      await page.goto(root + "/");
      await stop;
      return "operator-ended";
    };
    const end = await Promise.race([deadline, slot ? practice() : navigate()]);
    const elapsed = performance.now() - start;
    const state = timely(elapsed) ? end : "cutoff";
    console.log(JSON.stringify({ slot: "ABCD"[i], automation: !slot, utc, width: 360, height: 780,
      limit, state, elapsedMs: Math.ceil(elapsed), events, faults, comprehension: null }));
    if (!slot) {
      assert.equal(state, "automation-ended");
      assert.deepEqual(faults, []);
      const profilePath = "/?representative=" + profile.id;
      // Next can replace history with the identical URL. Retain every raw event,
      // collapse only consecutive identical history events for path comparison.
      const path = events.filter((e, n) => e.kind !== "route" ||
        events[n - 1]?.kind !== "route" || events[n - 1]?.value !== e.value);
      assert.deepEqual(path.map(e => [e.kind, e.value]), [
        ["local-document", "/"],
        ["route", "/"], ["route", profilePath], ["route", profilePath + "&issue=" + c.domain],
        ["expanded", c.action.canonical_action_id], ["stub-loaded", c.text],
      ]);
      assert.ok(events.every((e, n) => timely(e.ms) && e.ms <= Math.ceil(elapsed)
        && (!n || events[n - 1].ms <= e.ms)));
    }
  } finally {
    clearTimeout(timer);
    terminal?.close();
    await context.close();
  }
}
try {
  if (slot) await run("ABCD".indexOf(slot));
  else for (let i = 0; i < variants.length; i++) await run(i);
} finally { await browser.close(); }
