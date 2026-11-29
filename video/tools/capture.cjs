"use strict";
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const project = path.resolve(__dirname, "..");
const app = path.dirname(project);
const playwright = process.env.SPECTRE_PLAYWRIGHT || path.join(app, ".state/lens-deps/node_modules/playwright-core");
const { chromium } = require(playwright);
const state = fs.mkdtempSync(path.join(os.tmpdir(), "spectre-film-"));
const assets = path.join(project, "assets");
const mode = ["--mode", "demo", "--state-root", state, "--port", "18742"];
const cli = (command) => execFileSync("./spectre", [command, ...mode], {cwd: app, encoding: "utf8"}).trim();
const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function main() {
  cli("seed");
  const target = cli("start");
  const secret = cli("access");
  const browser = await chromium.launch({
    executablePath: process.env.SPECTRE_CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    args: ["--disable-background-networking","--disable-component-update"],
  });
  try {
    const context = await browser.newContext({
      viewport: {width: 1440, height: 1080},
      deviceScaleFactor: 1,
    });
    const page = await context.newPage();
    const faults = [];
    page.on("pageerror", (error) => faults.push(error.message));
    function screenshot(name, selector) {
      return selector
        ? page.locator(selector).screenshot({path:path.join(assets, name + ".png")})
        : page.screenshot({path:path.join(assets, name + ".png")});
    }
    async function showView(view) {
      await page.getByRole("navigation").getByText(view, {exact:true}).click();
    }
    async function dispatchScenario(id, stateText) {
      await page.getByLabel("Demo scenario").selectOption(id);
      await page.getByRole("button", {name:"Run scenario"}).click();
      await page.locator("#analysis-state").getByText(stateText, {exact:true}).waitFor();
    }
    await page.goto(target);
    await page.getByLabel("Operator access code").fill(secret);
    await page.getByRole("button", {name:"Unlock workstation"}).click();
    await page.getByText("DEMO / SYNTHETIC", {exact:true}).waitFor();
    await page.getByLabel("Demo scenario").selectOption("group");
    await wait(350);
    const box = await page.locator(".workspace").boundingBox();
    const clip = {x:Math.round(box.x),y:Math.round(box.y),width:Math.round(box.width),height:560};
    const frames = [];
    const shotStart = performance.now();
    const capture = async () => {
      do {
        const name = `view-${String(frames.length).padStart(3,"0")}.jpg`;
        frames.push({name,time:(performance.now()-shotStart)/1000});
        await page.screenshot({type:"jpeg",quality:91,clip,path:path.join(state,name)});
        await wait(80);
      } while (performance.now()-shotStart < 4300);
    };
    const shooting = capture();
    await wait(470);
    await page.getByRole("button", {name:"Run scenario"}).click();
    await page.getByLabel("Select detected face").waitFor();
    await shooting;
    const final = "selection-hold.jpg";
    await page.screenshot({type:"jpeg",quality:91,clip,path:path.join(state,final)});
    frames.push({name:final,time:(performance.now()-shotStart)/1000});
    const list = frames.map((frame,i) => "file '"+frame.name+"'\n" +
      "duration " + (i+1<frames.length ? frames[i+1].time-frame.time : 0.4)).join("\n");
    fs.writeFileSync(path.join(state,"clip.ffconcat"), list+"\nfile '"+final+"'\n");
    const measured = frames.at(-1).time + 0.4;
    const rate = 3.48 / measured;
    execFileSync("ffmpeg",["-nostdin","-v","error","-y","-f","concat","-safe","1","-i",path.join(state,"clip.ffconcat"),
      "-vf",`setpts=${rate}*PTS,fps=30,scale=trunc(iw/2)*2:trunc(ih/2)*2`,"-t","3.466667",
      "-pix_fmt","yuv420p","-an","-c:v","libx264","-preset","veryfast",
      "-crf","17","-movflags","+faststart",path.join(assets,"live-selection.mp4")]);
    await screenshot("selection", ".vision");
    await dispatchScenario("probe", "CANDIDATE FOR MANUAL REVIEW");
    await page.getByRole("button",{name:"Enlarge aligned faces"}).waitFor();
    await wait(320);
    await screenshot("operations");
    await screenshot("scope", ".intake");
    await page.getByRole("button",{name:"Enlarge aligned faces"}).click();
    await screenshot("comparison", "#detail-dialog");
    await page.getByRole("button",{name:"Close",exact:true}).click();
    await page.getByRole("button",{name:"Confirm",exact:true}).click();
    await page.getByText("CONFIRMED",{exact:true}).waitFor();
    await screenshot("decision", ".review");
    await showView("Cases");
    await page.getByRole("button",{name:/Synthetic reference validation/}).click();
    await page.getByRole("heading",{name:"Case timeline"}).waitFor();
    await screenshot("case", "#case-detail");
    await showView("History");
    await page.getByRole("button",{name:"Receipts",exact:true}).first().click();
    await page.getByRole("heading",{name:"Evidence receipts"}).waitFor();
    await page.locator("#dialog-content summary").first().click();
    await screenshot("receipt", "#detail-dialog");
    await page.getByRole("button",{name:"Close",exact:true}).click();
    await showView("Registry");
    await page.locator("#subject-list button").filter({hasText:"Elias Stone"}).click();
    await page.getByText("No reference images.",{exact:true}).waitFor();
    await screenshot("revocation", "#subject-detail");
    await showView("Diagnostics");
    await page.getByRole("button",{name:"Verify database and receipts"}).click();
    await page.getByText(/Verified \d+ receipts and database integrity/).waitFor();
    await context.close();
    fs.copyFileSync(path.join(app,"web/mark.svg"),path.join(assets,"mark.svg"));
    if (faults.length) throw new Error(faults.join("\n"));
  } finally {
    await browser.close();
  }
}

main().catch((error) => {console.error(error);process.exitCode=1;}).finally(() => {
  try {cli("stop");} catch {}
  fs.rmSync(state,{recursive:true,force:true});
});
