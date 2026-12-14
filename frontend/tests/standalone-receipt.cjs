// Called only after role-phone.cjs verifies the original native fragment.
// Feed exact bytes in memory. No server, device transfer or external source requests.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const crypto = require("node:crypto");

function evidence(article) {
  const walker = document.createTreeWalker(article, NodeFilter.SHOW_TEXT);
  const text = [];
  while (walker.nextNode()) {
    const node = walker.currentNode;
    if (node.data.trim() && !node.parentElement.closest('[aria-hidden="true"]')) text.push(node.data.trim());
  }
  return {
    text, action: article.dataset.canonicalActionId,
    urls: Array.from(article.querySelectorAll("a"), a => [a.textContent, a.href, a.target, a.rel]),
    quotes: Array.from(article.querySelectorAll("blockquote"), q => [q.textContent, q.cite]),
  };
}

module.exports = async function standalone(browser, native, width, height) {
  const bytes = fs.readFileSync(__dirname + "/fixtures/receipt-487.html");
  assert.equal(crypto.createHash("sha256").update(bytes).digest("hex"),
    "06f7bad033220db0cff08c43f1109d90aa6a4c61fa68ace5b90e1f08d8acdf60");
  const expected = await native.locator("article").evaluate(evidence);
  for (const restricted of [false, true]) {
    const ctx = await browser.newContext({ viewport:{width,height}, isMobile:true, hasTouch:true,
      offline:true, javaScriptEnabled:!restricted });
    try {
      const url = "https://receipt.invalid/document";
      const requests = [];
      await ctx.route("**/*", route => {
        requests.push(route.request().url());
        if (route.request().url() !== url) return route.abort();
        const headers = { "Content-Type":"text/html" };
        if (restricted) headers["Content-Security-Policy"] = "sandbox; default-src 'none'; style-src 'unsafe-inline'";
        return route.fulfill({ body:bytes, headers });
      });
      const page = await ctx.newPage();
      page.setDefaultTimeout(3000);
      const response = await page.goto(url);
      assert.deepEqual(await response.body(), bytes);
      assert.deepEqual(await page.locator("article").evaluate(evidence), expected);
      assert.deepEqual(await page.evaluate(() => [document.characterSet, document.compatMode,
        innerWidth, visualViewport.scale]), ["UTF-8", "CSS1Compat", width, 1]);
      assert.equal(await page.locator("button, script, iframe, form, [src], [ping]").count(), 0);
      const limit = await page.locator("[data-replacement-limit]").boundingBox();
      assert.ok(limit.y + limit.height <= height, String(limit.y + limit.height));
      const summaries = page.locator("summary");
      assert.equal(await summaries.count(), 3);
      await page.keyboard.press("Tab");
      assert.ok(await summaries.first().evaluate(s => s === document.activeElement));
      for (const [i,label] of [/Prove It Act/, /Read result offline · Daily Digest/, /Text offered/].entries()) {
        const summary = summaries.nth(i);
        assert.match(await summary.ariaSnapshot(), label);
        const isOpen = () => summary.evaluate(s => s.parentElement.open);
        const initial = i === 0;
        assert.equal(await isOpen(), initial);
        await summary.tap();
        assert.equal(await isOpen(), !initial);
        await summary.press("Space");
        assert.equal(await isOpen(), initial);
        if (!initial) {
          await summary.press("Enter");
          assert.ok(await page.locator("blockquote").nth(i-1).isVisible());
        }
      }
      assert.ok(await page.locator("summary,a").evaluateAll(nodes => nodes.every(el => {
        const b = el.getBoundingClientRect();
        return b.height >= 44 && b.width >= 44 && b.left >= 0 && b.right <= innerWidth;
      })));
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      assert.deepEqual(requests, [url]);
      console.log("Standalone", width, restricted ? "sandbox" : "normal", "limit", limit.y + limit.height);
    } finally { await ctx.close(); }
  }
};
