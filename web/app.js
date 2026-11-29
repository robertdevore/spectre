"use strict";
const $ = (id) => document.getElementById(id);
const runtime = {
  token: sessionStorage.getItem("spectre-access") || "", state: null, cases: [], file: null,
  result: null, active: null, selected: 0, registryOffset: 0, historyOffset: 0, replay: 0,
};
const words = {
  ready: "Analysis ready", candidate: "Candidate for manual review", no_candidate: "No suitable candidate",
  inconclusive: "Inconclusive", select_face: "Face selection required", poor_quality: "Poor image quality",
  no_face: "No face detected", enrolled: "Reference enrolled", failed: "Processing failed",
  cancelled: "Operation cancelled", cancelling: "Cancellation requested", running: "Processing",
};
const eventNames = {
  image_received: "Image received", image_validated: "Image validated", image_normalized: "Image normalized",
  face_detected: "Face detected", analysis_completed: "Analysis completed", comparison_initiated: "Comparison initiated",
  candidate_returned: "Candidate returned", review_completed: "Review completed", receipt_generated: "Receipt generated",
  processing_failure: "Processing failure", operation_cancelled: "Cancellation requested",
};
const text = (node, value) => { node.textContent = value ?? "—"; };
const display = (value) => words[value] ?? value;
const timestamp = (value) => value ? new Date(value * 1000).toLocaleString() : "—";
const clock = (value) => new Date(value * 1000).toLocaleTimeString("en-GB");
const number = (value) => value === null || value === undefined ? "—" : Number(value).toLocaleString();
const ms = (value) => value == null ? "—" : `${Math.round(value)} ms`;
const size = (value) => {
  if (value == null) return "—";
  if (value < 1024) return `${value} B`;
  const power = Math.min(3, Math.floor(Math.log(value) / Math.log(1024)));
  return `${(value / 1024 ** power).toFixed(1)} ${["B", "KiB", "MiB", "GiB"][power]}`;
};

function el(tag, value, className) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (value != null) text(node, value);
  return node;
}

function makeButton(label, fn, className) {
  const button = el("button", label, className);
  button.type = "button";
  button.addEventListener("click", () => safely(fn));
  return button;
}

function row(label, detail, fn) {
  const button = makeButton("", fn, "row");
  button.append(el("span", label), el("small", detail));
  return button;
}

function notice(message, error = false) {
  const node = $("notice");
  text(node, message);
  node.classList.toggle("error", error);
  node.hidden = !message;
}

async function safely(fn) {
  try { await fn(); } catch (error) { notice(error.message, true); }
}

async function api(action, data = {}) {
  const response = await fetch("/api/v1", {
    method: "POST", credentials: "omit", cache: "no-store",
    headers: {"Content-Type": "application/json", "X-Spectre-Access": runtime.token},
    body: JSON.stringify({action, data}),
  });
  const result = await response.json();
  if (response.status === 401) {
    runtime.token = "";
    sessionStorage.removeItem("spectre-access");
  }
  if (!response.ok) throw new Error(result.error || "Local request failed.");
  return result;
}

function metrics(node, entries) {
  node.replaceChildren(...entries.flatMap(([name, value]) => [el("dt", name), el("dd", value)]));
}

function image(node, encoded) {
  node.hidden = !encoded;
  if (encoded) node.src = `data:image/webp;base64,${encoded}`;
  else node.removeAttribute("src");
}

function thumbnail(encoded, alt) {
  const img = el("img");
  img.alt = alt || "";
  img.loading = "lazy";
  image(img, encoded);
  return img;
}

function options(node, entries) {
  const current = node.value;
  node.replaceChildren(...entries.map(([value, title]) => {
    const option = el("option", title);
    option.value = value;
    return option;
  }));
  if (entries.some(([value]) => value === current)) node.value = current;
}

function fileData(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error("The selected file could not be read."));
    reader.onload = () => resolve(reader.result.split(",", 2)[1]);
    reader.readAsDataURL(file);
  });
}

function field(name, title, settings = {}) {
  const label = el("label", title);
  const control = el(settings.tag || "input");
  for (const [key, value] of Object.entries(settings)) {
    if (key !== "tag" && key !== "choices") control[key] = value;
  }
  control.name = name;
  if (settings.choices) options(control, settings.choices);
  label.append(control);
  return label;
}

function checkbox(name, title) {
  const label = el("label", null, "check");
  const input = el("input");
  input.type = "checkbox";
  input.name = name;
  label.append(input, document.createTextNode(title));
  return label;
}

function formData(form) { return Object.fromEntries(new FormData(form)); }

function dialog(title, contents) {
  text($("detail-title"), title);
  $("dialog-content").replaceChildren(contents);
  if (!$("detail-dialog").open) $("detail-dialog").showModal();
}

function formPanel(fields, label, handler) {
  const form = el("form", null, "stack");
  const button = el("button", label, "primary");
  form.append(...fields, button);
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (button.disabled) return;
    button.disabled = true;
    safely(async () => {
      try { await handler(formData(form), form); } finally { button.disabled = false; }
    });
  });
  return form;
}

function switchView() {
  const known = ["operations", "registry", "cases", "history", "diagnostics"];
  const view = known.includes(location.hash.slice(1)) ? location.hash.slice(1) : "operations";
  document.querySelectorAll(".view").forEach((node) => { node.hidden = node.id !== view; });
  document.querySelectorAll("nav a").forEach((link) => {
    if (link.hash === `#${view}`) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if (!runtime.state) return;
  if (view === "registry") safely(loadRegistry);
  if (view === "cases") safely(loadCases);
  if (view === "history") safely(loadHistory);
  if (view === "diagnostics") safely(loadDiagnostics);
  if (view === "operations") requestAnimationFrame(drawLandmarks);
}

function displayState(state, system = null) {
  runtime.state = state;
  const jobs = state.jobs;
  if (system?.cpu_percent != null) runtime.hostMetrics = system;
  const host = runtime.hostMetrics;
  text($("network"), "● LOCAL / OFFLINE");
  text($("registry-size"), `${number(state.registry.reference_count)} REFERENCES`);
  text($("model-footer"), state.model.toUpperCase());
  $("demo-controls").hidden = $("demo-tag").hidden = state.mode !== "demo";
  $("lock").hidden = false;
  metrics($("quick-metrics"), [
    ["Worker", jobs.active ? "1 active" : "Idle"], ["Registry subjects", number(state.registry.subjects)],
    ["CPU / memory",host ? `${host.cpu_percent}% / ${size(host.memory_used)}` : "—"],
    ["Database / free disk",host ? `${size(state.db_bytes)} / ${size(host.disk_free)}` : size(state.db_bytes)],
    ["Failed operations", number(jobs.failed ?? 0)],
    ["Mean duration", ms(jobs.average_ms)], ["Last completion", timestamp(jobs.last_completed)],
  ]);
}

async function refresh() {
  const [state, cases, portraits] = await Promise.all([api("state"), api("cases"), api("portraits")]);
  displayState(state);
  runtime.cases = cases;
  const open = cases.filter((item) => item.status === "open").map((item) => [item.id, item.title]);
  options($("op-case"), [["", "No case selected"], ...open]);
  options($("history-filter").elements.case_id, [["", "All"], ...cases.map((item) => [item.id, item.title])]);
  $("portraits").replaceChildren(...portraits.map((item) => {
    const button = makeButton("", () => showDossier(item.id));
    button.append(thumbnail(item.thumbnail, ""), el("span", item.name || item.id.slice(0, 8)));
    return button;
  }));
  if (!portraits.length) $("portraits").append(el("p", "No active reference portraits.", "muted"));
  updateScope();
}

function updateScope() {
  const scope = $("scope").value;
  $("authorized-row").hidden = scope === "analysis";
  text($("scope-title"), $("scope").selectedOptions[0].text.toUpperCase());
}

async function pollTelemetry() {
  if (!runtime.token || document.hidden || $("operations").hidden || runtime.active) return;
  try {
    const result = await api("telemetry");
    displayState(result.application,result.system);
  } catch { /* Explicit diagnostics reports service failures. */ }
}

async function unlock(code) {
  runtime.token = code;
  await refresh();
  sessionStorage.setItem("spectre-access", code);
  $("access-code").value = "";
  if ($("access-dialog").open) $("access-dialog").close();
  switchView();
  document.body.classList.add("unlocked");
  pollTelemetry();
}

function setFile(file) {
  if (runtime.active) return;
  if (file && file.size > runtime.state.max_bytes) throw new Error(`File exceeds ${size(runtime.state.max_bytes)}.`);
  runtime.file = file;
  runtime.result = null;
  runtime.selected = 0;
  $("face-row").hidden = true;
  $("analyze").disabled = !file;
  text($("analyze"), "Analyze image");
  text($("file-label"), file?.name || "Select file");
  if (runtime.previewURL) URL.revokeObjectURL(runtime.previewURL);
  runtime.previewURL = file ? URL.createObjectURL(file) : null;
  renderOperation(null);
  if (runtime.previewURL) {
    showPreview(runtime.previewURL);
    metrics($("input-meta"), [["File size", size(file.size)], ["Status", "Awaiting validation"]]);
  }
}

function showPreview(src) {
  $("image-plane").hidden = !src;
  $("viewport-placeholder").hidden = Boolean(src);
  if (src) $("probe-image").src = src;
  else $("probe-image").removeAttribute("src");
}

function drawLandmarks() {
  const canvas = $("landmarks");
  const img = $("probe-image");
  const w = img.clientWidth;
  const h = img.clientHeight;
  const scale = window.devicePixelRatio || 1;
  canvas.width = Math.round(w * scale);
  canvas.height = Math.round(h * scale);
  if (!w || !h || !Array.isArray(runtime.result?.faces)) return;
  const context = canvas.getContext("2d");
  context.scale(scale, scale);
  context.font = "11px monospace";
  runtime.result.faces.forEach((face, index) => {
    const [x, y, width, height] = face.box;
    context.strokeStyle = index === runtime.result.selected ? "#b1e6bd" : "#dabc8c";
    context.fillStyle = context.strokeStyle;
    context.lineWidth = 1;
    context.strokeRect(x*w, y*h, width*w, height*h);
    context.fillText(`FACE ${index + 1}`, Math.max(4, x*w), Math.max(13, y*h - 6));
    const points = face.points.map(([px, py]) => [px*w, py*h]);
    if ($("wire").checked) {
      context.beginPath();
      for (const [from, to] of [[0,1],[0,2],[1,2],[2,3],[2,4],[3,4]]) {
        context.moveTo(...points[from]);
        context.lineTo(...points[to]);
      }
      context.globalAlpha = .67;
      context.stroke();
      context.globalAlpha = 1;
    }
    for (const point of points) {
      context.beginPath();
      context.arc(...point, 2.7, 0, Math.PI * 2);
      context.fill();
    }
  });
}

function renderEvents(events, replay = false) {
  text($("event-marker"), replay ? "PRESENTATION REPLAY" : "RECORDED");
  const nodes = events.map((entry) => {
    const li = el("li");
    const time = el("time", clock(entry.time));
    time.dateTime = new Date(entry.time * 1000).toISOString();
    li.append(time, el("span", eventNames[entry.kind] ?? entry.kind));
    return li;
  });
  $("events").replaceChildren(...nodes);
  if (!nodes.length) $("events").append(el("li", "Events appear when processing begins.", "muted"));
  $("events").scrollTop = $("events").scrollHeight;
}

function replayEvents(result) {
  if (document.body.dataset.presentation !== "cinematic" || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  const key = ++runtime.replay;
  const entries = result.events || [];
  const outer = $("operations");
  outer.classList.add("replay");
  entries.forEach((_, index) => {
    setTimeout(() => {
      if (runtime.replay !== key) return;
      renderEvents(entries.slice(0, index + 1), true);
      if (index === entries.length - 1) {
        setTimeout(() => {
          if (runtime.replay !== key) return;
          renderEvents(entries);
          outer.classList.remove("replay");
        }, 350);
      }
    }, index * 180);
  });
}

function renderCandidates(result) {
  const list = result?.candidates || [];
  const candidate = list[runtime.selected];
  const scores = list.map((item, index) => {
    const node = row(item.name || item.subject.slice(0, 8), Number(item.score).toFixed(3), () => {
      runtime.selected = index;
      renderCandidates(result);
      $("candidate-list").children[index].focus();
    });
    node.classList.toggle("selected", index === runtime.selected);
    node.setAttribute("aria-pressed", index === runtime.selected);
    return node;
  });
  $("candidate-list").replaceChildren(...scores);
  image($("aligned"), result?.aligned);
  image($("reference"), candidate?.thumbnail);
  $("review-actions").hidden = $("open-subject").hidden = !candidate;
  $("enlarge-pair").hidden = !candidate || !result?.aligned;
  document.querySelector('[data-review="confirmed"]').disabled = result?.status !== "candidate" || runtime.selected !== 0;
  text($("review-state"), candidate?.decision?.toUpperCase() || (candidate ? "NEEDS REVIEW" : "PENDING"));
  const a = result?.quality;
  const b = candidate?.quality;
  if (candidate) {
    text($("candidate-caption"), `Cosine similarity ${candidate.score.toFixed(3)} · raw model score${a && b ? ` · sharpness ${a.sharpness} / ${b.sharpness}` : ""}`);
  } else {
    text($("candidate-caption"), result?.scope !== "analysis" && result?.status ? display(result.status) : "Candidates appear after an authorized comparison.");
  }
}

function renderOperation(result) {
  runtime.replay += 1;
  $("operations").classList.remove("replay");
  runtime.result = result;
  const measured = result?.summary;
  const flags = [...(result?.warnings || [])];
  if (result?.error) flags.push(result.error);
  $("analysis-flags").replaceChildren(...flags.map((flag) => el("p", flag)));
  text($("analysis-state"), result ? display(result.status).toUpperCase() : "READY");
  text($("vision-info"), measured?.detect_ms == null ? "" : `DETECTION ${ms(measured.detect_ms)}`);
  text($("comparison-count"), result?.evaluated != null && result.scope !== "analysis" ? `${number(result.evaluated)} eligible references evaluated` : "");
  showPreview(result?.preview ? `data:image/webp;base64,${result.preview}` : null);
  $("landmarks").classList.remove("rendered");
  requestAnimationFrame(() => { drawLandmarks(); if (result?.faces?.length) $("landmarks").classList.add("rendered"); });
  metrics($("input-meta"), [
    ["Dimensions", measured ? `${measured.width} × ${measured.height}` : "—"],
    ["File size", size(measured?.bytes)], ["Detected faces", number(measured?.faces)],
    ["Quality", result?.quality ? `${result.quality.sharpness} sharpness` : "—"], ["Duration", ms(result?.milliseconds)],
  ]);
  renderCandidates(result);
  renderEvents(result?.events || []);
}

async function runAnalysis(encoded, settings = {}) {
  if (runtime.active) return;
  const scope = settings.scope || $("scope").value;
  const caseID = settings.caseID ?? $("op-case").value;
  const authorized = settings.authorized ?? $("authorized").checked;
  if (scope !== "analysis" && !authorized) throw new Error("Confirm authorization for this comparison.");
  if (scope === "case" && !caseID) throw new Error("Select an open case.");
  const id = crypto.randomUUID();
  runtime.active = id;
  runtime.selected = 0;
  $("cancel").hidden = false;
  $("cancel").disabled = false;
  $("analyze").disabled = $("demo-run").disabled = $("demo-reset").disabled = true;
  $("viewport").classList.add("running");
  text($("analysis-state"), "PROCESSING");
  notice("");
  const observer = setInterval(async () => {
    try {
      const state = await api("operation", {id});
      if (runtime.active === id) renderEvents(state.events || []);
    } catch { /* The operation may still be starting. */ }
  }, 400);
  try {
    const result = await api("job", {id, image: encoded, scope, authorized, face: settings.face ?? null,
      case_id: scope === "registry" ? "" : caseID});
    renderOperation(result);
    if (result.status === "select_face") {
      options($("face"), result.faces.map((_, index) => [String(index), `Face ${index + 1}`]));
      $("face-row").hidden = false;
      runtime.lastEncoded = encoded;
      runtime.lastSettings = settings;
      text($("analyze"), "Analyze selected face");
    } else {
      $("face-row").hidden = true;
      runtime.lastEncoded = null;
      text($("analyze"), "Analyze image");
    }
    replayEvents(result);
    await refresh();
  } finally {
    clearInterval(observer);
    runtime.active = null;
    $("viewport").classList.remove("running");
    $("cancel").hidden = true;
    $("analyze").disabled = !(runtime.file || runtime.lastEncoded);
    $("demo-run").disabled = $("demo-reset").disabled = false;
  }
}

async function openOperation(id) {
  location.hash = "operations";
  runtime.selected = 0;
  const result = await api("operation", {id});
  renderOperation(result);
  if (result.summary) notice("Recorded operation opened. The probe image was discarded after processing.");
}

async function showReceipts(id = "") {
  const receipts = await api("receipts", {id});
  const listing = el("div", null, "stack");
  for (const receipt of receipts) {
    const data = JSON.parse(receipt.payload);
    const node = el("details");
    const line = el("summary", `${data.action.replaceAll("_"," ")} · ${data.outcome}`);
    node.append(line, el("p", timestamp(data.time), "muted"), el("code", receipt.id, "details-text"),
      el("p", `HMAC ${receipt.mac}`, "details-text muted"));
    listing.append(node);
  }
  if (!receipts.length) listing.append(el("p", "No receipts recorded.", "muted"));
  dialog("Evidence receipts", listing);
}

function pages(node, offset, count, change) {
  const previous = makeButton("Previous", () => change(Math.max(0, offset - 50)));
  const next = makeButton("Next", () => change(offset + 50));
  previous.disabled = offset === 0;
  next.disabled = count < 50;
  node.replaceChildren(previous, el("small", `PAGE ${offset / 50 + 1}`), next);
}

async function loadRegistry() {
  const offset = runtime.registryOffset;
  const rows = await api("registry", {...formData($("registry-search")), offset});
  $("subject-list").replaceChildren(...rows.map((item) => row(item.name || item.alias || item.id, item.status, () => showDossier(item.id))));
  if (!rows.length) $("subject-list").append(el("p", "No subject records found.", "muted"));
  pages($("registry-pages"), offset, rows.length, (n) => { runtime.registryOffset = n; return loadRegistry(); });
}

function editSubject(subject) {
  const editing = Boolean(subject);
  const fields = [
    field("name","Display name",{maxLength:120,value:subject?.name || ""}),
    field("alias","Alias",{maxLength:80,value:subject?.alias || ""}),
    field("notes","Notes",{tag:"textarea",maxLength:2000,value:subject?.notes || ""}),
  ];
  if (!editing) fields.push(
    field("consent_record","Consent record or reference",{tag:"textarea",required:true,maxLength:500}),
    field("scope","Consent scope",{tag:"select",choices:[["comparison","Local comparison"],["comparison_export","Local comparison and protected export"]]}),
    field("days","Days until expiration",{type:"number",min:1,max:3650,value:30,required:true}),
    checkbox("consent","I have documented the participant’s consent for the selected scope."),
  );
  dialog(editing ? "Edit subject" : "Create authorized subject", formPanel(fields, editing ? "Save changes" : "Create subject", async (data) => {
    if (!editing && data.consent !== "on") throw new Error("Explicit consent is required.");
    const result = await api(editing ? "subject_update" : "subject_create",
      editing ? {...data,id:subject.id} : {...data,consent:true,days:Number(data.days)});
    $("detail-dialog").close();
    await refresh();
    await loadRegistry();
    await showDossier(result.id);
  }));
}

function enrollment(subject) {
  const selectFiles = field("files","Reference images",{type:"file",accept:"image/jpeg,image/png,image/webp",multiple:true,required:true});
  const fields = [selectFiles, checkbox("authorized","These reference images are covered by the recorded consent.")];
  if (runtime.state.retain_original) fields.push(checkbox("retain","Retain encrypted originals for this enrollment."));
  const report = el("div", null, "stack");
  const form = formPanel(fields, "Enroll references", async (data, node) => {
    if (data.authorized !== "on") throw new Error("Confirm permission to enroll these images.");
    const files = Array.from(node.elements.files.files);
    if (files.length > 30) throw new Error("Select at most 30 reference images per batch.");
    report.replaceChildren();
    for (const file of files) {
      const result = el("p", `${file.name} · Processing`, "muted");
      report.append(result);
      try {
        if (file.size > runtime.state.max_bytes) throw new Error("Image exceeds configured limits.");
        const encoded = await fileData(file);
        let output = await api("job", {kind:"enroll",id:crypto.randomUUID(),scope:"analysis",image:encoded,
          subject:subject.id,retain_original:data.retain === "on"});
        if (output.status === "select_face") {
          const choices = el("div",null,"stack");
          choices.append(thumbnail(output.preview,"Reference with multiple faces"));
          const pick = await chooseFace(output, choices, report);
          if (pick !== null) {
            output = await api("job", {kind:"enroll",id:crypto.randomUUID(),scope:"analysis",image:encoded,
              subject:subject.id,retain_original:data.retain === "on",face:pick});
          }
        }
        text(result, `${file.name} · ${output.error || display(output.status)}`);
      } catch (error) { text(result, `${file.name} · ${error.message}`); }
    }
    await refresh();
    await showDossier(subject.id);
  });
  form.append(report);
  dialog("Enroll authorized references", form);
}

function chooseFace(output, choices, report) {
  const wrapped = el("div", null, "selection-preview");
  const preview = choices.firstChild;
  wrapped.append(preview);
  preview.addEventListener("load", () => {
    for (const [index, face] of output.faces.entries()) {
      const [x,y,w,h] = face.box;
      const overlay = document.createElementNS("http://www.w3.org/2000/svg","svg");
      overlay.setAttribute("viewBox","0 0 1000 1000");
      overlay.setAttribute("preserveAspectRatio","none");
      const rect = document.createElementNS("http://www.w3.org/2000/svg","rect");
      rect.setAttribute("x", x*1000); rect.setAttribute("y", y*1000);
      rect.setAttribute("width", w*1000); rect.setAttribute("height", h*1000);
      rect.setAttribute("class","selection-box");
      const label = document.createElementNS("http://www.w3.org/2000/svg","text");
      label.setAttribute("x", x*1000+5); label.setAttribute("y", y*1000+35);
      label.textContent = String(index+1);
      overlay.append(rect,label); wrapped.append(overlay);
    }
  }, {once:true});
  choices.append(wrapped);
  report.append(choices);
  return new Promise((resolve) => {
    const modal = $("detail-dialog");
    const finish = (index) => {
      choices.remove();
      modal.removeEventListener("close", onClose);
      resolve(index);
    };
    const onClose = () => finish(null);
    modal.addEventListener("close", onClose);
    const actions = el("div",null,"actions");
    choices.append(actions);
    output.faces.forEach((_,index) => actions.append(makeButton(`Face ${index + 1}`, () => finish(index))));
    actions.append(makeButton("Skip image", () => finish(null)));
  });
}

function savePackage(packageFile, name) {
  const link = el("a");
  const url = URL.createObjectURL(new Blob([JSON.stringify(packageFile)], {type:"application/json"}));
  link.href = url;
  link.download = `spectre-${name}.json`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function exportDialog(action, id) {
  dialog("Create protected export", formPanel([
    field("phrase","Export passphrase (at least 16 characters)",{type:"password",minLength:16,maxLength:256,required:true}),
  ],"Download package", async ({phrase}) => {
    const payload = await api(action,{id,phrase});
    savePackage(payload, action === "export_case" ? "case" : "registry");
    $("detail-dialog").close();
  }));
}

async function showDossier(id) {
  const subject = await api("subject", {id});
  if (location.hash !== "#registry") location.hash = "registry";
  const detail = $("subject-detail");
  const info = el("dl", null, "metrics");
  metrics(info, [["Identifier",subject.id],["Status",subject.status],["Scope",subject.scope.replaceAll("_"," ")],
    ["Enrolled",timestamp(subject.created)],["Updated",timestamp(subject.updated)],["Expires",timestamp(subject.expires)],
    ["Consent record",subject.consent_record],["Case links",subject.cases.length]]);
  const controls = el("div",null,"actions");
  if (subject.status !== "revoked") controls.append(makeButton("Edit",() => editSubject(subject)));
  if (subject.status === "active") {
    controls.append(makeButton("Enroll references",() => enrollment(subject)));
    if (subject.scope === "comparison_export") controls.append(makeButton("Export protected",() => exportDialog("export_subject",id)));
  }
  const change = async (status) => {
    const labels = {revoked:"Revoke consent and erase this subject’s references?",deleted:"Delete this dossier and all its references and associated results?"};
    if (labels[status] && !confirm(labels[status])) return;
    await api("subject_status",{id,status});
    renderOperation(null);
    await refresh();
    await loadRegistry();
    if (status === "deleted") detail.replaceChildren(el("p","Subject deleted.","muted"));
    else await showDossier(id);
  };
  if (subject.status === "active") controls.append(makeButton("Deactivate",() => change("inactive")));
  if (subject.status === "inactive") controls.append(makeButton("Reactivate",() => change("active")));
  if (subject.status !== "revoked") controls.append(makeButton("Revoke consent",() => change("revoked")));
  controls.append(makeButton("Delete subject",() => change("deleted")));
  const gallery = el("div",null,"gallery");
  for (const item of subject.references) {
    const figure = el("figure");
    figure.append(thumbnail(item.thumbnail,"Reference face"),el("figcaption",`${size(item.bytes)} · ${item.quality.sharpness} sharpness`,"muted"),
      el("small",timestamp(item.created)));
    gallery.append(figure);
  }
  if (!subject.references.length) gallery.append(el("p","No reference images.","muted"));
  const activity = el("div",null,"stack");
  for (const job of subject.history) activity.append(row(display(job.status),timestamp(job.created),() => openOperation(job.id)));
  if (!subject.history.length) activity.append(el("p","No linked enrollment operations.","muted"));
  detail.replaceChildren(el("h3",subject.name || subject.alias || "Unnamed subject"),info,controls,
    el("p",subject.notes,"details-text"),el("h3","Reference gallery"),gallery,el("h3","Enrollment history"),activity);
}

async function loadCases() {
  runtime.cases = await api("cases");
  const list = $("case-list");
  list.replaceChildren(...runtime.cases.map((item) => row(item.title,item.status,() => showCase(item.id))));
  if (!runtime.cases.length) list.append(el("p","No cases created.","muted"));
}

function editCase(item) {
  const status = field("status","Case status",{tag:"select",choices:[["open","Open"],["closed","Closed"]]});
  status.lastChild.value = item?.status ?? "open";
  dialog(item ? "Edit case" : "Create case", formPanel([
    field("title","Case title",{required:true,value:item?.title || "",maxLength:120}),
    field("description","Description",{tag:"textarea",value:item?.description || "",maxLength:2000}),
    field("notes","Notes",{tag:"textarea",value:item?.notes || "",maxLength:4000}),status,
  ],"Save case",async (data) => {
    const result = await api("case_save",{...data,id:item?.id || ""});
    $("detail-dialog").close();
    await refresh();
    await loadCases();
    await showCase(result.id);
  }));
}

async function showCase(id) {
  const item = await api("case",{id});
  const info = el("dl",null,"metrics");
  metrics(info,[["Case ID",id],["Status",item.status],["Opened",timestamp(item.created)],["Updated",timestamp(item.updated)]]);
  const details = $("case-detail");
  const controls = el("div",null,"actions");
  controls.append(makeButton("Edit",() => editCase(item)),makeButton("Protected timeline export",() => exportDialog("export_case",id)));
  if (item.status === "open") controls.append(makeButton("Use in operations",() => {
    $("op-case").value = id;
    $("scope").value = "case";
    $("authorized").checked = false;
    updateScope();
    location.hash = "operations";
  }));
  const linked = el("div",null,"stack");
  const members = new Set(item.subjects.map(({subject_id}) => subject_id));
  for (const subjectID of members) {
    const group = el("div",null,"actions");
    group.append(makeButton(subjectID,() => showDossier(subjectID)));
    if (item.status === "open") group.append(makeButton("Remove",async () => {
      await api("case_link",{id,subject:subjectID,remove:true});
      await showCase(id);
    }));
    linked.append(group);
  }
  const timeline = el("div",null,"stack");
  for (const job of item.timeline) timeline.append(row(display(job.status),timestamp(job.created),() => openOperation(job.id)));
  if (!item.timeline.length) timeline.append(el("p","No case operations.","muted"));
  details.replaceChildren(el("h3",item.title),info,controls,el("p",item.description,"details-text"),
    el("p",item.notes,"details-text"),el("h3","Authorized subjects"),linked);
  if (item.status === "open") {
    details.append(formPanel([field("subject","Active subject ID",{required:true,maxLength:64})],"Add to case",async (data) => {
      await api("case_link",{id,subject:data.subject});
      await showCase(id);
    }));
  }
  const attachments = el("div",null,"stack");
  for (const artifact of item.artifacts) {
    const actions = el("div",null,"history-row");
    actions.append(row(artifact.name,`expires ${timestamp(artifact.expires)}`,async () => {
      const file = await api("artifact_get",{id:artifact.id});
      dialog(file.name,el("p",file.contents,"details-text"));
    }),makeButton("Delete",async () => {
      if (!confirm("Delete this retained case artifact?")) return;
      await api("artifact_delete",{id:artifact.id});
      await showCase(id);
    }));
    attachments.append(actions);
  }
  if (!item.artifacts.length) attachments.append(el("p","No retained artifacts.","muted"));
  details.append(el("h3","Case timeline"),timeline,el("h3","Text artifacts"),attachments);
  if (item.status === "open") details.append(makeButton("Attach text artifact",() => {
    dialog("Attach a retained text file",formPanel([
      field("file","Text, Markdown or JSON",{type:"file",accept:".txt,.md,.json,.csv",required:true}),
      field("days","Days until expiration",{type:"number",min:1,max:3650,value:30,required:true}),
      checkbox("authorized","I have permission to retain this case artifact."),
    ],"Attach file",async (data) => {
      if (data.file.size > 262144 || !/\.(txt|md|json|csv)$/i.test(data.file.name)) throw new Error("Select a supported text file up to 256 KiB.");
      const contents = new TextDecoder("utf-8",{fatal:true}).decode(await data.file.arrayBuffer());
      if (contents.includes("\0")) throw new Error("Select a plain text artifact.");
      await api("artifact_add",{case_id:id,name:data.file.name,contents,days:Number(data.days),authorized:data.authorized==="on"});
      $("detail-dialog").close();
      await showCase(id);
    }));
  }));
}

async function loadHistory() {
  const filters = formData($("history-filter"));
  const offset = runtime.historyOffset;
  if (filters.after) filters.after = new Date(`${filters.after}T00:00:00`).getTime()/1000;
  else delete filters.after;
  if (filters.before) filters.before = new Date(`${filters.before}T23:59:59.999`).getTime()/1000;
  else delete filters.before;
  const rows = await api("history",{...filters,offset});
  const list = $("history-list");
  list.replaceChildren(...rows.map((job) => {
    const group = el("div",null,"history-row");
    group.append(row(`${display(job.status)} · ${job.kind}`, `${timestamp(job.created)} · ${ms(job.milliseconds)}`, () => openOperation(job.id)),
      makeButton("Receipts",() => showReceipts(job.id)));
    return group;
  }));
  if (!rows.length) list.append(el("p","No matching operations.","muted"));
  pages($("history-pages"),offset,rows.length,(n) => { runtime.historyOffset = n; return loadHistory(); });
}

async function loadDiagnostics() {
  const {application:a,system:s} = await api("diagnostics");
  metrics($("system-metrics"), [
    ["SPECTRE",a.version],["Runtime",a.runtime],["Mode",a.mode],["CPU utilization",s.cpu_percent == null ? "—" : `${s.cpu_percent}%`],
    ["Memory",`${size(s.memory_used)} / ${size(s.memory_total)}`],["Free disk",size(s.disk_free)],["Database",size(a.db_bytes)],
    ["Thumbnails",size(a.registry.thumbnail_bytes)],["Encrypted reference payloads",size(a.registry.encrypted_bytes)],
    ["Active jobs",number(a.jobs.active ?? 0)],["Completed jobs",number(a.jobs.total-(a.jobs.active ?? 0)-(a.jobs.failed ?? 0))],
    ["Failed jobs",number(a.jobs.failed ?? 0)],["Mean duration",ms(a.jobs.average_ms)],["Last completion",timestamp(a.jobs.last_completed)],
    ["Last integrity check",timestamp(Number(a.integrity_checked[0]?.value))],
  ]);
  $("model-list").replaceChildren(...(s.models || []).map((model) => {
    const card = el("div",null,"stack");
    card.append(el("h3",`${model.name} · ${model.version}`),el("p",`${model.verified ? "SHA-256 verified" : "Missing or invalid"} · ${size(model.bytes)} · ${model.license}`,"muted"),
      el("small",model.sha256,"details-text"));
    return card;
  }));
  if (s.error) $("model-list").append(el("p",s.error,"flags"));
  $("model-list").append(makeButton("Browse evidence receipts",() => showReceipts()));
}

async function demoRun() {
  const scenario = $("scenario").value;
  const title = {ambiguous:"Ambiguous synthetic comparison",revoked:"Revoked synthetic enrollment"}[scenario] || "Synthetic reference validation";
  const selected = runtime.cases.find((item) => item.title === title);
  if (!selected) throw new Error("Reset the demo to load the synthetic registry.");
  const name = {ambiguous:"probe",failure:"failure",revoked:"stone"}[scenario] || scenario;
  const payload = await api("fixture",{name});
  setFile(null);
  $("scope").value = "case";
  $("op-case").value = selected.id;
  $("authorized").checked = true;
  updateScope();
  text($("file-label"), `Synthetic fixture · ${scenario}`);
  await runAnalysis(payload.image,{scope:"case",caseID:selected.id,authorized:true});
}

function bind() {
  window.addEventListener("hashchange",switchView);
  $("access-dialog").addEventListener("cancel",(event) => event.preventDefault());
  $("access-form").addEventListener("submit",async (event) => {
    event.preventDefault();
    try { await unlock($("access-code").value.trim()); } catch (error) { text($("access-error"),error.message); }
  });
  $("lock").addEventListener("click",() => { sessionStorage.removeItem("spectre-access"); location.reload(); });
  $("close-detail").addEventListener("click",() => $("detail-dialog").close());
  $("fullscreen").addEventListener("click",() => safely(() => document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()));
  document.addEventListener("fullscreenchange",() => text($("fullscreen"),document.fullscreenElement ? "Exit full screen" : "Full screen"));
  $("presentation").addEventListener("change",() => {
    document.body.dataset.presentation = $("presentation").value;
    runtime.replay += 1;
    $("operations").classList.remove("replay");
    renderEvents(runtime.result?.events || []);
  });
  $("scope").addEventListener("change",() => { $("authorized").checked = false; updateScope(); });
  $("upload").addEventListener("change",(event) => safely(() => setFile(event.target.files[0] || null)));
  $("drop").addEventListener("dragover",(event) => { event.preventDefault(); $("drop").classList.add("drag"); });
  $("drop").addEventListener("dragleave",() => $("drop").classList.remove("drag"));
  $("drop").addEventListener("drop",(event) => {
    event.preventDefault(); $("drop").classList.remove("drag"); safely(() => setFile(event.dataTransfer.files[0]));
  });
  $("wire").addEventListener("change",drawLandmarks);
  $("probe-image").addEventListener("load",drawLandmarks);
  new ResizeObserver(drawLandmarks).observe($("probe-image"));
  $("analyze").addEventListener("click",() => safely(async () => {
    if (runtime.lastEncoded && !$("face-row").hidden) {
      await runAnalysis(runtime.lastEncoded,{...runtime.lastSettings,face:Number($("face").value)});
    } else if (runtime.file) await runAnalysis(await fileData(runtime.file));
  }));
  $("cancel").addEventListener("click",() => safely(async () => {
    if (!runtime.active) return;
    await api("cancel",{id:runtime.active});
    $("cancel").disabled = true;
    text($("analysis-state"),"CANCELLING");
  }));
  for (const button of document.querySelectorAll("[data-review]")) button.addEventListener("click",() => safely(async () => {
    const operation = runtime.result;
    const candidate = operation.candidates[runtime.selected];
    await api("review",{id:operation.id,ref:candidate.ref,decision:button.dataset.review});
    const saved = await api("operation",{id:operation.id});
    renderOperation({...operation,...saved,events:saved.events});
    notice("Review decision recorded.");
  }));
  $("enlarge-pair").addEventListener("click",() => {
    const result = runtime.result;
    const candidate = result?.candidates[runtime.selected];
    if (!candidate || !result.aligned) return;
    const wrapper = el("div",null,"stack");
    const pair = el("div",null,"enlarged-pair");
    pair.append(thumbnail(result.aligned,"Aligned probe"),thumbnail(candidate.thumbnail,"Aligned reference"));
    wrapper.append(pair);
    if (result.quality && candidate.quality) {
      const quality = el("dl",null,"metrics");
      metrics(quality,[
        ["Sharpness · probe / reference",`${result.quality.sharpness} / ${candidate.quality.sharpness}`],
        ["Exposure · probe / reference",`${result.quality.brightness} / ${candidate.quality.brightness}`],
        ["Face pixels · probe / reference",`${result.quality.face_px} / ${candidate.quality.face_px}`],
      ]);
      wrapper.append(quality);
    }
    dialog("Aligned face comparison",wrapper);
  });
  $("open-subject").addEventListener("click",() => safely(() => showDossier(runtime.result.candidates[runtime.selected].subject)));
  $("demo-run").addEventListener("click",() => safely(demoRun));
  $("demo-reset").addEventListener("click",() => safely(async () => {
    if (!confirm("Reset the isolated demonstration data?")) return;
    $("demo-reset").disabled = $("demo-run").disabled = true;
    try { await api("demo_reset"); setFile(null); await refresh(); notice("Synthetic demonstration reset."); }
    finally { $("demo-reset").disabled = $("demo-run").disabled = false; }
  }));
  $("new-subject").addEventListener("click",() => editSubject());
  $("new-case").addEventListener("click",() => editCase());
  $("registry-search").addEventListener("submit",(event) => {
    event.preventDefault(); runtime.registryOffset = 0; safely(loadRegistry);
  });
  $("registry-import").addEventListener("submit",(event) => {
    event.preventDefault();
    safely(async () => {
      const form = event.currentTarget || $("registry-import");
      const data = formData(form);
      if (data.file.size > 5_100_000) throw new Error("Registry package exceeds the format limit.");
      const result = await api("import_subject",{package:JSON.parse(await data.file.text()),phrase:data.phrase,authorized:data.authorized === "on"});
      form.reset(); await refresh(); await loadRegistry(); await showDossier(result.id);
      notice(`Imported ${result.count} references.`);
    });
  });
  $("history-filter").addEventListener("submit",(event) => {
    event.preventDefault(); runtime.historyOffset = 0; safely(loadHistory);
  });
  $("refresh-diagnostics").addEventListener("click",() => safely(loadDiagnostics));
  $("verify").addEventListener("click",() => safely(async () => {
    const result = await api("verify");
    text($("integrity-result"),result.valid ? `Verified ${result.ledger.verified} receipts and database integrity.` : "Integrity verification failed.");
    await loadDiagnostics();
  }));
}

async function boot() {
  bind();
  setInterval(pollTelemetry,8000);
  renderOperation(null);
  switchView();
  if (runtime.token) {
    try { await unlock(runtime.token); return; } catch { sessionStorage.removeItem("spectre-access"); }
  }
  $("access-dialog").showModal();
}

boot();
