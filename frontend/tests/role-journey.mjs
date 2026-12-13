// Only run against the isolated Next copy made by the role-card replay.
import assert from "node:assert/strict";
import { chromium, expect } from "@playwright/test";
import { row, amendment, accountRow, ruleRow, packageRow, partRow } from "./role-fixtures.mjs";

const origin = "http://127.0.0.1:3197";
const api = "http://127.0.0.1:3198";
const first = { id: "leg_thomas_massie", bioguide_id: "M001184", name_display: "Thomas Massie", chamber: "house", state: "KY" };
const second = { id: "leg_valerie_p_foushee", bioguide_id: "F000477", name_display: "Valerie Foushee", chamber: "house", state: "NC" };
const domains = ["JUSTICE_PUBLIC_SAFETY", "HEALTH_SOCIAL"]; // Arbitrary UI test slots only.
const targets = [
  "https://www.govinfo.gov/bulkdata/BILLSTATUS/118/hr/BILLSTATUS-118hr4665.xml",
  "https://www.govinfo.gov/content/pkg/CREC-2023-09-28/html/CREC-2023-09-28-pt2-PgH4826.htm",
];
const changeLinks = [
  "https://www.govinfo.gov/content/pkg/CREC-2024-04-20/pdf/CREC-2024-04-20-house.pdf#page=23",
  "https://www.govinfo.gov/content/pkg/CPRT-118HPRT52887/pdf/CPRT-118HPRT52887.pdf#page=518",
  "https://www.govinfo.gov/content/pkg/CPRT-118HPRT52431/pdf/CPRT-118HPRT52431.pdf#page=4",
];
const ruleTarget = "https://clerk.house.gov/Votes/2025189";
const recordTargets = [
  "https://www.govinfo.gov/content/pkg/CREC-2025-09-03/html/CREC-2025-09-03-pt1-PgH3821.htm",
  "https://www.govinfo.gov/content/pkg/CREC-2025-09-03/html/CREC-2025-09-03-pt1-PgH3796.htm",
];
const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH || undefined });
const context = await browser.newContext({ viewport: { width: 360, height: 780 }, isMobile: true,
  hasTouch: true, reducedMotion: "reduce", serviceWorkers: "block" });
const page = await context.newPage();
const errors = [];
const visits = [];
const pending = Promise.withResolvers();
const release = Promise.withResolvers();
const timeout = setTimeout(() => {
  console.error("Native journey timed out");
  process.exit(1);
}, 60000);
page.on("pageerror", (error) => errors.push(error.message));
await context.route("**/*", async (route) => {
  const url = new URL(route.request().url());
  if (url.origin === origin) return route.continue();
  if (changeLinks.some(link => link.split("#")[0] === url.href.split("#")[0])) {
    return route.fulfill({ contentType: "text/html", body: "<p>Intercepted base</p>" });
  }
  if (url.href === ruleTarget || targets.includes(url.href) || recordTargets.includes(url.href)) {
    visits.push(url.href);
    return route.fulfill({ contentType: "text/html", body: "<p>Intercepted official link</p>" });
  }
  const reply = (json) => route.fulfill({ json, headers: { "access-control-allow-origin": origin } });
  if (url.origin === api) {
    if (url.pathname === "/legislators/search") return reply({ results: [second] });
    const [, prefix, id, resource, domain, suffix] = url.pathname.split("/");
    const profile = [first, second].find((p) => p.id === id);
    if (prefix === "legislators" && profile) {
      const base = { legislator_id: id, scope: url.searchParams.get("scope") || "118" };
      if (resource === "profile") return reply(profile);
      if (resource === "editorial-presentations") return reply({ ...base, presentations: [] });
      if (resource === "positions" && !domain) {
        return reply({ ...base, positions: domains.map((domain) => ({ domain, total_votes: 2 })) });
      }
      if (resource === "positions" && domains.includes(domain) && suffix === "evidence") {
        if (base.scope === "119") {
          return reply({ ...base, domain, evidence: [
            ...[231, 232, 250, 251].map(amendment), ruleRow(188),
            { ...ruleRow(123), rule_bridge: null },
          ] });
        }
        const late = profile === first && domain === domains[1];
        const evidence = [
          { ...row, action_label: late ? "Delayed fixture" : "Exact fixture" },
          { ...row, canonical_action_id: "house:118:1:999", rollcall_number: 999,
            source_url: null, action_label: "Adjacent fixture" },
          ...[463, 464, 465].map(accountRow),
          { ...packageRow(297), ...(profile === second ? { en_bloc: null } : {}) },
          { ...partRow(260), ...(profile === second ? { bill_version: "IH" } : {}) },
          { ...partRow(341), ...(profile === second ? { offer_change: null } : {}) },
          packageRow(361), partRow(287), partRow(575),
          { ...partRow(144), ...(profile === second ? { part: "D" } : {}) },
        ];
        if (late) { pending.resolve(); await release.promise; }
        await reply({ ...base, domain, evidence });

        return;
      }
    }
  }
  errors.push("Unexpected request " + url.origin + url.pathname);
  await route.abort();
});

const exact = page.locator('article[data-canonical-action-id="house:118:1:497"]');
const adjacent = page.locator('article[data-canonical-action-id="house:118:1:999"]');
const line = page.locator("[data-verified-role]");
const toggle = (article) => article.locator(":scope > button").tap();
const button = (name) => page.getByRole("button", { name });
try {
  await page.goto(origin+"/?representative="+first.id+"&issue="+domains[0]+"&scope=118");
  await expect(exact).toBeVisible({ timeout: 10000 });
  await toggle(exact);
  await expect(exact.locator(":scope > button")).toHaveAttribute("aria-expanded", "true");
  await expect(line).toHaveCount(1);
  await expect(exact.locator("[data-verified-role]")).toContainText("Sponsor of H.Amdt. 484");
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
  for (const [index, target] of targets.entries()) {
    const link = line.locator("a").nth(index);
    await expect(link).toHaveAttribute("href", target);
    const [popup] = await Promise.all([page.waitForEvent("popup"), link.tap()]);
    await expect(popup).toHaveURL(target);
    await expect(popup.locator("p")).toHaveText("Intercepted official link");
    await popup.close();
  }
  assert.deepEqual(visits, targets);
  for (const [roll, amount, printPage, account] of [
    [463, "$2,908,000", 22, "Commission on Security and Cooperation in Europe"],
    [464, "$607,404,000", 24, "Operating Expenses"],
    [465, "$230,599,000", 25, "Capital Investment Fund"],
  ]) {
    const article = page.locator('article[data-canonical-action-id="house:118:1:' + roll + '"]');
    await toggle(article);
    const detail = article.locator("[data-amendment-stage]");
    await expect(detail).toContainText(amount);
    await expect(detail).toContainText("Committee of the Whole rejected");
    await expect(detail).not.toContainText(/%|balance|1,188,609,000|1,214,808,000/);
    await expect(detail.getByRole("link", { name: account })).toHaveAttribute("href",
      "https://www.govinfo.gov/content/pkg/BILLS-118hr4665rh/pdf/BILLS-118hr4665rh.pdf#page=" + printPage);
    await expect(detail.getByRole("link", { name: "spending reduction account" })).toHaveCount(roll === 464 ? 0 : 1);
    await expect(line).toHaveCount(0);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
  }
  console.log("Three FY 2024 proposal details and printed-page links passed");
  const pack = roll => page.locator('article[data-canonical-action-id="house:118:1:' + roll + '"]');
  const nunn = page.locator('article[data-canonical-action-id="house:118:2:144"]');
  await toggle(nunn);
  const partDetail = nunn.locator("[data-amendment-stage]");
  await expect(partDetail).toContainText("House Report 118-466, Part E");
  async function checkChange(article, operation, text, target) {
    const comparison = article.locator('[data-offer-change="' + operation + '"]');
    await expect(comparison).toContainText(text);
    await expect(article).toContainText(operation === "exception"
      ? "This vote left the proposed exception out of the bill."
      : "This vote alone did not make the proposal law.");
    await expect(article).not.toContainText(/139 noes|191 noes|243 ayes/);
    const link = comparison.getByRole("link");
    await expect(link).toHaveAttribute("href", target);
    const [popup] = await Promise.all([page.waitForEvent("popup"), link.tap()]);
    await expect(popup).toHaveURL(target);
    await expect(popup.locator("p")).toHaveText("Intercepted base");
    await popup.close();
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
  }
  await checkChange(nunn, "insert", "within 30 days of enactment", changeLinks[0]);
  await partDetail.locator("summary").tap();
  await expect(partDetail.locator("blockquote")).toContainText("Report and Briefing on Iranian Assets and Licenses");
  await expect(partDetail.locator("details a")).toHaveAttribute("href",
    "https://www.govinfo.gov/content/pkg/CREC-2024-04-20/html/CREC-2024-04-20-pt1-PgH2561-10.htm");
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
  await toggle(pack(341));
  await checkChange(pack(341), "delete", "150 additional hours", changeLinks[1]);
  await expect(pack(341)).toContainText("Committee of the Whole agreed to");
  await expect(pack(341)).not.toContainText("Treasury");
  await toggle(pack(260));
  const rejected = pack(260).locator("[data-amendment-stage]");
  await checkChange(pack(260), "exception", "either chamber took no vote", changeLinks[2]);
  await expect(rejected).toContainText("Committee of the Whole rejected");
  await expect(rejected).toContainText("left in place a clause");
  await expect(rejected).not.toContainText(/simulator|Treasury|Committee of the Whole agreed/);
  await rejected.locator("summary").tap();
  await expect(rejected.locator("blockquote")).toContainText("failed to vote on passage");
  await expect(rejected.locator("details a")).toHaveAttribute("href",
    "https://www.govinfo.gov/content/pkg/CREC-2023-06-14/pdf/CREC-2023-06-14-house.pdf#page=23");
  await expect(rejected.getByRole("link", { name: "Congressional Record, H2918–19" })).toHaveAttribute("href",
    "https://www.govinfo.gov/content/pkg/CREC-2023-06-14/pdf/CREC-2023-06-14-house.pdf#page=30");
  await toggle(pack(287));
  await expect(page.locator("[data-offer-change]")).toHaveCount(0);
  await expect(partDetail).toHaveCount(0);
  await expect(pack(287)).toContainText("House Report 118-115, Part B");
  await expect(pack(287)).toContainText("Committee of the Whole rejected");
  await expect(pack(287).locator("blockquote")).toHaveCount(0);
  await toggle(pack(575));
  await expect(pack(575)).toContainText("Original part fixture.");
  await expect(page.locator("[data-amendment-stage]")).toHaveCount(0);
  const group = page.locator("[data-en-bloc]");
  await toggle(pack(297));
  await expect(group).toHaveCount(1);
  await expect(group).toContainText("One vote on 55 amendments");
  await expect(group).toContainText("Jul 13, 2023");
  await group.locator("summary").tap();
  await expect(group.getByRole("link", { name: "Offered Jul 12, 2023" })).toHaveAttribute("href",
    "https://www.govinfo.gov/content/pkg/CREC-2023-07-12/pdf/CREC-2023-07-12-house.pdf#page=255");
  await expect(group.locator("[data-component-numbers]")).toHaveText(
    Array.from({ length: 55 }, (_, i) => i + 236).join(", "));
  await expect(group.locator("[data-en-gros] a")).toHaveAttribute("href",
    "https://www.govinfo.gov/content/pkg/CREC-2023-07-14/pdf/CREC-2023-07-14-pt1-PgH3581.pdf#page=19");
  await expect(pack(297).locator("[data-verified-role], blockquote, .vote-pill")).toHaveCount(0);
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
  await toggle(pack(361));
  await expect(group).toHaveCount(1);
  await expect(group).toContainText("One vote on 17 amendments");
  await expect(group.locator("[data-component-numbers]")).toBeHidden();
  await expect(group).not.toContainText("236");
  await toggle(adjacent);
  await expect(group).toHaveCount(0);
  await expect(adjacent.locator(":scope > button")).toHaveAttribute("aria-expanded", "true");
  await expect(line).toHaveCount(0);
  await toggle(exact);
  await expect(line).toHaveCount(1);
  await toggle(pack(297));
  await group.locator("summary").tap();
  await expect(group.locator("[data-component-numbers]")).toBeVisible();
  await button(/Browse vote record for Health/).tap();
  await expect(group).toHaveCount(0);
  await pending.promise;
  await expect(line).toHaveCount(0);
  await button("Switch representative").tap();
  await page.locator("#pass-a-name").fill("Foushee");
  await button("Search names").tap();
  await button(/Select Valerie Foushee/).tap();
  await expect(page.locator("#representative-name")).toHaveText(second.name_display);
  // Observe the same issue and action under a different member, even during updates.
  await page.evaluate(() => {
    window.roleLeaks = [];
    new MutationObserver((changes) => {
      for (const change of changes) {
        for (const node of change.addedNodes) {
          if (node.matches?.("[data-verified-role], [data-en-bloc]") || node.querySelector?.("[data-verified-role], [data-en-bloc]")
              || node.textContent?.includes("Delayed fixture")) window.roleLeaks.push("stale content");
        }
      }
    }).observe(document.body, { subtree: true, childList: true });
  });
  await button(/Browse vote record for Health/).tap();
  await expect(exact).toBeVisible();
  await toggle(exact);
  await expect(line).toHaveCount(0);
  const delayed = page.waitForResponse((response) => response.url() ===
    api + "/legislators/" + first.id + "/positions/" + domains[1] + "/evidence?scope=118");
  release.resolve();
  const response = await delayed;
  assert.equal(await response.finished(), null);
  assert.equal((await response.json()).evidence[0].action_label, "Delayed fixture");
  await page.evaluate(() => new Promise((done) => requestAnimationFrame(() => requestAnimationFrame(done))));
  await expect(exact).toContainText("Exact fixture");
  await expect(exact.locator(":scope > button")).toHaveAttribute("aria-expanded", "true");
  await expect(line).toHaveCount(0);
  await expect(page.getByText("Delayed fixture")).toHaveCount(0);
  assert.deepEqual(await page.evaluate(() => window.roleLeaks), []);
  const detail = page.locator("[data-amendment-stage]");
  await expect(detail).toHaveCount(0);
  await toggle(nunn);
  await expect(nunn).toContainText("Original part fixture.");
  await expect(partDetail).toHaveCount(0);
  await expect(nunn.locator("blockquote, [data-verified-role]")).toHaveCount(0);
  await toggle(pack(341));
  await expect(pack(341)).toContainText("Committee of the Whole agreed to");
  await expect(page.locator("[data-offer-change]")).toHaveCount(0);
  await toggle(pack(260));
  await expect(rejected).toContainText("Committee of the Whole rejected");
  await expect(rejected.locator("summary")).toBeVisible();
  await expect(page.locator("[data-offer-change]")).toHaveCount(0);
  console.log("Rejected exception, source anchors and second-profile wrong-version fallback passed");
  console.log("360px before/offer comparisons, exact intercepted anchors and missing proof fallback passed");
  console.log("360px receipt and profile changes, held Clerk conflict and wrong report part passed");
  await toggle(pack(297));
  await expect(pack(297)).toContainText("Original package explanation.");
  await expect(group).toHaveCount(0);
  console.log("360px en bloc references, receipt switch and second-profile withheld proof passed");
  await page.goto(origin+"/?representative="+second.id+"&issue="+domains[0]+"&scope=119");
  const card = (roll) => page.locator('article[data-canonical-action-id="house:119:1:' + roll + '"]');
  await expect(card(231)).toBeVisible();
  await expect(detail).toHaveCount(0);
  await toggle(card(231));
  await expect(detail).toContainText("Committee of the Whole rejected the amendment");
  await expect(detail.locator("blockquote")).toBeHidden();
  await detail.locator("summary").tap();
  await expect(detail.locator("blockquote")).toContainText("Page 33, line 24");
  await expect(detail.locator("blockquote")).toContainText("$35,000,000");
  for (const [index, target] of recordTargets.entries()) {
    const link = detail.locator("a").nth(index);
    await expect(link).toHaveAttribute("href", target);
    const [popup] = await Promise.all([page.waitForEvent("popup"), link.tap()]);
    await expect(popup).toHaveURL(target);
    await expect(popup.locator("p")).toHaveText("Intercepted official link");
    await popup.close();
  }
  assert.deepEqual(visits, [...targets, ...recordTargets]);
  await toggle(card(232));
  await detail.locator("summary").tap();
  await expect(detail.locator("blockquote")).toContainText("$13,319,727");
  await expect(detail).not.toContainText("$35,000,000");
  await toggle(card(250));
  await expect(detail).toContainText("rejected");
  await expect(detail.locator("details")).toHaveCount(0);
  await expect(detail.locator("a")).toHaveCount(1);
  await toggle(card(251));
  await expect(detail).toContainText("agreed to the amendment");
  await expect(detail.locator("summary")).toHaveText("Text offered on Sep 9, 2025");
  await expect(detail.locator("p")).toContainText("Sep 10, 2025");
  await detail.locator("summary").tap();
  await expect(detail.locator("blockquote")).toBeVisible();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
  await expect(line).toHaveCount(0);
  console.log("360px amendment switches, separate dates, held text and intercepted Record links passed");
  await toggle(card(188));
  const bridge = card(188).locator("[data-rule-bridge]");
  await expect(bridge).toContainText("agreed to the amendment on Jul 2, 2025");
  await expect(bridge).toContainText("Rule adopted, Roll 189 · Jul 3, 2025");
  await expect(bridge).toContainText("The House decided that question separately");
  await expect(card(188)).toContainText("Original explanation of the amendment.");
  await expect(card(188).locator(".vote-pill, [data-verified-role]")).toHaveCount(0);
  const companion = bridge.getByRole("link", { name: /Rule adopted/ });
  await expect(companion).toHaveAttribute("href", ruleTarget);
  const [popup] = await Promise.all([page.waitForEvent("popup"), companion.tap()]);
  await expect(popup).toHaveURL(ruleTarget);
  await expect(popup.locator("p")).toHaveText("Intercepted official link");
  await popup.close();
  assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 360);
  await toggle(page.locator('article[data-canonical-action-id="house:119:2:123"]'));
  await expect(page.locator("[data-rule-bridge]")).toHaveCount(0);
  await expect(page.locator('article[data-canonical-action-id="house:119:2:123"]'))
    .toContainText("Original explanation of the amendment.");
  assert.deepEqual(visits, [...targets, ...recordTargets, ruleTarget]);
  console.log("360px separate amendment and overnight rule outcome, intercepted companion and fallback passed");
  assert.deepEqual(errors, []);
  console.log("360px route, receipt isolation, two intercepted popups, profile switch and late response passed");
} catch (error) {
  console.error(errors, (await page.locator("body").innerText()).slice(-600));
  throw error;
} finally {
  release.resolve();
  clearTimeout(timeout);
  await browser.close();
}
