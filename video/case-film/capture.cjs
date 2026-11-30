"use strict";
const {execFileSync,spawnSync} = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const workspace = path.resolve(__dirname,"../..");
const registryCut = process.argv.includes("--registry-cut");
const project = registryCut ? path.join(__dirname,"registry-cut") : __dirname;
const assets = path.join(project,"assets");
const temp = fs.mkdtempSync(path.join(os.tmpdir(),"spectre-case-film-"));
const {chromium} = require(process.env.SPECTRE_PLAYWRIGHT ||
  path.join(workspace,".state/lens-deps/node_modules/playwright-core"));
const args = ["--state-root",temp,"--port","18743"];
const cli = (command) => execFileSync("./spectre",[command,...args],{cwd:workspace,encoding:"utf8"}).trim();
const pause = (ms) => new Promise((resolve)=>setTimeout(resolve,ms));
const id = () => require("node:crypto").randomUUID();
const read = (name) => fs.readFileSync(path.join(workspace,"fixtures",name+".webp"));

function captureLeadIn(video) {
  const scan = spawnSync("ffmpeg",["-nostdin","-hide_banner","-nostats","-t","2.5","-i",video,
    "-an","-vf","blackdetect=d=0.06:pix_th=0.10","-f","null","-"],{encoding:"utf8"});
  if (scan.status !== 0) throw new Error("Could not inspect capture lead-in: "+scan.stderr);
  const until = scan.stderr.match(/black_start:0 black_end:([\d.]+)/)?.[1];
  return until ? Math.round(Number(until)*30) : 0;
}

function connect(base, secret) {
  return async (action,data) => {
    const res = await fetch(base+"/api/v1",{method:"POST",headers:{
      "X-Spectre-Access":secret,"Content-Type":"application/json"},body:JSON.stringify({action,data})});
    const body = await res.json();
    if (!res.ok) throw new Error(action+": "+JSON.stringify(body));
    return body;
  };
}

async function provision(rpc) {
  const recordCase = await rpc("case_save",{title:"Case 014 / Reference lead",description:"Staged product-film case."});
  const enrollmentList = [["Adrian Rook","probe"],["Ada West","ash"],["Elias Stone","stone"]];
  const inputs = enrollmentList.map(([name,fixture])=>[name,read(fixture)]);
  if (registryCut) {
    inputs.push(["Mara Vale",read("vale")]);
    const cast = path.join(project,"fixtures");
    for (const file of fs.readdirSync(cast).filter(file=>/^cast-\d+\.webp$/.test(file)).sort()) {
      inputs.push(["Reference "+file.slice(5,-5),fs.readFileSync(path.join(cast,file))]);
    }
  }
  const references = [];
  for (const [name,image] of inputs) {
    const subject = await rpc("subject_create",{name,consent:true,consent_record:"Fictional production fixture authorized for this capture.",scope:"comparison_export",days:1});
    const enrollment = await rpc("job",{id:id(),kind:"enroll",subject:subject.id,image:image.toString("base64")});
    if (enrollment.status!=="enrolled") throw new Error("Fixture enrollment failed for "+name+": "+JSON.stringify(enrollment));
    await rpc("case_link",{id:recordCase.id,subject:subject.id});
    if (registryCut) {
      const dossier = await rpc("subject",{id:subject.id});
      const portrait = dossier.references[0];
      if (!portrait?.thumbnail) throw new Error("Enrolled reference unavailable: "+name);
      const file = `reference-${String(references.length+1).padStart(2,"0")}.webp`;
      fs.writeFileSync(path.join(assets,file),Buffer.from(portrait.thumbnail,"base64"));
      references.push({name,file});
    }
  }
  if (registryCut) {
    fs.writeFileSync(path.join(assets,"references.json"),JSON.stringify(references,null,2)+"\n");
  }
  return {id:recordCase.id,count:inputs.length};
}

async function record(page, caseID, referenceCount) {
  await page.locator("#op-case").selectOption(caseID);
  await page.locator("#scope").selectOption("case");
  await page.locator("#authorized").check();
  await page.locator("#upload").setInputFiles({
    name:"evidence-014.webp",mimeType:"image/webp",buffer:read("group"),
  });
  await page.locator("#probe-image").evaluate((img)=>img.decode());
  await page.addStyleTag({content:`
    body:not([data-presentation=instant]) .viewport.running:after{
      z-index:4;
      height:2px;
      background:#b4dec0;
      box-shadow:0 0 18px 4px #8de8ab66;
      opacity:.87;
      animation-duration:1.2s;
    }
  `});
  const cdp = await page.context().newCDPSession(page);
  const frames=[];
  const marks={};
  const responses=[];
  page.on("response",async (response)=>{
    if (!response.url().endsWith("/api/v1")) return;
    let request;
    try {request=response.request().postDataJSON();} catch {return;}
    if (!["job","review"].includes(request.action)) return;
    const body=await response.json();
    if (registryCut && body.status==="candidate") {
      const best=body.candidates?.[0];
      if (!body.aligned || !best?.thumbnail) throw new Error("Aligned comparison media unavailable");
      fs.writeFileSync(path.join(assets,"matched-probe.webp"),Buffer.from(body.aligned,"base64"));
      fs.writeFileSync(path.join(assets,"matched-reference.webp"),Buffer.from(best.thumbnail,"base64"));
    }
    responses.push({action:request.action,status:body.status,decision:body.decision,
      faces:body.faces?.length,candidate:body.candidates?.[0]?.name,score:body.candidates?.[0]?.score,
      selected:body.selected,evaluated:body.evaluated});
  });
  cdp.on("Page.screencastFrame",({data,metadata,sessionId})=>{
    cdp.send("Page.screencastFrameAck",{sessionId}).catch(()=>{});
    if (frames.length && metadata.timestamp <= frames.at(-1).time) return;
    const file = `frame-${String(frames.length).padStart(4,"0")}.jpg`;
    fs.writeFileSync(path.join(temp,file),Buffer.from(data,"base64"));
    frames.push({file,time:metadata.timestamp});
  });
  await cdp.send("Page.startScreencast",{format:"jpeg",quality:88,maxWidth:1440,maxHeight:1000,everyNthFrame:1});
  const mark = (name) => {marks[name]=Date.now()/1000;};
  await pause(1150);
  mark("first_scan");
  await page.getByRole("button",{name:"Analyze image",exact:true}).click();
  await page.locator("#face-row").waitFor({state:"visible"});
  mark("two_faces");
  await pause(2700);
  await page.locator("#face").focus();
  await page.locator("#face").press("End");
  await pause(390);
  await page.locator("#face").press("Home");
  await pause(350);
  mark("selected_scan");
  await page.getByRole("button",{name:"Analyze selected face"}).click();
  await page.getByText("CANDIDATE FOR MANUAL REVIEW",{exact:true}).waitFor();
  await page.locator("#candidate-list").getByText("Adrian Rook",{exact:true}).waitFor();
  mark("candidate");
  await pause(3150);
  await page.getByRole("button",{name:"Confirm",exact:true}).click();
  await page.getByText("CONFIRMED",{exact:true}).waitFor();
  mark("confirmation");
  await pause(1800);
  await cdp.send("Page.stopScreencast");
  await page.screenshot({path:path.join(project,"review","confirmed.png")});
  const first=frames[0].time;
  const elapsed=Date.now()/1000-first;
  if(frames.length<30 || !(elapsed>10 && elapsed<38)) throw new Error("Unexpected recording length or cadence");
  const replay=frames.map((frame,index)=>`file '${frame.file}'\nduration ${Math.max(.001,(frames[index+1]?.time ?? (first+elapsed))-frame.time)}`).join("\n")
       +`\nfile '${frames.at(-1).file}'\n`;
  fs.writeFileSync(path.join(temp,"frames.txt"),replay);
  const video = path.join(assets,"live-case.mp4");
  execFileSync("ffmpeg",["-nostdin","-v","error","-y","-f","concat","-safe","1","-i",path.join(temp,"frames.txt"),
    "-vf","fps=30,crop=1440:810:0:145","-t",String(elapsed),"-an","-c:v","libx264",
    "-pix_fmt","yuv420p","-preset","fast","-crf","17","-g","30","-movflags","+faststart",video]);
  if(!responses.some((r)=>r.status==="select_face"&&r.faces===2) ||
     !responses.some((r)=>r.candidate==="Adrian Rook"&&r.selected===0) ||
     !responses.some((r)=>r.decision==="confirmed")){
    throw new Error("Live API proof is incomplete: "+JSON.stringify(responses));
  }
  const evidence={frames:frames.length, source_elapsed_seconds:+elapsed.toFixed(3), playback_rate:1,
     marks_seconds:Object.fromEntries(Object.entries(marks).map(([key,value])=>[key,+(value-first).toFixed(3)])),
     observations:responses};
  if (registryCut) evidence.lead_in_frames = captureLeadIn(video);
  fs.writeFileSync(path.join(assets,"case-timing.json"),JSON.stringify(evidence,null,2)+"\n");
  if (registryCut) {
    const comparison = responses.find((item)=>item.status==="candidate");
    if (comparison?.evaluated !== referenceCount) throw new Error("Comparison count did not match the enrolled references");
    await page.getByRole("navigation").getByText("History",{exact:true}).click();
    await page.getByRole("button",{name:"Receipts",exact:true}).first().click();
    await page.locator("#dialog-content summary").first().click();
    await page.locator("#detail-dialog").screenshot({path:path.join(assets,"case-receipt.png")});
  }
  console.log(JSON.stringify(evidence));
}

async function main() {
  fs.mkdirSync(path.join(project,"review"),{recursive:true});
  fs.mkdirSync(assets,{recursive:true});
  const url=cli("start");
  const secret=cli("access");
  const recordCase=await provision(connect(url,secret));
  const browser=await chromium.launch({executablePath: process.env.SPECTRE_CHROME ||
     "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
     args:["--disable-background-networking","--disable-component-update"]});
  try {
    const context=await browser.newContext({viewport:{width:1440,height:1000},deviceScaleFactor:1,bypassCSP:true});
    const page=await context.newPage();
    await page.goto(url);
    await page.getByLabel("Operator access code").fill(secret);
    await page.getByRole("button",{name:"Unlock workstation"}).click();
    await page.getByRole("heading",{name:"Operations center"}).waitFor();
    await record(page,recordCase.id,recordCase.count);
  } finally {
    await browser.close();
  }
}

main().catch((e)=>{console.error(e);process.exitCode=1;}).finally(()=>{
  try {cli("stop");} catch {}
  fs.rmSync(temp,{recursive:true,force:true});
});
