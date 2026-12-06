"""
CK LABS (Chandu AI Lab) — 5-Act Interactive Storytelling & Real-Time Rendering Stage
=====================================================================================
AWSMD White Editorial scrollytelling & real-time 60fps HTML5 Canvas architecture stage
inspired by SVGator's Real-Time Rendering, Self-Drawing Paths, and Scrollytelling patterns.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

import streamlit.components.v1 as components


_STORYTELLING_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<style>
  *, *::before, *::after {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }
  html, body {
    width: 100%;
    height: 100%;
    overflow: hidden;
    background: transparent;
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', 'Segoe UI', system-ui, -apple-system, sans-serif;
    color: #0f172a;
    -webkit-font-smoothing: antialiased;
  }
  .stage-shell {
    width: 100%;
    height: 472px;
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 18px;
    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.045);
    display: flex;
    flex-direction: column;
    overflow: hidden;
    outline: none;
  }
  .stage-header {
    height: 46px;
    padding: 0 18px;
    border-bottom: 1px solid #e5e7eb;
    background: #ffffff;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-shrink: 0;
  }
  .eyebrow-wrap {
    display: flex;
    align-items: center;
    gap: 9px;
    font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.25px;
    color: #475569;
    text-transform: uppercase;
  }
  .live-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #2563eb;
    box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.45);
    animation: livePulse 2s infinite;
  }
  @keyframes livePulse {
    0% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.45); }
    70% { box-shadow: 0 0 0 7px rgba(37, 99, 235, 0); }
    100% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0); }
  }
  .hud-pills {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: nowrap;
  }
  .hud-pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid #e5e7eb;
    background: #f8f9fb;
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 10.5px;
    font-weight: 600;
    color: #0f172a;
    white-space: nowrap;
  }
  .hud-pill.cobalt {
    background: #eff6ff;
    border-color: #bfdbfe;
    color: #1d4ed8;
  }
  .hud-pill.coral {
    background: #fff4f0;
    border-color: #fed7ca;
    color: #c2410c;
  }
  .stage-body {
    flex: 1;
    display: grid;
    grid-template-columns: 42% 58%;
    min-height: 0;
  }
  .spine-col {
    padding: 12px 14px;
    border-right: 1px solid #e5e7eb;
    background: #ffffff;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    min-height: 0;
  }
  .acts-list {
    position: relative;
    display: flex;
    flex-direction: column;
    gap: 6px;
    padding-left: 14px;
  }
  .rail-track {
    position: absolute;
    left: 4px;
    top: 8px;
    bottom: 8px;
    width: 2px;
    background: #e5e7eb;
    border-radius: 2px;
    overflow: hidden;
  }
  .rail-fill {
    width: 100%;
    height: 20%;
    background: linear-gradient(180deg, #2563eb 0%, #fb8c6c 100%);
    border-radius: 2px;
    transition: height 0.35s cubic-bezier(0.22, 1, 0.36, 1);
  }
  .act-card {
    position: relative;
    padding: 8px 10px;
    border-radius: 10px;
    border: 1px solid #e5e7eb;
    background: #f8f9fb;
    cursor: pointer;
    transition: border-color 0.2s ease, background 0.2s ease, transform 0.2s ease, box-shadow 0.2s ease;
    text-align: left;
  }
  .act-card:hover {
    border-color: #93c5fd;
    background: #ffffff;
    transform: translateX(2px);
  }
  .act-card.active {
    border-color: #2563eb;
    background: #ffffff;
    box-shadow: 0 4px 14px rgba(37, 99, 235, 0.08);
  }
  .act-card::before {
    content: "";
    position: absolute;
    left: -13px;
    top: 14px;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: #cbd5e1;
    border: 2px solid #ffffff;
    transition: background 0.2s ease, transform 0.2s ease;
  }
  .act-card.active::before {
    background: #2563eb;
    transform: scale(1.25);
  }
  .act-top {
    display: flex;
    align-items: center;
    gap: 7px;
  }
  .act-num {
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-size: 10px;
    font-weight: 700;
    padding: 2px 6px;
    border-radius: 5px;
    background: #e2e8f0;
    color: #0f172a;
    flex-shrink: 0;
  }
  .act-card.active .act-num {
    background: #0b1528;
    color: #ffffff;
  }
  .act-title {
    font-size: 12.5px;
    font-weight: 700;
    color: #0f172a;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .act-desc {
    font-size: 11px;
    line-height: 1.38;
    color: #64748b;
    margin-top: 3px;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .act-card.active .act-desc {
    color: #475569;
  }
  .act-progress-bar {
    height: 2.5px;
    width: 100%;
    background: #eff6ff;
    border-radius: 2px;
    margin-top: 6px;
    overflow: hidden;
    display: none;
  }
  .act-card.active .act-progress-bar {
    display: block;
  }
  .act-progress-fill {
    height: 100%;
    width: 0%;
    background: linear-gradient(90deg, #2563eb, #fb8c6c);
    border-radius: 2px;
  }
  .spine-controls {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
    padding-top: 8px;
    border-top: 1px solid #f1f5f9;
  }
  .ctrl-btn {
    padding: 5px 10px;
    border-radius: 8px;
    border: 1px solid #e5e7eb;
    background: #ffffff;
    color: #0f172a;
    font-family: inherit;
    font-size: 11px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.16s ease;
  }
  .ctrl-btn:hover {
    border-color: #2563eb;
    color: #2563eb;
    background: #eff6ff;
  }
  .ctrl-btn.auto-on {
    background: #0b1528;
    border-color: #0b1528;
    color: #ffffff;
  }
  .ctrl-btn.auto-on .auto-indicator {
    color: #fb8c6c;
  }
  .canvas-col {
    position: relative;
    background: #f8f9fb;
    overflow: hidden;
  }
  canvas#storyCanvas {
    width: 100%;
    height: 100%;
    display: block;
    cursor: crosshair;
  }
  .canvas-badge {
    position: absolute;
    left: 14px;
    bottom: 12px;
    padding: 5px 11px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.92);
    border: 1px solid #e5e7eb;
    backdrop-filter: blur(6px);
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 10.5px;
    color: #475569;
    pointer-events: none;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.04);
  }
  .canvas-badge-tag {
    font-family: 'JetBrains Mono', ui-monospace, monospace;
    font-weight: 700;
    color: #2563eb;
    font-size: 10px;
  }
</style>
</head>
<body>
<div class="stage-shell" id="stageShell" tabindex="0">
  <div class="stage-header">
    <div class="eyebrow-wrap">
      <span class="live-dot"></span>
      <span>Interactive Architecture Story &middot; Real-Time Rendering</span>
    </div>
    <div class="hud-pills">
      <span class="hud-pill cobalt" id="hudCsi">CSI 0.0</span>
      <span class="hud-pill" id="hudOlap">OLAP FACTS 0</span>
      <span class="hud-pill coral" id="hudSys">WORKERS 4 &middot; CPU 0%</span>
    </div>
  </div>

  <div class="stage-body">
    <div class="spine-col">
      <div class="acts-list" id="actsList">
        <div class="rail-track"><div class="rail-fill" id="railFill"></div></div>
      </div>
      <div class="spine-controls">
        <button class="ctrl-btn" id="btnPrev" type="button">&larr; Prev Act</button>
        <button class="ctrl-btn auto-on" id="btnAuto" type="button"><span class="auto-indicator">&#9679;</span> Auto-Story</button>
        <button class="ctrl-btn" id="btnNext" type="button">Next Act &rarr;</button>
      </div>
    </div>

    <div class="canvas-col" id="canvasWrap">
      <canvas id="storyCanvas"></canvas>
      <div class="canvas-badge">
        <span class="canvas-badge-tag" id="badgeTag">ACT 01</span>
        <span>Move cursor to interact &middot; Scroll or click acts</span>
      </div>
    </div>
  </div>
</div>

<script>
(function () {
  const LIVE_STATS = __LIVE_STATS_JSON__;

  const ACTS = [
    {
      num: "01",
      tag: "ACT 01 · ROUTING",
      title: "Hybrid Brain & Semantic RAG",
      desc: "Local intent routing splits prompts across DeepSeek Code, ChromaDB vector recall, and Ollama LLMs."
    },
    {
      num: "02",
      tag: "ACT 02 · PARALLEL DAG",
      title: "Parallel DAG Operations Hub",
      desc: "Hardware-adaptive worker pool executes multi-model fan-out with dependency scheduling & SQLite history."
    },
    {
      num: "03",
      tag: "ACT 03 · 3D ANALYTICS",
      title: "3D OLAP Multidimensional Cube",
      desc: "Real-time Star Schema ETL powers interactive Roll-up, Drill-down, Slice, Dice, and Pivot analytics."
    },
    {
      num: "04",
      tag: "ACT 04 · FORMAL CS",
      title: "Turing Machine & Compilers",
      desc: "Formal 7-tuple DTM/NTM/Multi-Tape simulation paired with Regex->DFA, PDA stacks & CFG parse trees."
    },
    {
      num: "05",
      tag: "ACT 05 · LOCAL NLE",
      title: "5-Phase Local NLE Video Studio",
      desc: "Multi-clip FFmpeg timeline with xfade transitions, Cinema LUTs, offline TTS ducking & gold karaoke."
    }
  ];

  // Hydrate HUD pills with real telemetry
  document.getElementById("hudCsi").textContent = "CSI " + Number(LIVE_STATS.csi || 0).toFixed(2);
  document.getElementById("hudOlap").textContent = "OLAP FACTS " + (LIVE_STATS.olap_facts || 0);
  document.getElementById("hudSys").textContent =
    "WORKERS " + (LIVE_STATS.workers || 4) + " \u00b7 CPU " + Number(LIVE_STATS.cpu_pct || 0).toFixed(1) + "%";

  const actsList = document.getElementById("actsList");
  const railFill = document.getElementById("railFill");
  const badgeTag = document.getElementById("badgeTag");
  const btnPrev = document.getElementById("btnPrev");
  const btnNext = document.getElementById("btnNext");
  const btnAuto = document.getElementById("btnAuto");
  const shell = document.getElementById("stageShell");
  const canvasWrap = document.getElementById("canvasWrap");
  const canvas = document.getElementById("storyCanvas");
  const ctx = canvas.getContext("2d");

  const CYCLE_MS = 5200;
  let currentAct = 0;
  let autoPlay = true;
  let actStartMs = performance.now();
  let transitionT = 1;
  let lastWheelMs = 0;
  let targetMx = 0;
  let targetMy = 0;
  let mx = 0;
  let my = 0;
  let hovering = false;

  // Build chapter buttons
  const cardEls = [];
  const progEls = [];
  ACTS.forEach(function (act, idx) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "act-card" + (idx === 0 ? " active" : "");
    btn.innerHTML =
      '<div class="act-top">' +
      '<span class="act-num">' + act.num + '</span>' +
      '<span class="act-title">' + act.title + '</span>' +
      '</div>' +
      '<div class="act-desc">' + act.desc + '</div>' +
      '<div class="act-progress-bar"><div class="act-progress-fill"></div></div>';
    btn.addEventListener("click", function () {
      autoPlay = false;
      syncAutoButton();
      setAct(idx);
    });
    actsList.appendChild(btn);
    cardEls.push(btn);
    progEls.push(btn.querySelector(".act-progress-fill"));
  });

  function syncAutoButton() {
    if (autoPlay) {
      btnAuto.classList.add("auto-on");
      btnAuto.innerHTML = '<span class="auto-indicator">&#9679;</span> Auto-Story';
    } else {
      btnAuto.classList.remove("auto-on");
      btnAuto.innerHTML = '<span class="auto-indicator">&#9675;</span> Paused';
    }
  }

  function setAct(idx) {
    currentAct = ((idx % ACTS.length) + ACTS.length) % ACTS.length;
    actStartMs = performance.now();
    transitionT = 0;
    cardEls.forEach(function (el, i) {
      el.classList.toggle("active", i === currentAct);
    });
    railFill.style.height = (((currentAct + 1) / ACTS.length) * 100) + "%";
    badgeTag.textContent = ACTS[currentAct].tag;
  }

  btnPrev.addEventListener("click", function () {
    autoPlay = false;
    syncAutoButton();
    setAct(currentAct - 1);
  });
  btnNext.addEventListener("click", function () {
    autoPlay = false;
    syncAutoButton();
    setAct(currentAct + 1);
  });
  btnAuto.addEventListener("click", function () {
    autoPlay = !autoPlay;
    actStartMs = performance.now();
    syncAutoButton();
  });

  shell.addEventListener("wheel", function (e) {
    const now = performance.now();
    if (Math.abs(e.deltaY) < 8) return;
    e.preventDefault();
    if (now - lastWheelMs < 440) return;
    lastWheelMs = now;
    setAct(currentAct + (e.deltaY > 0 ? 1 : -1));
  }, { passive: false });

  shell.addEventListener("keydown", function (e) {
    if (e.key === "ArrowRight" || e.key === "ArrowDown") {
      e.preventDefault();
      setAct(currentAct + 1);
    } else if (e.key === "ArrowLeft" || e.key === "ArrowUp") {
      e.preventDefault();
      setAct(currentAct - 1);
    }
  });

  canvasWrap.addEventListener("mousemove", function (e) {
    const rect = canvasWrap.getBoundingClientRect();
    targetMx = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
    targetMy = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
    hovering = true;
  });
  canvasWrap.addEventListener("mouseleave", function () {
    targetMx = 0;
    targetMy = 0;
    hovering = false;
  });

  function resizeCanvas() {
    const rect = canvasWrap.getBoundingClientRect();
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.max(1, Math.floor(rect.width * dpr));
    canvas.height = Math.max(1, Math.floor(rect.height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  window.addEventListener("resize", resizeCanvas);
  resizeCanvas();

  // Drawing primitives
  function roundRect(x, y, w, h, r) {
    const rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    ctx.moveTo(x + rad, y);
    ctx.arcTo(x + w, y, x + w, y + h, rad);
    ctx.arcTo(x + w, y + h, x, y + h, rad);
    ctx.arcTo(x, y + h, x, y, rad);
    ctx.arcTo(x, y, x + w, y, rad);
    ctx.closePath();
  }

  function quadPoint(p0, p1, p2, t) {
    const u = 1 - t;
    return {
      x: u * u * p0.x + 2 * u * t * p1.x + t * t * p2.x,
      y: u * u * p0.y + 2 * u * t * p1.y + t * t * p2.y
    };
  }

  function drawGrid(w, h) {
    ctx.fillStyle = "#f8f9fb";
    ctx.fillRect(0, 0, w, h);
    ctx.fillStyle = "#dbe3ee";
    const step = 24;
    const ox = -mx * 6;
    const oy = -my * 6;
    for (let x = (step / 2) + (ox % step); x < w; x += step) {
      for (let y = (step / 2) + (oy % step); y < h; y += step) {
        ctx.fillRect(x, y, 1.5, 1.5);
      }
    }
  }

  function drawPillBox(x, y, w, h, title, sub, stroke, fill, accentDot) {
    ctx.save();
    ctx.shadowColor = "rgba(15, 23, 42, 0.06)";
    ctx.shadowBlur = 12;
    ctx.shadowOffsetY = 4;
    roundRect(x, y, w, h, 10);
    ctx.fillStyle = fill || "#ffffff";
    ctx.fill();
    ctx.restore();

    roundRect(x, y, w, h, 10);
    ctx.strokeStyle = stroke || "#e5e7eb";
    ctx.lineWidth = 1.4;
    ctx.stroke();

    if (accentDot) {
      ctx.beginPath();
      ctx.arc(x + 14, y + h / 2, 4, 0, Math.PI * 2);
      ctx.fillStyle = accentDot;
      ctx.fill();
    }
    const tx = accentDot ? x + 26 : x + 12;
    ctx.fillStyle = "#0f172a";
    ctx.font = "700 11.5px 'Space Grotesk', system-ui, sans-serif";
    ctx.textBaseline = "middle";
    ctx.fillText(title, tx, sub ? y + h * 0.37 : y + h * 0.5);
    if (sub) {
      ctx.fillStyle = "#64748b";
      ctx.font = "600 9.5px 'JetBrains Mono', monospace";
      ctx.fillText(sub, tx, y + h * 0.69);
    }
  }

  // ACT 01: Hybrid Brain & Semantic RAG
  function drawActBrain(w, h, t, alpha) {
    const px = mx * 10;
    const py = my * 8;
    const src = { x: w * 0.16 + px * 0.4, y: h * 0.50 + py * 0.4 };
    const hub = { x: w * 0.45 + px * 0.8, y: h * 0.50 + py * 0.8 };
    const targets = [
      { x: w * 0.78 + px * 1.1, y: h * 0.24 + py * 1.1, title: "DeepSeek Code", sub: "AST + Debug", col: "#2563eb" },
      { x: w * 0.78 + px * 1.1, y: h * 0.50 + py * 1.1, title: "Chroma RAG", sub: "Vector Recall", col: "#fb8c6c" },
      { x: w * 0.78 + px * 1.1, y: h * 0.76 + py * 1.1, title: "Ollama LLM", sub: "100% Local", col: "#0b1528" }
    ];

    ctx.save();
    ctx.globalAlpha = alpha;

    // Self-drawing curve from src to hub
    ctx.beginPath();
    ctx.moveTo(src.x + 56, src.y);
    ctx.lineTo(hub.x - 42, hub.y);
    ctx.strokeStyle = "#cbd5e1";
    ctx.lineWidth = 2;
    ctx.setLineDash([6, 5]);
    ctx.lineDashOffset = -t * 36;
    ctx.stroke();

    // Packet from src -> hub
    const pIn = (t * 0.9) % 1;
    const inX = (src.x + 56) + ((hub.x - 42) - (src.x + 56)) * pIn;
    ctx.setLineDash([]);
    ctx.beginPath();
    ctx.arc(inX, hub.y, 4.5, 0, Math.PI * 2);
    ctx.fillStyle = "#2563eb";
    ctx.fill();

    // Bezier fan-out curves
    targets.forEach(function (tg, i) {
      const p0 = { x: hub.x + 42, y: hub.y };
      const cp = { x: (hub.x + tg.x) * 0.5, y: tg.y };
      const p2 = { x: tg.x - 66, y: tg.y };

      ctx.beginPath();
      ctx.moveTo(p0.x, p0.y);
      ctx.quadraticCurveTo(cp.x, cp.y, p2.x, p2.y);
      ctx.strokeStyle = tg.col;
      ctx.globalAlpha = alpha * 0.35;
      ctx.lineWidth = 2.2;
      ctx.setLineDash([8, 6]);
      ctx.lineDashOffset = -t * (38 + i * 7);
      ctx.stroke();

      // Solid animated self-draw pulse
      ctx.globalAlpha = alpha;
      const pt = quadPoint(p0, cp, p2, (t * 0.65 + i * 0.33) % 1);
      ctx.setLineDash([]);
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 5, 0, Math.PI * 2);
      ctx.fillStyle = tg.col;
      ctx.fill();
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 9, 0, Math.PI * 2);
      ctx.strokeStyle = tg.col;
      ctx.globalAlpha = alpha * 0.25;
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.globalAlpha = alpha;

      drawPillBox(tg.x - 66, tg.y - 22, 134, 44, tg.title, tg.sub, "#dbe3ee", "#ffffff", tg.col);
    });

    // Source prompt box
    drawPillBox(src.x - 58, src.y - 22, 114, 44, "User Prompt", "CSI " + Number(LIVE_STATS.csi || 0).toFixed(1), "#cbd5e1", "#ffffff", "#0b1528");

    // Central Master Router hub with pulsing orbital ring
    const pulse = (Math.sin(t * 3.5) + 1) * 0.5;
    ctx.beginPath();
    ctx.arc(hub.x, hub.y, 44 + pulse * 6, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(37, 99, 235, " + (0.28 - pulse * 0.18) + ")";
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(hub.x, hub.y, 38, 0, Math.PI * 2);
    ctx.fillStyle = "#0b1528";
    ctx.fill();
    ctx.strokeStyle = "#2563eb";
    ctx.lineWidth = 2.5;
    ctx.stroke();

    ctx.fillStyle = "#ffffff";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.font = "700 10.5px 'JetBrains Mono', monospace";
    ctx.fillText("MASTER", hub.x, hub.y - 6);
    ctx.fillStyle = "#93c5fd";
    ctx.font = "700 10px 'JetBrains Mono', monospace";
    ctx.fillText("ROUTER", hub.x, hub.y + 8);
    ctx.textAlign = "left";
    ctx.restore();
  }

  // ACT 02: Parallel DAG Operations Hub
  function drawActDag(w, h, t, alpha) {
    const px = mx * 9;
    const py = my * 7;
    const lanes = [
      { y: h * 0.25 + py, label: "Worker 1 · Regex->DFA", pct: (t * 0.42 + 0.15) % 1, col: "#2563eb" },
      { y: h * 0.50 + py, label: "Worker 2 · Turing O(n)", pct: (t * 0.36 + 0.50) % 1, col: "#fb8c6c" },
      { y: h * 0.75 + py, label: "Worker 3 · Multi-Model", pct: (t * 0.48 + 0.75) % 1, col: "#0b1528" }
    ];
    const sink = { x: w * 0.80 + px, y: h * 0.50 + py };

    ctx.save();
    ctx.globalAlpha = alpha;

    // Top adaptive telemetry banner inside canvas
    drawPillBox(w * 0.08 + px * 0.4, 22, 210, 30, "Pool: " + (LIVE_STATS.workers || 4) + " Adaptive Workers", null, "#bfdbfe", "#eff6ff", "#2563eb");

    lanes.forEach(function (ln, idx) {
      const lx = w * 0.08 + px * 0.6;
      const lw = w * 0.44;
      const lh = 46;
      drawPillBox(lx, ln.y - lh / 2, lw, lh, ln.label, Math.round(ln.pct * 100) + "% complete", "#e2e8f0", "#ffffff", ln.col);

      // Progress track inside worker card
      const barX = lx + 26;
      const barW = lw - 42;
      const barY = ln.y + 13;
      roundRect(barX, barY, barW, 4.5, 2);
      ctx.fillStyle = "#e2e8f0";
      ctx.fill();
      roundRect(barX, barY, Math.max(8, barW * ln.pct), 4.5, 2);
      ctx.fillStyle = ln.col;
      ctx.fill();

      // DAG converging curved edge -> sink
      const p0 = { x: lx + lw, y: ln.y };
      const cp = { x: (lx + lw + sink.x) * 0.5, y: ln.y };
      const p2 = { x: sink.x - 58, y: sink.y };
      ctx.beginPath();
      ctx.moveTo(p0.x, p0.y);
      ctx.quadraticCurveTo(cp.x, cp.y, p2.x, p2.y);
      ctx.strokeStyle = ln.col;
      ctx.globalAlpha = alpha * 0.35;
      ctx.lineWidth = 2;
      ctx.setLineDash([7, 5]);
      ctx.lineDashOffset = -t * 30;
      ctx.stroke();

      ctx.globalAlpha = alpha;
      ctx.setLineDash([]);
      const pt = quadPoint(p0, cp, p2, (t * 0.7 + idx * 0.28) % 1);
      ctx.beginPath();
      ctx.arc(pt.x, pt.y, 4.5, 0, Math.PI * 2);
      ctx.fillStyle = ln.col;
      ctx.fill();
    });

    // Sink ripple + box
    const rip = (t * 0.8) % 1;
    ctx.beginPath();
    ctx.arc(sink.x, sink.y, 32 + rip * 26, 0, Math.PI * 2);
    ctx.strokeStyle = "rgba(37, 99, 235, " + (0.45 * (1 - rip)) + ")";
    ctx.lineWidth = 2;
    ctx.stroke();

    drawPillBox(sink.x - 58, sink.y - 26, 116, 52, "DAG JOIN", "-> OLAP / SQLite", "#2563eb", "#0b1528", null);
    ctx.fillStyle = "#ffffff";
    ctx.font = "700 11px 'JetBrains Mono', monospace";
    ctx.textAlign = "center";
    ctx.fillText("DAG JOIN", sink.x, sink.y - 7);
    ctx.fillStyle = "#93c5fd";
    ctx.font = "600 9.5px 'JetBrains Mono', monospace";
    ctx.fillText("-> OLAP FACTS", sink.x, sink.y + 10);
    ctx.textAlign = "left";
    ctx.restore();
  }

  // ACT 03: 3D OLAP Multidimensional Cube
  function drawActOlap(w, h, t, alpha) {
    ctx.save();
    ctx.globalAlpha = alpha;

    const cx = w * 0.50;
    const cy = h * 0.52;
    const yaw = t * 0.45 + mx * 0.75;
    const pitch = 0.52 + my * 0.45;
    const cyaw = Math.cos(yaw), syaw = Math.sin(yaw);
    const cpit = Math.cos(pitch), spit = Math.sin(pitch);

    function proj(x, y, z) {
      const x1 = x * cyaw - z * syaw;
      const z1 = x * syaw + z * cyaw;
      const y2 = y * cpit - z1 * spit;
      const z2 = y * spit + z1 * cpit;
      const scale = 320 / (320 - z2);
      return { x: cx + x1 * scale, y: cy + y2 * scale, z: z2 };
    }

    const explode = 1 + (Math.sin(t * 1.9) + 1) * 0.13 + (hovering ? 0.08 : 0);
    const step = 28 * explode;
    const half = 10.5;
    const voxels = [];

    for (let ix = -1; ix <= 1; ix++) {
      for (let iy = -1; iy <= 1; iy++) {
        for (let iz = -1; iz <= 1; iz++) {
          const center = proj(ix * step, iy * step, iz * step);
          let kind = "slate";
          if (ix === 1 && iy === -1 && iz === 1) kind = "coral";
          else if (iy === 0) kind = "cobalt";
          voxels.push({ ix: ix, iy: iy, iz: iz, depth: center.z, kind: kind });
        }
      }
    }
    voxels.sort(function (a, b) { return a.depth - b.depth; });

    const faceVerts = [
      [[1,1,1],[1,-1,1],[1,-1,-1],[1,1,-1]],
      [[-1,1,1],[-1,1,-1],[-1,-1,-1],[-1,-1,1]],
      [[-1,-1,-1],[1,-1,-1],[1,-1,1],[-1,-1,1]],
      [[-1,1,-1],[-1,1,1],[1,1,1],[1,1,-1]],
      [[-1,-1,1],[1,-1,1],[1,1,1],[-1,1,1]],
      [[-1,-1,-1],[-1,1,-1],[1,1,-1],[1,-1,-1]]
    ];

    const palettes = {
      coral: ["#fb8c6c", "#f97352", "#ea580c"],
      cobalt: ["#60a5fa", "#3b82f6", "#2563eb"],
      slate: ["#ffffff", "#f1f5f9", "#e2e8f0"]
    };

    voxels.forEach(function (v) {
      const bx = v.ix * step, by = v.iy * step, bz = v.iz * step;
      const faces = [];
      faceVerts.forEach(function (fv, fi) {
        const pts = fv.map(function (c) {
          return proj(bx + c[0] * half, by + c[1] * half, bz + c[2] * half);
        });
        const avgZ = (pts[0].z + pts[1].z + pts[2].z + pts[3].z) / 4;
        faces.push({ pts: pts, avgZ: avgZ, shade: fi % 3 });
      });
      faces.sort(function (a, b) { return a.avgZ - b.avgZ; });
      const pal = palettes[v.kind];
      faces.slice(3).forEach(function (f) {
        ctx.beginPath();
        ctx.moveTo(f.pts[0].x, f.pts[0].y);
        for (let k = 1; k < 4; k++) ctx.lineTo(f.pts[k].x, f.pts[k].y);
        ctx.closePath();
        ctx.fillStyle = pal[f.shade];
        ctx.fill();
        ctx.strokeStyle = v.kind === "slate" ? "#cbd5e1" : "rgba(255,255,255,0.55)";
        ctx.lineWidth = 1;
        ctx.stroke();
      });
    });

    // Axis badges
    drawPillBox(16, 18, 128, 30, "Slice · Roll-up", null, "#bfdbfe", "#eff6ff", "#2563eb");
    drawPillBox(w - 144, 18, 128, 30, "Dice Focus Cell", null, "#fed7ca", "#fff4f0", "#fb8c6c");
    ctx.fillStyle = "#475569";
    ctx.font = "700 10px 'JetBrains Mono', monospace";
    ctx.fillText("AXES: FEATURES (Y) \u00d7 MEMORY (X) \u00d7 TIME (Z)", 18, h - 42);
    ctx.restore();
  }

  // ACT 04: Turing Machine & Compilers
  function drawActTuring(w, h, t, alpha) {
    const px = mx * 8;
    const py = my * 6;
    ctx.save();
    ctx.globalAlpha = alpha;

    const tape = ["0", "1", "1", "0", "1", "0", "\u2294", "\u2294"];
    const headIdx = Math.floor((t * 1.4) % 6);
    const cellW = 44;
    const startX = (w - tape.length * cellW) * 0.5 + px * 0.5;
    const tapeY = h * 0.22 + py * 0.5;

    ctx.fillStyle = "#475569";
    ctx.font = "700 10px 'JetBrains Mono', monospace";
    ctx.fillText("7-TUPLE TAPE · STEP " + Math.floor(t * 3.2), startX, tapeY - 16);

    tape.forEach(function (sym, i) {
      const cx = startX + i * cellW;
      const isHead = i === headIdx;
      roundRect(cx + 2, tapeY, cellW - 4, 42, 7);
      ctx.fillStyle = isHead ? "#eff6ff" : "#ffffff";
      ctx.fill();
      ctx.strokeStyle = isHead ? "#2563eb" : "#cbd5e1";
      ctx.lineWidth = isHead ? 2.2 : 1.2;
      ctx.stroke();

      ctx.fillStyle = isHead ? "#1d4ed8" : "#0f172a";
      ctx.font = "700 15px 'JetBrains Mono', monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(sym, cx + cellW * 0.5, tapeY + 21);
    });

    // Animated coral read/write head pointer
    const headCenter = startX + headIdx * cellW + cellW * 0.5;
    ctx.beginPath();
    ctx.moveTo(headCenter, tapeY + 46);
    ctx.lineTo(headCenter - 8, tapeY + 60);
    ctx.lineTo(headCenter + 8, tapeY + 60);
    ctx.closePath();
    ctx.fillStyle = "#fb8c6c";
    ctx.fill();

    // Synchronized 3-state Automaton (q0 -> q1 -> q_acc)
    const states = [
      { x: w * 0.24 + px, y: h * 0.68 + py, name: "q0", accept: false },
      { x: w * 0.50 + px, y: h * 0.68 + py, name: "q1", accept: false },
      { x: w * 0.76 + px, y: h * 0.68 + py, name: "q_acc", accept: true }
    ];
    const activeState = headIdx % 3;

    // Self-drawing curved transitions
    for (let s = 0; s < 2; s++) {
      const a = states[s], b = states[s + 1];
      ctx.beginPath();
      ctx.moveTo(a.x + 26, a.y - 6);
      ctx.quadraticCurveTo((a.x + b.x) * 0.5, a.y - 44, b.x - 26, b.y - 6);
      ctx.strokeStyle = activeState === s ? "#2563eb" : "#94a3b8";
      ctx.lineWidth = 2;
      ctx.setLineDash([6, 4]);
      ctx.lineDashOffset = -t * 28;
      ctx.stroke();
      ctx.setLineDash([]);
    }

    states.forEach(function (st, idx) {
      const active = idx === activeState;
      if (active) {
        ctx.beginPath();
        ctx.arc(st.x, st.y, 33 + Math.sin(t * 5) * 3, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(37, 99, 235, 0.14)";
        ctx.fill();
      }
      ctx.beginPath();
      ctx.arc(st.x, st.y, 25, 0, Math.PI * 2);
      ctx.fillStyle = active ? "#0b1528" : "#ffffff";
      ctx.fill();
      ctx.strokeStyle = active ? "#2563eb" : "#94a3b8";
      ctx.lineWidth = 2;
      ctx.stroke();

      if (st.accept) {
        ctx.beginPath();
        ctx.arc(st.x, st.y, 20, 0, Math.PI * 2);
        ctx.strokeStyle = active ? "#fb8c6c" : "#cbd5e1";
        ctx.lineWidth = 1.5;
        ctx.stroke();
      }

      ctx.fillStyle = active ? "#ffffff" : "#0f172a";
      ctx.font = "700 11.5px 'JetBrains Mono', monospace";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(st.name, st.x, st.y);
    });
    ctx.textAlign = "left";
    ctx.restore();
  }

  // ACT 05: 5-Phase Local NLE Video Studio
  function drawActVideo(w, h, t, alpha) {
    const px = mx * 8;
    const py = my * 6;
    ctx.save();
    ctx.globalAlpha = alpha;

    const padX = 24;
    const usableW = w - padX * 2;
    const playPct = (t * 0.22) % 1;
    const playX = padX + usableW * playPct;

    // Preview Monitor Frame
    const monW = Math.min(260, usableW * 0.62);
    const monH = 122;
    const monX = (w - monW) * 0.5 + px * 0.5;
    const monY = 20 + py * 0.5;
    roundRect(monX, monY, monW, monH, 12);
    ctx.fillStyle = "#0b1528";
    ctx.fill();
    ctx.strokeStyle = "#cbd5e1";
    ctx.lineWidth = 2;
    ctx.stroke();

    // Subtle Ken Burns sweep inside monitor
    const kb = Math.sin(t * 1.4) * 8;
    ctx.beginPath();
    ctx.arc(monX + monW * 0.72 + kb, monY + 46, 26, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(251, 140, 108, 0.85)";
    ctx.fill();
    ctx.fillStyle = "#ffffff";
    ctx.font = "700 12px 'Space Grotesk', sans-serif";
    ctx.fillText("CK LABS LUT + XFADE", monX + 16, monY + 34);
    ctx.fillStyle = "#93c5fd";
    ctx.font = "600 10px 'JetBrains Mono', monospace";
    ctx.fillText("1920x1080 · 30 FPS · H.264", monX + 16, monY + 54);
    ctx.fillStyle = "#fbbf24";
    ctx.font = "700 11px 'Space Grotesk', sans-serif";
    ctx.fillText("Word-by-Word Karaoke Active", monX + 16, monY + 96);

    // Track 1: V1 Video Clips + xfade overlap
    const trY1 = 166;
    roundRect(padX, trY1, usableW * 0.48, 34, 7);
    ctx.fillStyle = "#eff6ff";
    ctx.fill();
    ctx.strokeStyle = "#2563eb";
    ctx.lineWidth = 1.4;
    ctx.stroke();
    roundRect(padX + usableW * 0.46, trY1, usableW * 0.54, 34, 7);
    ctx.fillStyle = "#ffffff";
    ctx.fill();
    ctx.strokeStyle = "#0b1528";
    ctx.stroke();

    ctx.fillStyle = "#1d4ed8";
    ctx.font = "700 10px 'JetBrains Mono', monospace";
    ctx.fillText("V1 · INTRO CLIP", padX + 10, trY1 + 21);
    ctx.fillStyle = "#0f172a";
    ctx.fillText("V1 · CODE TYPING + CHARTS", padX + usableW * 0.49, trY1 + 21);

    // xfade diamond badge
    const xfx = padX + usableW * 0.47;
    ctx.save();
    ctx.translate(xfx, trY1 + 17);
    ctx.rotate(Math.PI / 4);
    ctx.fillStyle = "#fb8c6c";
    ctx.fillRect(-7, -7, 14, 14);
    ctx.restore();

    // Track 2: A1 Voiceover Waveform
    const trY2 = 212;
    roundRect(padX, trY2, usableW, 42, 7);
    ctx.fillStyle = "#ffffff";
    ctx.fill();
    ctx.strokeStyle = "#e2e8f0";
    ctx.stroke();
    ctx.fillStyle = "#64748b";
    ctx.font = "700 9.5px 'JetBrains Mono', monospace";
    ctx.fillText("A1 TTS + AUTO-DUCKING", padX + 10, trY2 + 13);

    const bars = 46;
    for (let b = 0; b < bars; b++) {
      const bx = padX + 14 + b * ((usableW - 28) / bars);
      const bh = 6 + Math.abs(Math.sin(t * 4.5 + b * 0.55)) * 16;
      ctx.fillStyle = bx < playX ? "#2563eb" : "#cbd5e1";
      ctx.fillRect(bx, trY2 + 36 - bh, 3.5, bh);
    }

    // Track 3: T1 Karaoke Captions
    const trY3 = 266;
    const words = ["Build,", "Simulate,", "Orchestrate", "Local", "AI"];
    const wWidth = (usableW - 24) / words.length;
    const activeWord = Math.floor(playPct * words.length);
    words.forEach(function (wd, wi) {
      const wx = padX + wi * (wWidth + 6);
      const isSpoken = wi === activeWord;
      roundRect(wx, trY3, wWidth, 30, 7);
      ctx.fillStyle = isSpoken ? "#0b1528" : "#ffffff";
      ctx.fill();
      ctx.strokeStyle = isSpoken ? "#fb8c6c" : "#e2e8f0";
      ctx.lineWidth = isSpoken ? 1.8 : 1;
      ctx.stroke();
      ctx.fillStyle = isSpoken ? "#fb8c6c" : "#475569";
      ctx.font = "700 10.5px 'Space Grotesk', sans-serif";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(wd, wx + wWidth * 0.5, trY3 + 15);
    });
    ctx.textAlign = "left";

    // Sweeping playhead line + timecode
    ctx.beginPath();
    ctx.moveTo(playX, 154);
    ctx.lineTo(playX, 306);
    ctx.strokeStyle = "#dc2626";
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = "#dc2626";
    roundRect(playX - 24, 138, 48, 16, 4);
    ctx.fill();
    ctx.fillStyle = "#ffffff";
    ctx.font = "700 9px 'JetBrains Mono', monospace";
    ctx.textAlign = "center";
    ctx.fillText("00:0" + Math.floor(playPct * 9), playX, 149);
    ctx.textAlign = "left";
    ctx.restore();
  }

  function frame(now) {
    const t = now * 0.001;
    mx += (targetMx - mx) * 0.09;
    my += (targetMy - my) * 0.09;
    transitionT = Math.min(1, transitionT + 0.075);

    const elapsed = now - actStartMs;
    if (autoPlay && elapsed >= CYCLE_MS) {
      setAct(currentAct + 1);
    }
    const pct = autoPlay ? Math.min(100, (elapsed / CYCLE_MS) * 100) : 100;
    if (progEls[currentAct]) {
      progEls[currentAct].style.width = pct + "%";
    }

    const rect = canvasWrap.getBoundingClientRect();
    const w = rect.width;
    const h = rect.height;
    drawGrid(w, h);

    const alpha = transitionT;
    if (currentAct === 0) drawActBrain(w, h, t, alpha);
    else if (currentAct === 1) drawActDag(w, h, t, alpha);
    else if (currentAct === 2) drawActOlap(w, h, t, alpha);
    else if (currentAct === 3) drawActTuring(w, h, t, alpha);
    else drawActVideo(w, h, t, alpha);

    requestAnimationFrame(frame);
  }

  requestAnimationFrame(frame);
})();
</script>
</body>
</html>
"""


def build_storytelling_html(live_stats: Optional[Dict[str, Any]] = None) -> str:
    """Build self-contained AWSMD White Editorial 5-act storytelling HTML."""
    src = live_stats or {}
    payload = {
        "csi": round(float(src.get("csi", 0.0) or 0.0), 2),
        "interactions": int(src.get("interactions", 0) or 0),
        "olap_facts": int(src.get("olap_facts", 0) or 0),
        "workers": int(src.get("workers", 4) or 4),
        "cpu_pct": round(float(src.get("cpu_pct", 0.0) or 0.0), 1),
        "ram_free_gb": round(float(src.get("ram_free_gb", 0.0) or 0.0), 2),
    }
    safe_json = json.dumps(payload).replace("<", "\\u003c")
    return _STORYTELLING_TEMPLATE.replace("__LIVE_STATS_JSON__", safe_json)


def render_ck_storytelling_stage(live_stats: Optional[Dict[str, Any]] = None) -> None:
    """Render the interactive 5-Act Real-Time Rendering & Scrollytelling Stage."""
    html = build_storytelling_html(live_stats)
    components.html(html, height=480, scrolling=False)
