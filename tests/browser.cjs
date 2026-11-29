"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {execFileSync} = require("node:child_process");
const {chromium} = require(process.env.SPECTRE_PLAYWRIGHT || "playwright-core");

const root = path.resolve(__dirname,"..");
const temp = fs.mkdtempSync(path.join(os.tmpdir(),"spectre-browser-"));
const mode = ["--mode","demo","--state-root",temp,"--port",process.env.SPECTRE_BROWSER_PORT || "18741"];
const cli = (...args) => execFileSync("./spectre", [...args,...mode], {cwd:root,encoding:"utf8"}).trim();

async function run() {
  cli("seed");
  const url = cli("start");
  const secret = cli("access");
  const browser = await chromium.launch({
    executablePath:process.env.SPECTRE_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    args:["--disable-background-networking","--disable-component-update"],headless:true,
  });
  try {
    const context = await browser.newContext({viewport:{width:1440,height:1080},reducedMotion:"reduce"});
    const page = await context.newPage();
    const faults = [];
    const external = [];
    page.on("pageerror",(error) => faults.push(error.message));
    page.on("request",(request) => {
      if (request.url().startsWith("http") && !request.url().startsWith(url+"/")) external.push(request.url());
    });
    await page.goto(url);
    await page.getByRole("heading",{name:"Unlock SPECTRE"}).waitFor();
    await page.getByLabel("Operator access code").fill(secret);
    await page.getByRole("button",{name:"Unlock workstation"}).click();
    await page.getByText("DEMO / SYNTHETIC",{exact:true}).waitFor();
    const firstContentfulPaint = await page.evaluate(() => performance.getEntriesByName("first-contentful-paint")[0]?.startTime ?? null);
    const started = performance.now();
    await page.getByRole("button",{name:"Run scenario"}).click();
    await page.getByText("CANDIDATE FOR MANUAL REVIEW",{exact:true}).waitFor();
    const clickToRenderedMs = performance.now()-started;
    assert.ok(await page.locator("#landmarks").evaluate((canvas) => canvas.width > 0));
    assert.match(await page.locator("#candidate-caption").innerText(),/Cosine similarity 0\.9/);
    await page.getByRole("button",{name:"Enlarge aligned faces"}).click();
    await page.getByRole("heading",{name:"Aligned face comparison"}).waitFor();
    await page.getByRole("button",{name:"Close",exact:true}).click();
    await page.getByRole("button",{name:"Confirm",exact:true}).click();
    await page.getByText("CONFIRMED",{exact:true}).waitFor();
    if (process.env.SPECTRE_SCREENSHOTS) await page.screenshot({path:path.join(process.env.SPECTRE_SCREENSHOTS,"operations.png"),fullPage:true});
    await page.getByRole("navigation").getByText("History").click();
    await page.getByRole("button",{name:/Candidate for manual review/}).waitFor();
    await page.getByRole("button",{name:"Receipts",exact:true}).first().click();
    await page.getByRole("heading",{name:"Evidence receipts"}).waitFor();
    await page.getByRole("button",{name:"Close",exact:true}).click();
    await page.getByRole("navigation").getByText("Operations").click();
    await page.getByLabel("Demo scenario").selectOption("group");
    await page.getByRole("button",{name:"Run scenario"}).click();
    await page.getByLabel("Select detected face").selectOption("1");
    await page.getByRole("button",{name:"Analyze selected face"}).click();
    await page.getByText("CANDIDATE FOR MANUAL REVIEW",{exact:true}).waitFor();
    await page.getByRole("navigation").getByText("Diagnostics").click();
    await page.getByText("CPU utilization",{exact:true}).waitFor();
    await page.getByRole("button",{name:"Verify database and receipts"}).click();
    await page.getByText(/Verified \d+ receipts and database integrity/).waitFor();
    if (process.env.SPECTRE_SCREENSHOTS) await page.screenshot({path:path.join(process.env.SPECTRE_SCREENSHOTS,"diagnostics.png"),fullPage:true});
    await page.setViewportSize({width:390,height:844});
    await page.getByRole("navigation").getByText("Operations").click();
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.deepEqual(faults,[]);
    assert.deepEqual(external,[]);
    console.log(JSON.stringify({status:"pass",browser_first_contentful_paint_ms:firstContentfulPaint,click_to_candidate_ms:Math.round(clickToRenderedMs),
      flows:["unlock","demo comparison","computed landmarks","enlarged faces","manual review","history and receipts","face selection",
             "diagnostics and integrity","390px layout","no external requests"]}));
  } finally {
    await browser.close();
  }
}

run().catch((error) => { console.error(error); process.exitCode = 1; }).finally(() => {
  try { cli("stop"); } catch {}
  fs.rmSync(temp,{recursive:true,force:true});
});
