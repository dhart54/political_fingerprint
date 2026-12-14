// Offline browser check. No real profiles, stored registers, files served or external requests.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {execFileSync} = require("node:child_process");
const {chromium} = require("@playwright/test");

async function check() {
  const fixtures = JSON.parse(execFileSync("python", ["-B", "../checkpoints/area-audit/test_finding_map.py"]));
  const [pair, missing] = fixtures;
  assert.equal(missing, null);
  assert.equal(pair.evidence.length, 2);
  const {outputFiles} = await require("esbuild").build({
    entryPoints:["tests/finding-map.jsx"], bundle:true, write:false, jsx:"automatic",
    loader:{".js":"jsx"}, define:{FIXTURES:JSON.stringify(fixtures), "process.env":JSON.stringify({NODE_ENV:"production"})},
  });
  const from = path.resolve("app/globals.css");
  const css = await require("postcss")([require("@tailwindcss/postcss")()]).process(fs.readFileSync(from,"utf8"),{from});
  const browser = await chromium.launch({executablePath:process.env.CHROMIUM_PATH || undefined});
  try {
    for (const [width,height] of [[320,720],[360,780]]) {
      const page = await browser.newPage({viewport:{width,height}, isMobile:true, hasTouch:true, offline:true});
      page.setDefaultTimeout(3000);
      const requests = [];
      page.on("request", r => requests.push(r.url()));
      await page.setContent('<meta name="viewport" content="width=device-width,initial-scale=1"><main></main>');
      await page.addStyleTag({content:css.css});
      await page.addScriptTag({content:outputFiles[0].text});
      const main = page.locator("main");
      assert.equal(await main.locator("h2").innerText(), pair.claim);
      assert.ok((await main.innerText()).includes(pair.exception));
      assert.ok((await main.innerText()).includes(pair.limit));
      assert.equal(await main.locator("article").count(), 2);
      for (const {row,reason,offer,question,result,basis} of pair.evidence) {
        const article = page.locator('[data-canonical-action-id="' + row.canonical_action_id + '"]');
        await article.locator("button").tap();
        await article.locator('[aria-expanded="true"]').waitFor();
        assert.equal(await main.locator('[aria-expanded="true"]').count(), 1);
        for (const text of [row.plain_english_summary,row.uncertainty_note,row.final_result,"Individual vote not shown"])
          assert.ok((await article.innerText()).includes(text), text);
        assert.ok((await main.innerText()).includes(reason));
        assert.deepEqual(await main.locator("a").evaluateAll(nodes=>nodes.map(n=>n.href)),
          [row.source_url,offer,question,result,...basis]);
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width);
      }
      await page.evaluate(()=>window.selectFixture(1));
      await main.getByRole("status").waitFor();
      assert.equal(await main.locator("a,article,h2").count(),0);
      assert.ok(!(await main.innerText()).includes(pair.claim));
      await page.evaluate(()=>window.selectFixture(0));
      await main.locator("h2").waitFor();
      assert.equal(await main.locator('a,[aria-expanded="true"]').count(),0);
      assert.deepEqual(requests, []);
      console.log(width, "two exact receipts, withheld on switch, clean return");
      await page.close();
    }
  } finally { await browser.close(); }
}
check().catch(error=>{ console.error(error); process.exitCode=1; });
