/* CK Labs Desktop AI OS — 20 Native Module Controllers */

const VIEW_META = {
  overview: ["Studio Overview", "Native Desktop OS · 20 Local Modules Powered by RTX GPU & 24-Core CPU"],
  brain: ["Brain & Local AI Models", "Offline Ollama GPU Chat + Hybrid Orchestrator"],
  builder: ["Multi-Agent Builder", "Prompt -> Architectural Debate -> Live HTML5 App Preview"],
  knowledge: ["Knowledge Base (RAG)", "Ingest Study Material, Chunk & Semantic Local Recall"],
  neocortex: ["Neocortex Concept Tutor", "Structured First-Principles Lessons + Offline TTS Voice"],
  ops: ["AI Operations Hub", "Parallel DAG Task Execution & Worker Pool Monitor"],
  olap: ["OLAP 3D Data Warehouse", "Interactive 3D Star Schema Cube & Analytical SQL Explorer"],
  dashboard: ["Cognitive Dashboard", "Cognitive Skill Index (CSI), Skill Mastery & Guidance"],
  experiments: ["Experiment Lab", "Log ML Runs, Analyze Metrics & Export PDF Reports"],
  turing: ["Turing Machine Lab", "7-Tuple DTM/NTM Simulation & Animated Tape Inspector"],
  automata: ["Automata & Compiler Workbench", "Regex -> Min-DFA, Pushdown Stack & CFG Parse Trees"],
  rlsnake: ["RL Game Lab", "Snake Environment Episode Replay & Policy Diagnostics"],
  nnvis: ["Neural Network Visualiser", "Real-Time Forward Propagation Activation Canvas"],
  physics: ["Physics Simulation Lab", "60fps Projectile Kinematics & Local Analytical Solver"],
  gamelab: ["Game Lab Editor (3D & 2D)", "12 3D Models + .OBJ Import · Multi-Genre Engine"],
  video: ["Video Studio (NLE)", "FFmpeg Local H.264 Rendering & GIF Export"],
  compute: ["Heavy Computation", "PyTorch GEMM · Numba 3D N-Body · 24-Core Monte Carlo"],
  files: ["File & Project Manager", "Local Workspace Explorer, Inline Code Editor & AI Audit"],
  tools: ["Tool System", "Local Terminal, Python Code Runner & OS App Launcher"],
  git: ["GitHub & Git", "Local Repository Status, Branch & Commit History"],
  sync: ["Offline Mode & Web Sync", "Strict Local Isolation & Optional Streamlit/OLAP ETL"]
};

let currentOffline = true, currentDir = "", parentDir = "", openedFilePath = "";
let tmFrames = [], tmIdx = 0, lastVideoName = "", olapCubeData = null, olapYaw = 0.6, olapPitch = 0.45;

function switchView(name) {
  document.querySelectorAll(".nav-btn").forEach(b => b.classList.toggle("active", b.dataset.view === name));
  document.querySelectorAll(".view").forEach(v => v.classList.toggle("active", v.id === "view-" + name));
  const m = VIEW_META[name] || [name, ""];
  document.getElementById("topTitle").textContent = m[0];
  document.getElementById("topSub").textContent = m[1];
  if (name === "brain") refreshAiModels();
  if (name === "knowledge") refreshKnowledgeStats();
  if (name === "ops") refreshOps();
  if (name === "olap") loadOlapCube();
  if (name === "dashboard") loadDashboardCsi();
  if (name === "experiments") loadExperiments();
  if (name === "turing") loadTuringPresets();
  if (name === "automata") loadAutomataPresets();
  if (name === "nnvis") drawNeuralNet();
  if (name === "physics") drawPhysicsFrame();
  if (name === "gamelab") initGameLab();
  if (name === "video") refreshVideoList();
  if (name === "compute") refreshComputeJobs();
  if (name === "files" && !currentDir) browseFiles("");
  if (name === "git") refreshGitStatus();
  if (name === "sync") refreshSyncState();
}
document.querySelectorAll(".nav-btn").forEach(btn => btn.addEventListener("click", () => switchView(btn.dataset.view)));

// ── Live Hardware Telemetry Polling ─────────────────────────────────────────
async function pollTelemetry() {
  try {
    const r = await fetch("/api/telemetry");
    const d = await r.json();
    const t = d.telemetry;
    currentOffline = d.offline_mode;
    document.getElementById("sbClock").textContent = t.timestamp;
    document.getElementById("sbModePill").textContent = d.offline_mode ? "OFFLINE LOCAL" : "SYNC ENABLED";
    document.getElementById("sbGpu").textContent = (t.gpu.name || "GPU").replace("NVIDIA GeForce ", "");
    document.getElementById("sbVram").textContent = t.gpu.available ? `${t.gpu.utilization_pct}% · ${t.gpu.vram_used_mb}MB · ${t.gpu.temp_c}°C` : "No GPU";
    document.getElementById("sbCpu").textContent = `${t.cpu.utilization_pct}% (${t.cpu.cores}c)`;
    document.getElementById("sbRam").textContent = `${t.ram.used_gb}/${t.ram.total_gb} GB`;
    document.getElementById("topWebStatus").textContent = d.web_dashboard_running ? `Web Dashboard: Running :${d.web_dashboard_port}` : "Web Dashboard: Stopped";

    document.getElementById("ovGpuName").textContent = t.gpu.available ? `${t.gpu.utilization_pct}%` : "CPU";
    document.getElementById("ovGpuSub").textContent = t.gpu.available ? `${t.gpu.name} · ${t.gpu.vram_used_mb}/${t.gpu.vram_total_mb} MB` : "CPU Mode";
    document.getElementById("ovCpuVal").textContent = `${t.cpu.cores} Cores`;
    document.getElementById("ovCpuSub").textContent = `${t.cpu.utilization_pct}% load`;
    document.getElementById("ovRamVal").textContent = `${t.ram.used_gb} / ${t.ram.total_gb} GB`;
    document.getElementById("ovDiskSub").textContent = `Disk ${t.disk.used_gb}/${t.disk.total_gb} GB`;
    document.getElementById("ovProjVal").textContent = `${d.project_count} Projects`;
    document.getElementById("ovJobsSub").textContent = `${d.compute_jobs_count} compute jobs`;
    document.getElementById("ovRtBadges").textContent = `PyTorch ${t.runtimes.torch} · Numba: ${t.runtimes.numba_jit ? "ON" : "OFF"} · NVENC: ${t.runtimes.ffmpeg_nvenc ? "ON" : "OFF"}`;
    if (t.runtimes.cuda_upgrade_hint) {
      document.getElementById("cudaHintCard").style.display = "block";
      document.getElementById("cudaHintCmd").textContent = t.runtimes.cuda_upgrade_hint;
    }
    const cg = document.getElementById("coresGrid");
    if (cg && t.cpu.per_core) {
      cg.innerHTML = t.cpu.per_core.slice(0, 24).map((val, i) => `<div class="core-bar-wrap"><div class="core-bar" style="height:${Math.max(6, val)}%"></div><span class="core-num">C${i}</span></div>`).join("");
    }
  } catch (e) {}
}
pollTelemetry();
setInterval(pollTelemetry, 2400);

// ── 01 Core Intelligence ────────────────────────────────────────────────────
async function refreshAiModels() {
  const r = await fetch("/api/ai/models");
  const d = await r.json();
  const sel = document.getElementById("aiModelSelect");
  const pill = document.getElementById("aiStatusPill");
  if (d.ollama_online && d.models.length) {
    sel.innerHTML = d.models.map(m => `<option value="${m.name}">${m.name} (${m.size_gb} GB)</option>`).join("");
    pill.textContent = "Ollama GPU Online"; pill.className = "pill pill-green";
  } else {
    sel.innerHTML = "<option value=''>No Ollama models active</option>";
    pill.textContent = "Ollama Offline"; pill.className = "pill pill-coral";
  }
}

async function sendBrainPrompt() {
  const inp = document.getElementById("aiPromptInput");
  const prompt = inp.value.trim(); if (!prompt) return;
  const box = document.getElementById("aiChatBox");
  box.innerHTML += `<div class="msg user">${prompt.replace(/</g, "&lt;")}</div>`;
  inp.value = "";
  const r = await fetch("/api/brain/chat", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({prompt, model: document.getElementById("aiModelSelect").value, creator_mode: document.getElementById("brainCreator").checked})
  });
  const d = await r.json();
  box.innerHTML += `<div class="msg ai">${String(d.reply || "").replace(/</g, "&lt;")}</div>`;
  document.getElementById("aiSpeedBadge").textContent = `${d.model} · ${d.elapsed_sec}s`;
  box.scrollTop = box.scrollHeight;
}
document.getElementById("aiPromptInput").addEventListener("keydown", e => { if (e.key === "Enter") sendBrainPrompt(); });

async function runBuilder() {
  const r = await fetch("/api/builder/generate", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({prompt: document.getElementById("builderPrompt").value, debate_mode: document.getElementById("builderDebate").checked})
  });
  const d = await r.json();
  document.getElementById("builderModel").textContent = d.model;
  document.getElementById("builderNotes").textContent = d.debate_notes || "Direct build";
  document.getElementById("builderCode").textContent = d.html || "";
  document.getElementById("builderPreview").srcdoc = d.html || "";
}

async function refreshKnowledgeStats() {
  const r = await fetch("/api/knowledge/stats"); const d = await r.json();
  document.getElementById("kbStatsPill").textContent = `${d.local_chunks} chunks (${d.chroma_chunks} Chroma)`;
}
async function ingestKnowledge() {
  await fetch("/api/knowledge/ingest", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({title: document.getElementById("kbTitle").value, text: document.getElementById("kbText").value})
  });
  refreshKnowledgeStats();
}
async function queryKnowledge() {
  const r = await fetch("/api/knowledge/query", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({query: document.getElementById("kbQuery").value})
  });
  const d = await r.json();
  document.getElementById("kbAnswer").innerHTML = `<b>Answer:</b> ${String(d.answer || "").replace(/</g, "&lt;")}`;
  document.getElementById("kbMatches").innerHTML = (d.matches || []).map(m => `<div class="card" style="padding:8px;margin-bottom:6px;"><b>${m.title}</b> (score ${m.score})<div class="kpi-sub">${m.text}</div></div>`).join("");
}

async function runNeocortex() {
  const r = await fetch("/api/neocortex/explain", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({topic: document.getElementById("neoTopic").value, language: document.getElementById("neoLang").value, generate_tts: document.getElementById("neoTts").checked})
  });
  const d = await r.json();
  document.getElementById("neoOut").textContent = d.lesson || "";
  const aud = document.getElementById("neoAudio");
  if (d.audio_uri) { aud.src = d.audio_uri; aud.style.display = "inline-block"; } else aud.style.display = "none";
}

// ── 02 Data & Parallel Ops ──────────────────────────────────────────────────
async function refreshOps() {
  const r = await fetch("/api/ops/status"); const d = await r.json();
  document.getElementById("opsStatsLbl").textContent = `Recommended Workers: ${d.telemetry.recommended_workers} (${d.telemetry.load_state}) · Tasks: ${(d.tasks || []).length}`;
  document.getElementById("opsBody").innerHTML = (d.tasks || []).map(t => `<tr><td><code>${t.task_id}</code></td><td>${t.name}</td><td>${t.task_type}</td><td><span class="pill ${t.status === 'DONE' ? 'pill-green' : 'pill-cobalt'}">${t.status}</span></td><td>${t.worker || '--'}</td><td>${t.duration_sec}s</td></tr>`).join("");
}
async function runDemoDag() { await fetch("/api/ops/demo_dag", {method: "POST"}); refreshOps(); setTimeout(refreshOps, 1000); }

async function loadOlapCube() {
  const r = await fetch("/api/olap/cube"); olapCubeData = await r.json();
  const s = olapCubeData.summary || {};
  document.getElementById("olapSummary").textContent = `Facts: ${s.fact_feature_access || 0} | Features: ${s.dim_feature || 0} | Memory Tiers: ${s.dim_memory || 0} | Time Keys: ${s.dim_time || 0}`;
  const sel = document.getElementById("olapSqlPreset");
  sel.innerHTML = Object.entries(olapCubeData.presets || {}).map(([k, sql]) => `<option value="${sql.replace(/"/g, '&quot;')}">${k}</option>`).join("");
  drawOlap3DCube();
}
function drawOlap3DCube() {
  const c = document.getElementById("olapCanvas"); if (!c) return;
  const ctx = c.getContext("2d"), w = c.width, h = c.height;
  ctx.fillStyle = "#f8f9fb"; ctx.fillRect(0, 0, w, h);
  const cy = Math.cos(olapYaw), sy = Math.sin(olapYaw), cp = Math.cos(olapPitch), sp = Math.sin(olapPitch);
  function proj(x, y, z) {
    const x1 = x * cy - z * sy, z1 = x * sy + z * cy, y2 = y * cp - z1 * sp, z2 = y * sp + z1 * cp;
    const sc = 340 / (340 - z2);
    return {x: w * 0.5 + x1 * sc, y: h * 0.5 + y2 * sc, z: z2};
  }
  const boxes = [];
  for (let ix = -1; ix <= 1; ix++) for (let iy = -1; iy <= 1; iy++) for (let iz = -1; iz <= 1; iz++) {
    const p = proj(ix * 42, iy * 42, iz * 42);
    boxes.push({ix, iy, iz, z: p.z, col: (ix === 1 && iy === -1 && iz === 1) ? "#fb8c6c" : (iy === 0 ? "#2563eb" : "#0b1528")});
  }
  boxes.sort((a, b) => a.z - b.z);
  boxes.forEach(b => {
    const p = proj(b.ix * 42, b.iy * 42, b.iz * 42);
    const sz = (22 / (340 - p.z)) * 340;
    ctx.fillStyle = b.col; ctx.globalAlpha = 0.86;
    ctx.fillRect(p.x - sz * 0.5, p.y - sz * 0.5, sz, sz);
    ctx.globalAlpha = 1; ctx.strokeStyle = "#ffffff"; ctx.strokeRect(p.x - sz * 0.5, p.y - sz * 0.5, sz, sz);
  });
}
(function setupOlapDrag() {
  const c = document.getElementById("olapCanvas"); if (!c) return;
  let dn = false, lx = 0, ly = 0;
  c.addEventListener("mousedown", e => { dn = true; lx = e.clientX; ly = e.clientY; });
  window.addEventListener("mousemove", e => { if (!dn) return; olapYaw += (e.clientX - lx) * 0.01; olapPitch += (e.clientY - ly) * 0.01; lx = e.clientX; ly = e.clientY; drawOlap3DCube(); });
  window.addEventListener("mouseup", () => { dn = false; });
})();
async function runOlapSql() {
  const r = await fetch("/api/olap/sql", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({sql: document.getElementById("olapSqlBox").value})});
  const d = await r.json();
  const cols = d.columns || [];
  document.getElementById("olapSqlTable").innerHTML = "<thead><tr>" + cols.map(c => `<th>${c}</th>`).join("") + "</tr></thead><tbody>" +
    (d.rows || []).map(row => "<tr>" + cols.map(c => `<td>${row[c]}</td>`).join("") + "</tr>").join("") + "</tbody>";
}

async function loadDashboardCsi() {
  const r = await fetch("/api/dashboard/csi"); const d = await r.json(); const sc = d.scores || {};
  document.getElementById("csiCards").innerHTML = [
    ["CSI Score", sc.csi || 0], ["Depth", sc.depth_score || 0], ["Balance", sc.balance_score || 0], ["Ownership", sc.ownership_score || 0]
  ].map(([k, v]) => `<div class="card"><div class="kpi-lbl">${k}</div><div class="kpi-val">${v}</div></div>`).join("");
  document.getElementById("csiSkillsBody").innerHTML = Object.entries(d.skills || {}).map(([k, v]) => `<tr><td>${k}</td><td>${v.interaction_count || 0}</td><td><b>${Number(v.mastery_score || 0).toFixed(2)}</b></td></tr>`).join("") || "<tr><td colspan='3'>No skills recorded yet</td></tr>";
  document.getElementById("csiGuidance").textContent = d.guidance || "Keep building & experimenting in CK Labs!";
}

async function loadExperiments() {
  const r = await fetch("/api/experiments"); const d = await r.json();
  document.getElementById("expAnalysis").textContent = d.analysis || "";
  document.getElementById("expBody").innerHTML = (d.experiments || []).slice().reverse().map(e => `<tr><td><b>${e.name}</b></td><td>${e.model}</td><td>${e.dataset}</td><td>${e.accuracy}</td><td>${e.loss}</td><td>${e.timestamp || ''}</td></tr>`).join("");
}
async function logExperimentRun() {
  await fetch("/api/experiments", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({name: document.getElementById("expName").value, model: document.getElementById("expModel").value, dataset: document.getElementById("expData").value, accuracy: Number(document.getElementById("expAcc").value), loss: Number(document.getElementById("expLoss").value), notes: document.getElementById("expNotes").value})
  });
  loadExperiments();
}

// ── 03 CS, Theory & Simulation ──────────────────────────────────────────────
let tmLoaded = false;
async function loadTuringPresets() {
  if (tmLoaded) return; tmLoaded = true;
  const r = await fetch("/api/turing/presets"); const d = await r.json();
  const sel = document.getElementById("tmPreset");
  sel.innerHTML = (d.presets || []).map(p => `<option value="${p.name}" data-inp="${p.sample_input}">${p.name} (${p.machine_type})</option>`).join("");
  sel.onchange = () => { document.getElementById("tmInput").value = sel.selectedOptions[0].dataset.inp || ""; };
  runTuringMachine();
}
async function runTuringMachine() {
  const r = await fetch("/api/turing/run", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({preset: document.getElementById("tmPreset").value, input_str: document.getElementById("tmInput").value})});
  const d = await r.json();
  tmFrames = d.frames || []; tmIdx = Math.max(0, tmFrames.length - 1);
  document.getElementById("tmStatusBadge").textContent = `${d.status} · ${d.steps} steps`;
  document.getElementById("tmOutputLbl").textContent = `Output: ${d.output}`;
  renderTuringFrame();
}
function stepTuringFrame(delta) {
  if (!tmFrames.length) return;
  tmIdx = Math.max(0, Math.min(tmFrames.length - 1, tmIdx + delta));
  renderTuringFrame();
}
function renderTuringFrame() {
  const f = tmFrames[tmIdx]; if (!f) return;
  document.getElementById("tmStepTitle").textContent = `Step ${f.step} · State: ${f.state}`;
  document.getElementById("tmFormalLbl").textContent = f.formal;
  document.getElementById("tmTapeRow").innerHTML = (f.cells || []).map(c => `<div class="tape-cell ${c.idx === f.head ? 'head' : ''}"><span>${c.sym}</span><span style="font-size:8px;color:#64748b">${c.idx}</span></div>`).join("");
}

let autLoaded = false;
async function loadAutomataPresets() {
  if (autLoaded) return; autLoaded = true;
  const r = await fetch("/api/automata/presets"); const d = await r.json();
  document.getElementById("autPdaSel").innerHTML = (d.pda_presets || []).map(p => `<option>${p}</option>`).join("");
  document.getElementById("autCfgSel").innerHTML = Object.keys(d.cfg_presets || {}).map(k => `<option>${k}</option>`).join("");
}
async function runAutomataRegex() {
  const r = await fetch("/api/automata/regex", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({regex: document.getElementById("autRegex").value, test_str: document.getElementById("autStr").value})});
  document.getElementById("autRegexOut").textContent = JSON.stringify(await r.json(), null, 2);
}
async function runAutomataPda() {
  const r = await fetch("/api/automata/pda", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({preset: document.getElementById("autPdaSel").value, test_str: document.getElementById("autPdaStr").value})});
  document.getElementById("autPdaOut").textContent = JSON.stringify(await r.json(), null, 2);
}
async function runAutomataCfg() {
  const r = await fetch("/api/automata/cfg", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({preset: document.getElementById("autCfgSel").value, input: document.getElementById("autCfgStr").value})});
  document.getElementById("autCfgOut").textContent = JSON.stringify(await r.json(), null, 2);
}

let rlTimer = null;
async function runRlSnake() {
  clearInterval(rlTimer);
  const r = await fetch("/api/rl/snake_demo", {method: "POST"}); const d = await r.json();
  const c = document.getElementById("rlCanvas"), ctx = c.getContext("2d"), cell = c.width / d.width;
  let idx = 0;
  rlTimer = setInterval(() => {
    const f = d.frames[idx++]; if (!f) { clearInterval(rlTimer); return; }
    document.getElementById("rlScorePill").textContent = `Score: ${f.score}`;
    ctx.fillStyle = "#0b1528"; ctx.fillRect(0, 0, c.width, c.height);
    ctx.fillStyle = "#fb8c6c"; ctx.beginPath(); ctx.arc((f.food[0] + 0.5) * cell, (f.food[1] + 0.5) * cell, cell * 0.36, 0, Math.PI * 2); ctx.fill();
    f.snake.forEach((pt, i) => { ctx.fillStyle = i === 0 ? "#60a5fa" : "#2563eb"; ctx.fillRect(pt[0] * cell + 2, pt[1] * cell + 2, cell - 4, cell - 4); });
  }, 85);
}

function drawNeuralNet() {
  const c = document.getElementById("nnCanvas"); if (!c) return;
  const ctx = c.getContext("2d"), w = c.width, h = c.height;
  ctx.fillStyle = "#f8f9fb"; ctx.fillRect(0, 0, w, h);
  const counts = (document.getElementById("nnLayers").value || "3,5,4,2").split(",").map(s => Math.max(1, Math.min(8, parseInt(s, 10) || 2)));
  const xIn = [Number(document.getElementById("nnIn1").value), Number(document.getElementById("nnIn2").value), Number(document.getElementById("nnIn3").value)];
  const layerActs = [];
  for (let l = 0; l < counts.length; l++) {
    const arr = [];
    for (let j = 0; j < counts[l]; j++) {
      if (l === 0) arr.push(0.5 + 0.5 * (xIn[j % xIn.length] || 0));
      else {
        const prev = layerActs[l - 1];
        let sum = 0; prev.forEach((v, i) => sum += v * Math.sin((i + 1) * (j + 2) * 1.7));
        arr.push(1 / (1 + Math.exp(-sum)));
      }
    }
    layerActs.push(arr);
  }
  const pos = [];
  counts.forEach((n, l) => {
    const x = 55 + (l / Math.max(1, counts.length - 1)) * (w - 110);
    pos.push(Array.from({length: n}, (_, j) => ({x, y: ((j + 1) / (n + 1)) * h, act: layerActs[l][j]})));
  });
  for (let l = 0; l < pos.length - 1; l++) {
    pos[l].forEach((a, i) => pos[l + 1].forEach((b, j) => {
      const wt = Math.sin((i + 1) * (j + 2) * 1.7);
      ctx.strokeStyle = wt >= 0 ? `rgba(37,99,235,${0.18 + a.act * 0.55})` : `rgba(251,140,108,${0.18 + a.act * 0.55})`;
      ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
    }));
  }
  pos.forEach(layer => layer.forEach(n => {
    ctx.beginPath(); ctx.arc(n.x, n.y, 12, 0, Math.PI * 2);
    ctx.fillStyle = n.act > 0.6 ? "#2563eb" : "#0b1528"; ctx.fill();
    ctx.fillStyle = "#ffffff"; ctx.font = "700 9px monospace"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText(n.act.toFixed(1), n.x, n.y);
  }));
  document.getElementById("nnOutLbl").textContent = "Output Activations: [" + layerActs[layerActs.length - 1].map(v => v.toFixed(3)).join(", ") + "]";
}

let phyAnim = null;
function drawPhysicsFrame(pts) {
  const c = document.getElementById("phyCanvas"); if (!c) return;
  const ctx = c.getContext("2d"), w = c.width, h = c.height;
  ctx.fillStyle = "#f8f9fb"; ctx.fillRect(0, 0, w, h);
  ctx.fillStyle = "#0b1528"; ctx.fillRect(0, h - 26, w, 26);
  if (pts && pts.length) {
    ctx.strokeStyle = "#2563eb"; ctx.lineWidth = 2.5; ctx.beginPath();
    pts.forEach((p, i) => { if (i === 0) ctx.moveTo(p.x, p.y); else ctx.lineTo(p.x, p.y); }); ctx.stroke();
    const last = pts[pts.length - 1];
    ctx.fillStyle = "#fb8c6c"; ctx.beginPath(); ctx.arc(last.x, last.y, 8, 0, Math.PI * 2); ctx.fill();
  }
}
function launchProjectile() {
  cancelAnimationFrame(phyAnim);
  const ang = Number(document.getElementById("phyAngle").value) * Math.PI / 180;
  const v = Number(document.getElementById("phyVel").value);
  const g = Number(document.getElementById("phyGrav").value);
  let t = 0; const pts = [];
  function step() {
    t += 0.04;
    const x = 30 + v * Math.cos(ang) * t * 1.1;
    const y = (290 - 26) - (v * Math.sin(ang) * t - 0.5 * g * t * t) * 1.1;
    pts.push({x, y}); drawPhysicsFrame(pts);
    if (y <= 290 - 26 && x < 540) phyAnim = requestAnimationFrame(step);
  }
  step();
}
async function solvePhysicsProblem() {
  const r = await fetch("/api/physics/solve", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({problem: document.getElementById("phyProblem").value})});
  document.getElementById("phyAnswer").textContent = (await r.json()).reply;
}

// ── 04 Game Lab 3D/2D & Video Studio ────────────────────────────────────────
let gameInitDone = false;
async function initGameLab() {
  const r = await fetch("/api/games/projects"); const d = await r.json();
  const sel = document.getElementById("gameProjSelect"); const cur = sel.value;
  sel.innerHTML = (d.projects || []).map(p => `<option value="${p.slug}">${p.name} (${p.mode})</option>`).join("");
  if (cur && [...sel.options].some(o => o.value === cur)) sel.value = cur;
  if (!gameInitDone && sel.value) { gameInitDone = true; loadGameViewport(sel.value); }
  const genres = [["🧊 3D Parkour", "3D Cyber Parkour"], ["🏎️ 3D Racing", "3D Apex Racing"], ["🎯 3D FPS", "3D Mech Arena FPS"], ["🗼 3D Defense", "3D Bastion Defense"], ["🌐 Blank 3D", "Blank 3D World"], ["🏃 2D Platformer", "Skyline Platformer"], ["🔫 2D Shooter", "Neon Top-Down Shooter"], ["🧩 2D Puzzle", "Crate & Switch Puzzle"]];
  document.getElementById("genreStrip").innerHTML = genres.map(([lbl, tpl]) => `<button class="btn" onclick="launchTemplate('${tpl}')">${lbl}</button>`).join("");
}
function loadGameViewport(slug) {
  if (!slug) return;
  document.getElementById("gameViewport").src = "/api/games/viewport/" + encodeURIComponent(slug);
  document.getElementById("btnDownloadBuild").href = "/api/games/export/" + encodeURIComponent(slug);
}
async function launchTemplate(tpl) {
  const r = await fetch("/api/games/projects", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({template: tpl, name: tpl})});
  const d = await r.json(); await initGameLab();
  document.getElementById("gameProjSelect").value = d.project.slug; loadGameViewport(d.project.slug);
}
async function createNewGamePrompt() { const n = prompt("New Game Name:", "My 3D Game"); if (n) await launchTemplate("3D Cyber Parkour"); }

async function refreshVideoList() {
  const r = await fetch("/api/video/list"); const d = await r.json();
  document.getElementById("vidFfmpegPill").textContent = d.ffmpeg_available ? "FFmpeg Ready" : "FFmpeg Missing";
  document.getElementById("vidList").innerHTML = (d.videos || []).map(v => `<div class="file-row" onclick="selectVideo('${v.name}','${v.url}')"><span>🎬 <b>${v.name}</b></span><span class="kpi-sub">${v.size_kb} KB</span></div>`).join("") || "No rendered videos yet.";
  if (d.videos && d.videos.length && !lastVideoName) selectVideo(d.videos[0].name, d.videos[0].url);
}
function selectVideo(name, url) { lastVideoName = name; document.getElementById("vidPlayer").src = url; }
async function renderVideo() {
  const r = await fetch("/api/video/render", {
    method: "POST", headers: {"Content-Type": "application/json"},
    body: JSON.stringify({
      title: document.getElementById("vidTitle").value,
      color_preset: document.getElementById("vidLut").value,
      karaoke: document.getElementById("vidKaraoke").checked,
      clips: [{id: "c1", type: "motion_scene", label: "Intro", tag: "CK LABS", title: document.getElementById("vidTitle").value, body: document.getElementById("vidBody").value, narration: document.getElementById("vidBody").value, theme: "Chandu Gold Dark", duration: 2.2, transition: "None (Hard Cut)", transition_dur: 0.3}]
    })
  });
  const d = await r.json();
  selectVideo(d.filename, d.url); refreshVideoList();
}
async function exportSelectedGif() {
  if (!lastVideoName) return;
  await fetch("/api/video/gif/" + encodeURIComponent(lastVideoName), {method: "POST"});
  refreshVideoList();
}

// ── 05 System, Compute, Files, Tools, Git & Sync ────────────────────────────
async function runCompute(workload, params) {
  await fetch("/api/compute/run", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({workload, params})});
  refreshComputeJobs(); setTimeout(refreshComputeJobs, 900); setTimeout(refreshComputeJobs, 2200);
}
async function refreshComputeJobs() {
  const r = await fetch("/api/compute/jobs"); const d = await r.json();
  document.getElementById("computeJobsBody").innerHTML = (d.jobs || []).slice(0, 15).map(j => {
    const res = j.result || {};
    return `<tr><td><code>${j.job_id}</code></td><td><b>${j.workload}</b></td><td><span class="pill ${j.status === 'DONE' ? 'pill-green' : 'pill-cobalt'}">${j.status}</span></td><td>${res.backend || '--'}</td><td><b>${res.throughput_label || j.error || '--'}</b></td><td>${res.elapsed_sec ? res.elapsed_sec + 's' : '--'}</td></tr>`;
  }).join("");
}

async function browseFiles(path) {
  const r = await fetch(path ? `/api/files/list?path=${encodeURIComponent(path)}` : "/api/files/list"); const d = await r.json();
  currentDir = d.current_path; parentDir = d.parent_path; document.getElementById("curPathLbl").textContent = currentDir;
  document.getElementById("fileShortcuts").innerHTML = Object.entries(d.shortcuts || {}).map(([k, p]) => `<button class="btn" onclick="browseFiles('${p.replace(/\\/g, "\\\\")}')">${k}</button>`).join("");
  document.getElementById("fileList").innerHTML = (d.entries || []).map(e => {
    const sp = e.path.replace(/\\/g, "\\\\").replace(/'/g, "\\'");
    return `<div class="file-row" onclick="${e.is_dir ? `browseFiles('${sp}')` : `readFile('${sp}')`}"><span>${e.is_dir ? "📁" : "📄"} <b>${e.name}</b></span><span class="kpi-sub">${e.is_dir ? "Folder" : e.size_kb + " KB"}</span></div>`;
  }).join("");
}
function browseUp() { if (parentDir) browseFiles(parentDir); }
async function readFile(p) {
  const r = await fetch(`/api/files/read?path=${encodeURIComponent(p)}`); const d = await r.json();
  if (d.content !== undefined) { openedFilePath = d.path; document.getElementById("editorFileTitle").textContent = d.name; document.getElementById("fileEditorArea").value = d.content; }
}
async function saveCurrentFile() {
  if (!openedFilePath) return;
  await fetch("/api/files/write", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({path: openedFilePath, content: document.getElementById("fileEditorArea").value})});
  alert("Saved " + openedFilePath);
}
async function analyzeOpenedFile(mode) {
  if (!openedFilePath) return alert("Select a file first!");
  const r = await fetch("/api/ai_file/analyze", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({path: openedFilePath, mode})});
  const d = await r.json();
  const el = document.getElementById("aiFileAnalysisOut"); el.style.display = "block"; el.textContent = d.reply || "";
}
async function openInOs(mode) { await fetch("/api/files/open_os", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({path: openedFilePath || currentDir, mode})}); }

async function runTerminalCmd() {
  const r = await fetch("/api/tools/terminal", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({cmd: document.getElementById("termCmd").value})});
  const d = await r.json(); document.getElementById("termOut").textContent = d.output || `(Exit ${d.success})`;
}
async function runPythonSnippet() {
  const r = await fetch("/api/tools/python", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({code: document.getElementById("pyCodeBox").value})});
  const d = await r.json(); document.getElementById("pyOut").textContent = (d.stdout || "") + (d.stderr ? "\nERR: " + d.stderr : "");
}
async function launchOsApp(app) { await fetch("/api/tools/launch", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({app})}); }

async function refreshGitStatus() {
  const r = await fetch("/api/git/status"); const d = await r.json();
  document.getElementById("gitBranchLbl").textContent = "Branch: " + (d.branch || "main");
  document.getElementById("gitStatusOut").textContent = d.status || "(clean working tree)";
  document.getElementById("gitLogOut").textContent = d.recent_commits || "";
}

async function refreshSyncState() {
  const r = await fetch("/api/sync/state"); const d = await r.json(); currentOffline = d.offline_mode;
  document.getElementById("syncOfflineBadge").textContent = d.offline_mode ? "ENABLED (100% LOCAL)" : "DISABLED";
  document.getElementById("syncWebBadge").textContent = d.web_dashboard_running ? `Running on :${d.web_dashboard_port}` : "Stopped";
  document.getElementById("lastSyncLbl").textContent = "Last OLAP Sync: " + (d.last_sync_at || "Never");
  document.getElementById("olapCards").innerHTML = Object.entries(d.olap_summary || {}).map(([k, v]) => `<div class="card"><div class="kpi-lbl">${k}</div><div class="kpi-val">${v}</div></div>`).join("");
}
async function toggleOfflineMode() { await fetch("/api/sync/offline", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({offline_mode: !currentOffline})}); refreshSyncState(); pollTelemetry(); }
async function webDashAction(action) { await fetch("/api/sync/web_dashboard", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({action})}); refreshSyncState(); pollTelemetry(); }
