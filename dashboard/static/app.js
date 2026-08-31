const form = document.querySelector("#job-form");
const jobsEl = document.querySelector("#jobs");
const resultEl = document.querySelector("#result");
const messageEl = document.querySelector("#form-message");
const modalityEl = document.querySelector("#modality");
const submitButton = document.querySelector("#submit-button");
const fileInput = document.querySelector("#image-input");
const fileSummary = document.querySelector("#file-summary");
const moduleCards = document.querySelector("#module-cards");
const resultStatus = document.querySelector("#result-status");
const shutdownButton = document.querySelector("#shutdown-button");

let sessionToken = "";
let selectedJob = null;
let modules = [];

const escapeHtml = (value) => String(value ?? "").replace(
  /[&<>"']/g,
  (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character]),
);

const formatBytes = (bytes) => {
  if (!Number.isFinite(bytes) || bytes < 1) return "0 B";
  const units = ["B", "KB", "MB", "GB"];
  const level = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / (1024 ** level)).toFixed(level ? 1 : 0)} ${units[level]}`;
};

const formatTime = (value) => {
  if (!value) return "";
  return new Intl.DateTimeFormat("th-TH", { dateStyle: "short", timeStyle: "short" }).format(new Date(value));
};

async function api(path, options = {}) {
  const headers = new Headers(options.headers || {});
  if (options.method && options.method !== "GET") headers.set("X-MedAI-Token", sessionToken);
  const response = await fetch(path, { ...options, headers });
  let data;
  try {
    data = await response.json();
  } catch {
    data = { error: `HTTP ${response.status}` };
  }
  if (!response.ok) {
    const details = Array.isArray(data.issues) ? `: ${data.issues.join(", ")}` : "";
    throw new Error(`${data.error || "Request failed"}${details}`);
  }
  return data;
}

function renderModules() {
  moduleCards.innerHTML = modules.map((module) => {
    const score = Number.isFinite(module.capabilities) && Number.isFinite(module.capability_target)
      ? `<div class="capability"><span>${module.capabilities}/${module.capability_target} capabilities</span><progress max="${module.capability_target}" value="${module.capabilities}"></progress></div>`
      : "";
    return `<article class="module-card ${escapeHtml(module.status)}">
      <div class="module-top"><span class="module-code">${escapeHtml(module.id)}</span><span class="state-dot">${escapeHtml(module.status.replace("_", " "))}</span></div>
      <h3>${escapeHtml(module.label)}</h3>
      <p>${escapeHtml(module.stage)}</p>
      ${score}
      <small>${escapeHtml(module.decision)}</small>
    </article>`;
  }).join("");

  modalityEl.innerHTML = modules.map((module) => (
    `<option value="${escapeHtml(module.id)}" ${module.enabled ? "" : "disabled"}>${escapeHtml(module.label)}${module.enabled ? "" : " · unavailable"}</option>`
  )).join("");
  const firstReady = modules.find((module) => module.enabled);
  modalityEl.disabled = !firstReady;
  submitButton.disabled = !firstReady;
  if (firstReady) modalityEl.value = firstReady.id;
}

async function initialize() {
  try {
    const status = await api("/api/status");
    sessionToken = status.session_token;
    modules = status.modules || [];
    document.querySelector("#connection-label").textContent = status.desktop ? "Desktop · local only" : "Web · local only";
    document.querySelector("#app-version").textContent = `v${status.version}`;
    document.body.classList.add("connected");
    renderModules();
    await refreshJobs();
  } catch (error) {
    document.querySelector("#connection-label").textContent = "เชื่อมต่อไม่ได้";
    moduleCards.innerHTML = `<p class="error-box">${escapeHtml(error.message)}</p>`;
    messageEl.textContent = "เปิดแอปใหม่อีกครั้ง หรือตรวจ medai-app.log";
  }
}

fileInput.addEventListener("change", () => {
  const files = [...fileInput.files];
  const total = files.reduce((sum, file) => sum + file.size, 0);
  fileSummary.textContent = files.length
    ? `${files.length} ภาพ · ${formatBytes(total)}`
    : "ยังไม่ได้เลือกภาพ";
});

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  messageEl.className = "form-message";
  messageEl.textContent = "กำลังตรวจและเข้าคิวงาน…";
  submitButton.disabled = true;
  try {
    const data = await api("/api/jobs", { method: "POST", body: new FormData(form) });
    selectedJob = data.id;
    messageEl.classList.add("success-text");
    messageEl.textContent = `รับงาน ${data.id.slice(0, 8)} แล้ว · ระบบจะประมวลผลตามคิว`;
    fileInput.value = "";
    fileSummary.textContent = "ยังไม่ได้เลือกภาพ";
    await refreshJobs();
  } catch (error) {
    messageEl.classList.add("error-text");
    messageEl.textContent = error.message;
  } finally {
    submitButton.disabled = !modules.some((module) => module.enabled);
  }
});

function jobLabel(job) {
  return modules.find((module) => module.id === job.modality)?.label || job.modality;
}

async function refreshJobs() {
  try {
    const jobs = await api("/api/jobs");
    document.querySelector("#job-count").textContent = `${jobs.length} งาน`;
    if (!jobs.length) {
      jobsEl.innerHTML = "<p class='empty'>ยังไม่มีงานในเครื่องนี้</p>";
      return;
    }
    jobsEl.innerHTML = "";
    jobs.slice().reverse().forEach((job) => {
      const element = document.createElement("button");
      element.type = "button";
      element.className = `job ${job.id === selectedJob ? "selected" : ""}`;
      element.innerHTML = `<span class="job-main"><strong>${escapeHtml(jobLabel(job))}</strong><small>${escapeHtml(job.case_ref)} · ${job.source_files?.length || 0} ภาพ</small></span>
        <span class="job-meta"><b class="status ${escapeHtml(job.status)}">${escapeHtml(job.status)}</b><small>${escapeHtml(formatTime(job.created_at))}</small></span>`;
      element.addEventListener("click", () => {
        selectedJob = job.id;
        renderJob(job);
        refreshJobs();
      });
      jobsEl.appendChild(element);
    });
    if (!selectedJob) selectedJob = jobs[jobs.length - 1].id;
    const selected = jobs.find((job) => job.id === selectedJob);
    if (selected) renderJob(selected);
  } catch (error) {
    jobsEl.innerHTML = `<p class="error-box">${escapeHtml(error.message)}</p>`;
  }
}

function renderJob(job) {
  resultStatus.textContent = `${job.case_ref} · ${job.status}`;
  resultStatus.className = `result-status ${job.status}`;
  if (!job.artifacts?.length) {
    const active = ["queued", "running"].includes(job.status);
    resultEl.innerHTML = `<div class="empty-state ${active ? "working" : ""}"><span>${active ? "◌" : "◇"}</span><p>งาน ${escapeHtml(job.status)}${active ? " — หน้านี้จะอัปเดตอัตโนมัติ" : ""}</p>${job.error ? `<pre>${escapeHtml(job.error)}</pre>` : ""}</div>
      ${job.log_url ? `<a class="log-link" href="${job.log_url}" target="_blank" rel="noopener">เปิด run log</a>` : ""}`;
    return;
  }

  const preferred = [...job.artifacts].sort((left, right) => (
    /panel|visual|comparison|heatmap/i.test(right.name) - /panel|visual|comparison|heatmap/i.test(left.name)
  ));
  const visual = preferred.filter((artifact) => ["png", "jpg", "jpeg", "bmp", "webp"].includes(artifact.kind));
  const files = preferred.filter((artifact) => !visual.includes(artifact));
  resultEl.innerHTML = `<div class="artifact-grid">${visual.map((artifact) => `<figure class="artifact"><img loading="lazy" src="${artifact.url}" alt="${escapeHtml(artifact.name)}"><figcaption><span>${escapeHtml(artifact.name)}</span><a href="${artifact.url}" target="_blank" rel="noopener">เปิดเต็ม</a></figcaption></figure>`).join("")}</div>
    ${files.length ? `<div class="file-list"><h3>Reports &amp; artifacts</h3>${files.map((artifact) => `<a href="${artifact.url}" target="_blank" rel="noopener"><span>${escapeHtml(artifact.name)}</span><small>${formatBytes(artifact.size_bytes)}</small></a>`).join("")}</div>` : ""}
    ${job.log_url ? `<a class="log-link" href="${job.log_url}" target="_blank" rel="noopener">เปิด run log</a>` : ""}`;
}

shutdownButton.addEventListener("click", async () => {
  shutdownButton.disabled = true;
  shutdownButton.textContent = "กำลังปิด…";
  try {
    await api("/api/shutdown", { method: "POST" });
    document.body.innerHTML = "<main class='stopped'><h1>MedAI ปิดแล้ว</h1><p>ปิดแท็บนี้ได้อย่างปลอดภัย</p></main>";
  } catch (error) {
    shutdownButton.disabled = false;
    shutdownButton.textContent = "ปิดแอป";
    messageEl.textContent = error.message;
  }
});

initialize();
setInterval(() => {
  if (!document.hidden && sessionToken) refreshJobs();
}, 2500);
