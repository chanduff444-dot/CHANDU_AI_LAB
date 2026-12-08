"""
CK LABS — 60fps True 3D Modelled Scene Editor & Multi-Genre 3D Play-Test Runtime
================================================================================
Pure HTML5 Canvas 3D Software Rasterizer + Multi-Genre 3D Game Engine (100% offline):
  - Perspective 3D camera with orbit, pan, zoom & 4 camera presets (Persp, Iso, Top, Front)
  - 12 procedural compound 3D models + Wavefront .OBJ custom mesh rendering
  - Directional sunlight shading, atmospheric fog, ground shadow discs & wireframe mode
  - 3D RGB Axis Gizmo & XZ/Y visual drag editing + Live 3D Inspector (Edit & Play)
  - 4 Playable 3D Genres: Third-Person Explorer, First-Person FPS, Arcade Racer, Tower Defense
  - WebAudio SFX + BGM, Save/Load progress, Debug Profiler & Standalone 3D HTML5 Export
"""

from __future__ import annotations

import json
from typing import Any, Dict

import streamlit.components.v1 as components


_ENGINE_3D_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>CK Labs 3D Game Engine</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%; overflow: hidden;
    background: #f8f9fb; color: #0f172a;
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
    user-select: none;
  }
  .engine-shell {
    width: 100%; height: 100%;
    display: flex; flex-direction: column;
    background: #ffffff; border: 1px solid #e5e7eb;
    border-radius: 14px; overflow: hidden;
  }
  .toolbar {
    display: flex; align-items: center; justify-content: space-between;
    gap: 6px; padding: 7px 10px;
    background: #ffffff; border-bottom: 1px solid #e5e7eb;
    flex-wrap: wrap; flex-shrink: 0;
  }
  .tb-group { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
  .tb-sep { width: 1px; height: 22px; background: #e5e7eb; margin: 0 2px; }
  .btn {
    padding: 4px 8px; border-radius: 7px; border: 1px solid #e5e7eb;
    background: #f8f9fb; color: #0f172a; font-family: inherit;
    font-size: 11px; font-weight: 600; cursor: pointer;
    display: inline-flex; align-items: center; gap: 4px; white-space: nowrap;
    transition: all 0.14s ease;
  }
  .btn:hover { border-color: #2563eb; color: #2563eb; background: #eff6ff; }
  .btn.active { background: #0b1528; border-color: #0b1528; color: #ffffff; }
  .btn.play { background: #2563eb; border-color: #2563eb; color: #ffffff; }
  .btn.stop { background: #fff4f0; border-color: #fed7ca; color: #c2410c; }
  .btn.coral { background: #fb8c6c; border-color: #fb8c6c; color: #ffffff; }
  .select-mini {
    padding: 4px 7px; border-radius: 7px; border: 1px solid #e5e7eb;
    background: #f8f9fb; font-size: 11px; font-weight: 600; color: #0f172a;
    font-family: inherit;
  }
  .palette-bar {
    display: flex; align-items: center; gap: 5px; padding: 5px 10px;
    background: #f8f9fb; border-bottom: 1px solid #e5e7eb;
    overflow-x: auto; flex-shrink: 0;
  }
  .pal-lbl {
    font-family: 'JetBrains Mono', monospace; font-size: 10px; font-weight: 700;
    color: #2563eb; letter-spacing: 0.7px; margin-right: 4px; text-transform: uppercase;
    white-space: nowrap;
  }
  .workspace { flex: 1; display: flex; min-height: 0; position: relative; }
  .viewport-wrap { flex: 1; position: relative; overflow: hidden; min-width: 0; background: #dbeafe; }
  canvas#glCanvas { width: 100%; height: 100%; display: block; outline: none; }
  .inspector-drawer {
    width: 256px; background: #ffffff; border-left: 1px solid #e5e7eb;
    display: flex; flex-direction: column; overflow-y: auto; flex-shrink: 0;
    font-size: 11.5px;
  }
  .inspector-drawer.hidden { display: none; }
  .insp-head {
    padding: 9px 11px; border-bottom: 1px solid #e5e7eb;
    display: flex; align-items: center; justify-content: space-between;
    font-weight: 700; font-size: 12px; background: #f8f9fb;
  }
  .insp-body { padding: 10px; display: flex; flex-direction: column; gap: 7px; }
  .field-row { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  .field-row-3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 5px; }
  .field label {
    display: block; font-size: 9.5px; font-weight: 700; color: #64748b;
    margin-bottom: 2px; font-family: 'JetBrains Mono', monospace;
  }
  .field input, .field select {
    width: 100%; padding: 4px 6px; border: 1px solid #cbd5e1;
    border-radius: 6px; font-size: 11px; color: #0f172a; background: #ffffff;
  }
  .hud-bar {
    position: absolute; top: 12px; left: 14px; right: 14px;
    display: flex; align-items: center; justify-content: space-between;
    pointer-events: none; gap: 8px; flex-wrap: wrap;
  }
  .hud-card {
    background: rgba(255, 255, 255, 0.92); border: 1px solid #e5e7eb;
    backdrop-filter: blur(6px); border-radius: 999px;
    padding: 5px 12px; display: inline-flex; align-items: center; gap: 11px;
    font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700;
    color: #0f172a; box-shadow: 0 6px 18px rgba(15, 23, 42, 0.08);
    pointer-events: auto;
  }
  .hp-wrap { width: 76px; height: 8px; background: #e2e8f0; border-radius: 999px; overflow: hidden; }
  .hp-fill { height: 100%; background: linear-gradient(90deg, #2563eb, #fb8c6c); width: 100%; transition: width 0.14s; }
  .crosshair {
    position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%);
    width: 22px; height: 22px; pointer-events: none; display: none;
  }
  .crosshair::before, .crosshair::after {
    content: ""; position: absolute; background: rgba(251, 140, 108, 0.92);
  }
  .crosshair::before { left: 10px; top: 0; width: 2px; height: 22px; }
  .crosshair::after { left: 0; top: 10px; width: 22px; height: 2px; }
  .overlay-modal {
    position: absolute; inset: 0; background: rgba(11, 21, 40, 0.72);
    backdrop-filter: blur(5px); display: none; align-items: center; justify-content: center;
    z-index: 20;
  }
  .overlay-modal.show { display: flex; }
  .modal-card {
    background: #ffffff; border: 1px solid #e5e7eb; border-radius: 16px;
    padding: 22px 26px; max-width: 410px; width: 90%; text-align: center;
    box-shadow: 0 22px 45px rgba(15, 23, 42, 0.22);
  }
  .modal-card h2 { font-size: 20px; margin-bottom: 6px; color: #0f172a; }
  .modal-card p { font-size: 12.5px; color: #475569; margin-bottom: 14px; line-height: 1.45; }
  .modal-actions { display: flex; gap: 8px; justify-content: center; flex-wrap: wrap; }
  .debug-panel {
    position: absolute; left: 14px; bottom: 12px;
    background: rgba(11, 21, 40, 0.90); color: #e2e8f0;
    border-radius: 10px; padding: 8px 11px; font-family: 'JetBrains Mono', monospace;
    font-size: 10.5px; max-width: 380px; display: none; pointer-events: auto;
  }
  .debug-panel.show { display: block; }
  .mobile-pad {
    position: absolute; left: 16px; right: 16px; bottom: 14px;
    display: none; justify-content: space-between; align-items: flex-end;
    pointer-events: none; z-index: 10;
  }
  .mobile-pad.show { display: flex; }
  .pad-cluster { display: flex; gap: 6px; pointer-events: auto; }
  .pad-btn {
    width: 44px; height: 44px; border-radius: 12px;
    background: rgba(11, 21, 40, 0.72); color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.25);
    font-weight: 800; font-size: 14px; cursor: pointer;
    display: flex; align-items: center; justify-content: center;
  }
  .toast-msg {
    position: absolute; top: 58px; left: 50%; transform: translateX(-50%);
    background: #0b1528; color: #ffffff; padding: 6px 14px; border-radius: 999px;
    font-size: 11.5px; font-weight: 600; z-index: 15; display: none;
  }
  .status-strip {
    height: 24px; padding: 0 12px; background: #ffffff; border-top: 1px solid #e5e7eb;
    display: flex; align-items: center; justify-content: space-between;
    font-family: 'JetBrains Mono', monospace; font-size: 10px; color: #64748b;
    flex-shrink: 0;
  }
</style>
</head>
<body>
<div class="engine-shell">
  <div class="toolbar">
    <div class="tb-group">
      <button class="btn play" id="btnPlay">&#9654; Play 3D</button>
      <button class="btn" id="btnPause">&#9208; Pause</button>
      <button class="btn" id="btnStep">&#9197; Step</button>
      <button class="btn stop" id="btnStop">&#9209; Stop</button>
      <button class="btn" id="btnRestart">&#8635; Restart</button>
      <span class="tb-sep"></span>
      <select class="select-mini" id="sceneSelect"></select>
      <select class="select-mini" id="camPreset" title="3D Camera View">
        <option value="persp">Cam: Perspective</option>
        <option value="iso">Cam: Isometric</option>
        <option value="top">Cam: Top-Down</option>
        <option value="front">Cam: Front</option>
      </select>
    </div>

    <div class="tb-group" id="editorToolsGroup">
      <button class="btn active" id="toolMoveXZ" title="Move on X/Z Ground Plane">Move XZ</button>
      <button class="btn" id="toolMoveY" title="Raise/Lower Elevation Y">Height Y</button>
      <button class="btn" id="toolResize" title="Scale W/H/D">Resize</button>
      <button class="btn" id="toolRotate" title="Rotate Yaw">Rotate</button>
      <button class="btn active" id="btnSnap">Grid Snap</button>
      <button class="btn" id="btnWire">Wireframe</button>
      <button class="btn" id="btnUndo">Undo</button>
      <button class="btn" id="btnDup">Dup</button>
      <button class="btn" id="btnDel">Del</button>
    </div>

    <div class="tb-group">
      <button class="btn" id="btnAudio">Sound: ON</button>
      <button class="btn" id="btnDebug">Debug</button>
      <button class="btn" id="btnMobile">Pad</button>
      <button class="btn" id="btnShot">Shot</button>
      <button class="btn" id="btnInspectorToggle">Inspector</button>
      <button class="btn" id="btnCopyJson">Copy JSON</button>
      <button class="btn coral" id="btnExportHtml">Export 3D HTML</button>
    </div>
  </div>

  <div class="palette-bar" id="paletteBar">
    <span class="pal-lbl">3D Models:</span>
    <button class="btn" data-add3d="block_3d">+ Block</button>
    <button class="btn" data-add3d="pillar_3d">+ Pillar</button>
    <button class="btn" data-add3d="sphere_3d">+ Sphere</button>
    <button class="btn" data-add3d="pyramid_3d">+ Pyramid</button>
    <button class="btn" data-add3d="torus_3d">+ Torus</button>
    <button class="btn" data-add3d="tree_3d">+ 3D Tree</button>
    <button class="btn" data-add3d="player_3d">+ 3D Hero</button>
    <button class="btn" data-add3d="car_3d">+ 3D Car</button>
    <button class="btn" data-add3d="enemy_3d">+ Drone</button>
    <button class="btn" data-add3d="tower_3d">+ Defense Tower</button>
    <button class="btn" data-add3d="pad_3d">+ Build Pad</button>
    <button class="btn" data-add3d="coin_3d">+ Gold Ring</button>
    <button class="btn" data-add3d="checkpoint_3d">+ Checkpoint</button>
    <button class="btn" data-add3d="portal_3d">+ 3D Portal</button>
  </div>

  <div class="workspace">
    <div class="viewport-wrap" id="viewportWrap">
      <canvas id="glCanvas" tabindex="0"></canvas>
      <div class="crosshair" id="crosshair"></div>

      <div class="hud-bar" id="hudBar" style="display:none;">
        <div class="hud-card">
          <span id="hudLevel">3D WORLD</span>
          <span>SCORE <span id="hudScore" style="color:#2563eb;">0</span></span>
          <span id="hudSpeed" style="color:#fb8c6c; display:none;">0 KM/H</span>
          <div style="display:flex; align-items:center; gap:5px;">
            <span>HP</span>
            <div class="hp-wrap"><div class="hp-fill" id="hudHpFill"></div></div>
            <span id="hudHpText">5/5</span>
          </div>
          <span>LIVES <span id="hudLives">&#9829; 3</span></span>
          <span>TIME <span id="hudTimer">90s</span></span>
        </div>
        <div class="hud-card" id="hudObjCard">OBJECTIVE: REACH PORTAL</div>
      </div>

      <div class="toast-msg" id="toastMsg"></div>

      <div class="debug-panel" id="debugPanel">
        <div id="debugMetrics">FPS: 60 | 3D Tris: 0 | Entities: 0</div>
        <div id="debugVars" style="color:#fb8c6c; margin-top:3px;"></div>
      </div>

      <div class="mobile-pad" id="mobilePad">
        <div class="pad-cluster">
          <button class="pad-btn" data-key="KeyA">&larr;</button>
          <button class="pad-btn" data-key="KeyW">&uarr;</button>
          <button class="pad-btn" data-key="KeyS">&darr;</button>
          <button class="pad-btn" data-key="KeyD">&rarr;</button>
        </div>
        <div class="pad-cluster">
          <button class="pad-btn" data-key="KeyQ">Q</button>
          <button class="pad-btn" data-key="KeyE">E</button>
          <button class="pad-btn" data-key="KeyF" style="background:rgba(251,140,108,0.88);">FIRE</button>
          <button class="pad-btn" data-key="Space" style="background:rgba(37,99,235,0.88); width:58px;">JUMP</button>
        </div>
      </div>

      <div class="overlay-modal" id="overlayModal">
        <div class="modal-card">
          <h2 id="modalTitle">CK 3D Engine</h2>
          <p id="modalDesc">Ready to launch 3D world.</p>
          <div class="modal-actions" id="modalActions"></div>
        </div>
      </div>
    </div>

    <div class="inspector-drawer" id="inspectorDrawer">
      <div class="insp-head">
        <span id="inspTitle">3D Live Inspector</span>
        <span id="inspTag" style="font-family:monospace;font-size:10px;color:#2563eb;"></span>
      </div>
      <div class="insp-body" id="inspBody">
        <div style="color:#64748b;">Click any 3D model in the viewport to inspect its mesh, transform (X/Y/Z), and behavior live.</div>
      </div>
    </div>
  </div>

  <div class="status-strip">
    <span id="statusLeft">3D EDITOR | Left-drag object to move · Right-drag or drag sky to orbit 3D camera · Wheel zoom</span>
    <span id="statusRight">3D Software Rasterizer · 12 Built-in Models + .OBJ</span>
  </div>
</div>

<script>
(function () {
  const INITIAL_PROJECT = __PROJECT_JSON__;
  const IS_STANDALONE = __STANDALONE_FLAG__;

  let project = JSON.parse(JSON.stringify(INITIAL_PROJECT));
  let mode = IS_STANDALONE ? "MENU" : "EDIT"; // EDIT | PLAY | PAUSE | MENU | WIN | LOSE
  let selectedId = null;
  let tool = "move_xz"; // move_xz | move_y | resize | rotate
  let wireframe = false;
  let showDebug = false;
  let showMobile = false;
  let audioMuted = false;

  const undoStack = [];
  const canvas = document.getElementById("glCanvas");
  const ctx = canvas.getContext("2d");
  const wrap = document.getElementById("viewportWrap");
  const inspBody = document.getElementById("inspBody");
  const inspDrawer = document.getElementById("inspectorDrawer");
  const hudBar = document.getElementById("hudBar");
  const modal = document.getElementById("overlayModal");
  const crosshair = document.getElementById("crosshair");

  if (IS_STANDALONE) {
    document.getElementById("paletteBar").style.display = "none";
    document.getElementById("editorToolsGroup").style.display = "none";
    inspDrawer.classList.add("hidden");
  }

  // Editor Camera State (orbit around target)
  const edCam = { tx: 0, ty: 40, tz: 0, yaw: 0.45, pitch: 0.42, dist: 760 };

  function getScene() {
    const list = project.scenes || [];
    for (let i = 0; i < list.length; i++) {
      if (list[i].id === project.active_scene_id) return list[i];
    }
    if (list.length) { project.active_scene_id = list[0].id; return list[0]; }
    return { id: "s1", name: "3D Scene", gravity: 980, width: 1600, height: 1600, objects: [], rules: {} };
  }

  function refreshSceneSelector() {
    const sel = document.getElementById("sceneSelect");
    sel.innerHTML = "";
    (project.scenes || []).forEach(function (sc) {
      const opt = document.createElement("option");
      opt.value = sc.id; opt.textContent = sc.name;
      if (sc.id === project.active_scene_id) opt.selected = true;
      sel.appendChild(opt);
    });
  }
  refreshSceneSelector();

  // Audio Synthesizer (WebAudio)
  let audioCtx = null;
  function ensureAudio() {
    if (audioMuted) return null;
    if (!audioCtx && (window.AudioContext || window.webkitAudioContext)) {
      const AC = window.AudioContext || window.webkitAudioContext;
      audioCtx = new AC();
    }
    if (audioCtx && audioCtx.state === "suspended") audioCtx.resume().catch(function () {});
    return audioCtx;
  }
  function playSfx(kind) {
    if (audioMuted) return;
    const ac = ensureAudio();
    if (!ac) return;
    const now = ac.currentTime;
    const o = ac.createOscillator(), g = ac.createGain();
    o.connect(g); g.connect(ac.destination);
    if (kind === "coin") {
      o.type = "sine"; o.frequency.setValueAtTime(720, now); o.frequency.setValueAtTime(1080, now + 0.06);
      g.gain.setValueAtTime(0.09, now); g.gain.exponentialRampToValueAtTime(0.001, now + 0.18);
      o.start(now); o.stop(now + 0.19);
    } else if (kind === "shoot") {
      o.type = "sawtooth"; o.frequency.setValueAtTime(580, now); o.frequency.exponentialRampToValueAtTime(130, now + 0.1);
      g.gain.setValueAtTime(0.07, now); g.gain.exponentialRampToValueAtTime(0.001, now + 0.11);
      o.start(now); o.stop(now + 0.12);
    } else if (kind === "jump") {
      o.type = "triangle"; o.frequency.setValueAtTime(220, now); o.frequency.exponentialRampToValueAtTime(480, now + 0.12);
      g.gain.setValueAtTime(0.08, now); g.gain.exponentialRampToValueAtTime(0.001, now + 0.13);
      o.start(now); o.stop(now + 0.14);
    } else if (kind === "win") {
      [523, 659, 784, 1046].forEach(function (f, i) {
        const o2 = ac.createOscillator(), g2 = ac.createGain();
        o2.type = "triangle"; o2.frequency.value = f;
        o2.connect(g2); g2.connect(ac.destination);
        g2.gain.setValueAtTime(0.09, now + i * 0.09); g2.gain.exponentialRampToValueAtTime(0.001, now + i * 0.09 + 0.2);
        o2.start(now + i * 0.09); o2.stop(now + i * 0.09 + 0.21);
      });
    } else {
      o.type = "square"; o.frequency.setValueAtTime(150, now); o.frequency.exponentialRampToValueAtTime(55, now + 0.15);
      g.gain.setValueAtTime(0.08, now); g.gain.exponentialRampToValueAtTime(0.001, now + 0.16);
      o.start(now); o.stop(now + 0.17);
    }
  }

  let toastTimer = null;
  function showToast(txt) {
    const el = document.getElementById("toastMsg");
    el.textContent = txt; el.style.display = "block";
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.style.display = "none"; }, 2000);
  }

  // ═══════════════════════════════════════════════════════════════════════════
  // 3D Procedural Mesh Primitives & Compound Model Builders
  // Normalized horizontally [-0.5, 0.5], vertically [0, 1] resting flat on y=0
  // ═══════════════════════════════════════════════════════════════════════════
  function addBox(out, cx, y0, cz, sx, sy, sz, col) {
    const hx = sx * 0.5, hz = sz * 0.5, y1 = y0 + sy;
    const v = [
      [cx - hx, y0, cz - hz], [cx + hx, y0, cz - hz], [cx + hx, y1, cz - hz], [cx - hx, y1, cz - hz],
      [cx - hx, y0, cz + hz], [cx + hx, y0, cz + hz], [cx + hx, y1, cz + hz], [cx - hx, y1, cz + hz]
    ];
    const quads = [
      [3, 2, 6, 7], // top
      [0, 1, 5, 4], // bottom
      [4, 5, 6, 7], // front
      [1, 0, 3, 2], // back
      [5, 1, 2, 6], // right
      [0, 4, 7, 3]  // left
    ];
    quads.forEach(function (q) {
      out.push({ pts: [v[q[0]], v[q[1]], v[q[2]], v[q[3]]], col: col });
    });
  }

  function addPrism(out, cx, y0, cz, rx, sy, rz, sides, taperTop, col) {
    const y1 = y0 + sy;
    const bot = [], top = [];
    for (let i = 0; i < sides; i++) {
      const a = (i / sides) * Math.PI * 2;
      bot.push([cx + Math.cos(a) * rx, y0, cz + Math.sin(a) * rz]);
      top.push([cx + Math.cos(a) * rx * taperTop, y1, cz + Math.sin(a) * rz * taperTop]);
    }
    for (let i = 0; i < sides; i++) {
      const n = (i + 1) % sides;
      if (taperTop > 0.02) {
        out.push({ pts: [bot[i], bot[n], top[n], top[i]], col: col });
      } else {
        out.push({ pts: [bot[i], bot[n], [cx, y1, cz]], col: col });
      }
    }
    if (taperTop > 0.05) out.push({ pts: top.slice(), col: col });
    out.push({ pts: bot.slice().reverse(), col: col });
  }

  function addSphere(out, cx, y0, cz, r, col) {
    const cy = y0 + r;
    const rings = 5, segs = 8;
    for (let ir = 0; ir < rings; ir++) {
      const phi0 = (ir / rings) * Math.PI - Math.PI / 2;
      const phi1 = ((ir + 1) / rings) * Math.PI - Math.PI / 2;
      for (let is = 0; is < segs; is++) {
        const th0 = (is / segs) * Math.PI * 2;
        const th1 = ((is + 1) / segs) * Math.PI * 2;
        const p00 = [cx + r * Math.cos(phi0) * Math.cos(th0), cy + r * Math.sin(phi0), cz + r * Math.cos(phi0) * Math.sin(th0)];
        const p10 = [cx + r * Math.cos(phi0) * Math.cos(th1), cy + r * Math.sin(phi0), cz + r * Math.cos(phi0) * Math.sin(th1)];
        const p11 = [cx + r * Math.cos(phi1) * Math.cos(th1), cy + r * Math.sin(phi1), cz + r * Math.cos(phi1) * Math.sin(th1)];
        const p01 = [cx + r * Math.cos(phi1) * Math.cos(th0), cy + r * Math.sin(phi1), cz + r * Math.cos(phi1) * Math.sin(th0)];
        out.push({ pts: [p00, p10, p11, p01], col: col });
      }
    }
  }

  function addTorus(out, cx, cy, cz, majorR, minorR, col) {
    const segs = 10, sides = 5;
    for (let i = 0; i < segs; i++) {
      const u0 = (i / segs) * Math.PI * 2;
      const u1 = ((i + 1) / segs) * Math.PI * 2;
      for (let j = 0; j < sides; j++) {
        const v0 = (j / sides) * Math.PI * 2;
        const v1 = ((j + 1) / sides) * Math.PI * 2;
        function pt(u, v) {
          const rr = majorR + minorR * Math.cos(v);
          return [cx + rr * Math.cos(u), cy + minorR * Math.sin(v), cz + rr * Math.sin(u)];
        }
        out.push({ pts: [pt(u0, v0), pt(u1, v0), pt(u1, v1), pt(u0, v1)], col: col });
      }
    }
  }

  const MESH_BUILDERS = {
    box: function (c, a) { const f = []; addBox(f, 0, 0, 0, 1, 1, 1, c); return f; },
    sphere: function (c, a) { const f = []; addSphere(f, 0, 0, 0, 0.5, c); return f; },
    cylinder: function (c, a) { const f = []; addPrism(f, 0, 0, 0, 0.48, 1.0, 0.48, 10, 1.0, c); return f; },
    cone: function (c, a) { const f = []; addPrism(f, 0, 0, 0, 0.5, 1.0, 0.5, 10, 0.0, c); return f; },
    pyramid: function (c, a) { const f = []; addPrism(f, 0, 0, 0, 0.62, 1.0, 0.62, 4, 0.0, c); return f; },
    torus: function (c, a) { const f = []; addTorus(f, 0, 0.5, 0, 0.36, 0.14, c); return f; },
    character_mech: function (c, a) {
      const f = [];
      addBox(f, -0.20, 0.0, 0, 0.24, 0.34, 0.30, "#0b1528"); // left leg
      addBox(f, 0.20, 0.0, 0, 0.24, 0.34, 0.30, "#0b1528");  // right leg
      addBox(f, 0.0, 0.34, 0, 0.72, 0.38, 0.48, c);          // torso armor
      addBox(f, 0.0, 0.40, -0.28, 0.46, 0.24, 0.18, "#fb8c6c"); // jetpack
      addBox(f, 0.0, 0.72, 0.02, 0.48, 0.28, 0.44, a || "#93c5fd"); // head
      addBox(f, 0.0, 0.80, 0.24, 0.38, 0.10, 0.06, "#0b1528"); // visor
      return f;
    },
    car: function (c, a) {
      const f = [];
      addBox(f, 0, 0.18, 0, 0.92, 0.38, 1.0, c);           // chassis
      addBox(f, 0, 0.56, -0.06, 0.74, 0.32, 0.52, a || "#0b1528"); // cabin
      addBox(f, -0.44, 0, 0.32, 0.18, 0.30, 0.28, "#0f172a"); // wheels
      addBox(f, 0.44, 0, 0.32, 0.18, 0.30, 0.28, "#0f172a");
      addBox(f, -0.44, 0, -0.32, 0.18, 0.30, 0.28, "#0f172a");
      addBox(f, 0.44, 0, -0.32, 0.18, 0.30, 0.28, "#0f172a");
      addBox(f, -0.28, 0.30, 0.51, 0.20, 0.10, 0.04, "#fef08a"); // headlights
      addBox(f, 0.28, 0.30, 0.51, 0.20, 0.10, 0.04, "#fef08a");
      return f;
    },
    drone: function (c, a) {
      const f = [];
      addBox(f, 0, 0.25, 0, 0.65, 0.50, 0.65, c);
      addBox(f, -0.44, 0.42, 0, 0.26, 0.18, 0.40, "#0b1528");
      addBox(f, 0.44, 0.42, 0, 0.26, 0.18, 0.40, "#0b1528");
      addBox(f, 0, 0.44, 0.34, 0.28, 0.18, 0.08, "#fef08a");
      return f;
    },
    tree: function (c, a) {
      const f = [];
      addPrism(f, 0, 0, 0, 0.14, 0.34, 0.14, 6, 0.9, "#78350f");
      addPrism(f, 0, 0.28, 0, 0.50, 0.44, 0.50, 7, 0.0, c);
      addPrism(f, 0, 0.56, 0, 0.36, 0.44, 0.36, 7, 0.0, a || "#22c55e");
      return f;
    },
    tower: function (c, a) {
      const f = [];
      addBox(f, 0, 0, 0, 0.92, 0.20, 0.92, "#334155");
      addPrism(f, 0, 0.20, 0, 0.34, 0.52, 0.34, 8, 0.85, c);
      addBox(f, 0, 0.72, 0, 0.58, 0.24, 0.58, a || "#2563eb");
      addBox(f, 0, 0.80, 0.44, 0.16, 0.12, 0.46, "#fb8c6c");
      return f;
    },
    portal_3d: function (c, a) {
      const f = [];
      addBox(f, -0.38, 0, 0, 0.20, 1.0, 0.75, "#0b1528");
      addBox(f, 0.38, 0, 0, 0.20, 1.0, 0.75, "#0b1528");
      addBox(f, 0, 0.84, 0, 0.96, 0.16, 0.82, "#2563eb");
      addTorus(f, 0, 0.46, 0, 0.24, 0.07, c);
      return f;
    }
  };

  function shadeHex(hex, factor) {
    let h = String(hex || "#2563eb").replace("#", "");
    if (h.length === 3) h = h[0] + h[0] + h[1] + h[1] + h[2] + h[2];
    const r = Math.min(255, Math.max(0, Math.round(parseInt(h.slice(0, 2), 16) * factor)));
    const g = Math.min(255, Math.max(0, Math.round(parseInt(h.slice(2, 4), 16) * factor)));
    const b = Math.min(255, Math.max(0, Math.round(parseInt(h.slice(4, 6), 16) * factor)));
    return "rgb(" + r + "," + g + "," + b + ")";
  }

  function getObjFaces(o) {
    const mr = o.components.MeshRenderer || {};
    const customName = mr.custom_obj_asset;
    if (customName) {
      const asset = (project.assets || []).find(function (a) { return a.name === customName && a.mesh_data && a.mesh_data.faces && a.mesh_data.faces.length; });
      if (asset) {
        const md = asset.mesh_data;
        const col = mr.color || "#2563eb";
        return md.faces.map(function (tri) {
          return {
            pts: tri.map(function (vi) {
              const v = md.vertices[vi];
              return [v[0], v[1] + 0.5, v[2]];
            }),
            col: col
          };
        });
      }
    }
    const modelName = mr.model || (o.tag === "Player" ? "character_mech" : o.tag === "Enemy" ? "drone" : o.tag === "Goal" ? "portal_3d" : "box");
    const builder = MESH_BUILDERS[modelName] || MESH_BUILDERS.box;
    return builder(mr.color || "#2563eb", mr.accent_color || mr.top_color || "#93c5fd");
  }

  // Camera Projection Matrix
  function buildCam(cw, ch) {
    if (mode === "PLAY" && rt) {
      const cc = rt.player && rt.player.components.CharacterController;
      if (cc && cc.mode === "3d_first_person" && rt.player) {
        const pt = rt.player.components.Transform;
        const yaw = rt.cam.yaw;
        return {
          cx: pt.x, cy: pt.y + pt.h * 0.85, cz: pt.z,
          yaw: yaw, pitch: rt.cam.pitch,
          fov: cw * 0.78, cw: cw, ch: ch
        };
      }
      if (cc && cc.mode === "3d_tower_defense") {
        return {
          cx: rt.cam.tx - Math.sin(rt.cam.yaw) * 760,
          cy: 560,
          cz: rt.cam.tz - Math.cos(rt.cam.yaw) * 760,
          yaw: rt.cam.yaw, pitch: 0.62,
          fov: cw * 0.82, cw: cw, ch: ch
        };
      }
      const dist = (cc && cc.mode === "3d_vehicle") ? 360 : 340;
      const yaw = rt.cam.yaw;
      const pitch = 0.34;
      return {
        cx: rt.cam.tx - Math.sin(yaw) * Math.cos(pitch) * dist,
        cy: rt.cam.ty + Math.sin(pitch) * dist + 70,
        cz: rt.cam.tz - Math.cos(yaw) * Math.cos(pitch) * dist,
        yaw: yaw, pitch: pitch,
        fov: cw * 0.80, cw: cw, ch: ch
      };
    }
    return {
      cx: edCam.tx - Math.sin(edCam.yaw) * Math.cos(edCam.pitch) * edCam.dist,
      cy: edCam.ty + Math.sin(edCam.pitch) * edCam.dist,
      cz: edCam.tz - Math.cos(edCam.yaw) * Math.cos(edCam.pitch) * edCam.dist,
      yaw: edCam.yaw, pitch: edCam.pitch,
      fov: cw * 0.80, cw: cw, ch: ch
    };
  }

  function project3D(wx, wy, wz, cam) {
    const dx = wx - cam.cx, dy = wy - cam.cy, dz = wz - cam.cz;
    const cy = Math.cos(cam.yaw), sy = Math.sin(cam.yaw);
    const cp = Math.cos(cam.pitch), sp = Math.sin(cam.pitch);
    const rx = dx * cy - dz * sy;
    const rz = dx * sy + dz * cy;
    const ry = dy * cp + rz * sp;
    const fz = -dy * sp + rz * cp;
    if (fz < 12) return null;
    return {
      x: cam.cw * 0.5 + (rx / fz) * cam.fov,
      y: cam.ch * 0.5 - (ry / fz) * cam.fov,
      z: fz
    };
  }

  // Runtime Simulation State
  let rt = null;
  const keys = {}, justPressed = {};
  window.addEventListener("keydown", function (e) {
    if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"].includes(e.code) && document.activeElement === canvas) {
      e.preventDefault();
    }
    if (!keys[e.code]) justPressed[e.code] = true;
    keys[e.code] = true;
    if ((e.key === "Escape" || e.key === "p") && (mode === "PLAY" || mode === "PAUSE")) {
      mode = mode === "PLAY" ? "PAUSE" : "PLAY";
      showToast(mode === "PAUSE" ? "Paused" : "Resumed");
    }
  });
  window.addEventListener("keyup", function (e) { keys[e.code] = false; });

  document.querySelectorAll(".pad-btn").forEach(function (btn) {
    const k = btn.getAttribute("data-key");
    const dn = function (ev) { ev.preventDefault(); if (!keys[k]) justPressed[k] = true; keys[k] = true; };
    const up = function () { keys[k] = false; };
    btn.addEventListener("mousedown", dn); btn.addEventListener("mouseup", up); btn.addEventListener("mouseleave", up);
    btn.addEventListener("touchstart", dn); btn.addEventListener("touchend", up);
  });

  function aabb3D(at, bt) {
    return (
      Math.abs(at.x - bt.x) * 2 < (at.w + bt.w) &&
      Math.abs(at.z - bt.z) * 2 < (at.d + bt.d) &&
      at.y < bt.y + bt.h &&
      at.y + at.h > bt.y
    );
  }

  function spawnParticles3D(x, y, z, col, count) {
    if (!rt) return;
    for (let i = 0; i < count; i++) {
      const a = Math.random() * Math.PI * 2;
      const sp = 50 + Math.random() * 140;
      rt.particles.push({
        x: x, y: y, z: z,
        vx: Math.cos(a) * sp, vy: 60 + Math.random() * 140, vz: Math.sin(a) * sp,
        life: 0.5 + Math.random() * 0.4, maxLife: 0.9, col: col || "#fb8c6c"
      });
    }
  }

  function initRuntime3D(keepScore) {
    const sc = getScene();
    const prevScore = keepScore && rt ? rt.score : 0;
    const prevLives = keepScore && rt ? rt.lives : Number((sc.rules && sc.rules.starting_lives) || 3);
    const objs = JSON.parse(JSON.stringify(sc.objects || [])).map(function (o) {
      const tr = o.components.Transform;
      return Object.assign({}, o, {
        vx: 0, vy: 0, vz: 0, onGround: false, jumpsLeft: 2,
        invuln: 0, shootCd: 0, spawnTimer: 0, wpIndex: 1, wpDir: 1,
        spawnX: tr.x, spawnY: tr.y, spawnZ: tr.z || 0,
        alive: o.active !== false
      });
    });
    const player = objs.find(function (o) { return o.tag === "Player"; });
    const cc = player && player.components.CharacterController;
    const startHp = Number((sc.rules && sc.rules.starting_health) || 5);
    if (player && player.components.Health) {
      player.components.Health.maximum = startHp;
      player.components.Health.current = startHp;
    }

    rt = {
      time: 0, score: prevScore, lives: prevLives, speedKmh: 0,
      timerLeft: Number((sc.rules && sc.rules.time_limit) || 90),
      objects: objs, player: player,
      checkpoint: player ? { x: player.spawnX, y: player.spawnY, z: player.spawnZ } : { x: 0, y: 40, z: 0 },
      cam: { tx: player ? player.spawnX : 0, ty: player ? player.spawnY : 40, tz: player ? player.spawnZ : 0, yaw: 0.0, pitch: 0.08 },
      projectiles: [], particles: [],
      initialCoins: objs.filter(function (o) { return o.tag === "Collectible"; }).length,
      initialEnemies: objs.filter(function (o) { return o.tag === "Enemy"; }).length,
      fps: 60, triCount: 0
    };
    if (cc && cc.mode === "3d_tower_defense") {
      rt.score = Math.max(60, rt.score); // starting build gold
      rt.cam.yaw = 0.55;
      rt.cam.tx = 0; rt.cam.ty = 0; rt.cam.tz = 0;
    }
    crosshair.style.display = (cc && cc.mode === "3d_first_person") ? "block" : "none";
  }

  function end3D(win, msg) {
    mode = win ? "WIN" : "LOSE";
    crosshair.style.display = "none";
    playSfx(win ? "win" : "hit");
    document.getElementById("modalTitle").textContent = win ? "3D VICTORY!" : "GAME OVER";
    document.getElementById("modalDesc").textContent = msg;
    const acts = document.getElementById("modalActions");
    acts.innerHTML = "";
    const b1 = document.createElement("button");
    b1.className = "btn play"; b1.textContent = "Play Again";
    b1.onclick = function () { modal.classList.remove("show"); mode = "PLAY"; initRuntime3D(false); };
    acts.appendChild(b1);
    if (!IS_STANDALONE) {
      const b2 = document.createElement("button");
      b2.className = "btn"; b2.textContent = "Back to 3D Editor";
      b2.onclick = function () { modal.classList.remove("show"); mode = "EDIT"; };
      acts.appendChild(b2);
    }
    modal.classList.add("show");
  }

  function damagePlayer3D(amt) {
    const p = rt && rt.player;
    if (!p || !p.alive || p.invuln > 0) return;
    const hp = p.components.Health;
    if (!hp) return;
    hp.current = Math.max(0, hp.current - amt);
    p.invuln = 0.8;
    p.vy = 220;
    playSfx("hit");
    spawnParticles3D(p.components.Transform.x, p.components.Transform.y + 20, p.components.Transform.z, "#ef4444", 10);
    if (hp.current <= 0) {
      rt.lives--;
      if (rt.lives <= 0) {
        end3D(false, "Out of lives! Final Score: " + rt.score);
      } else {
        hp.current = hp.maximum;
        p.components.Transform.x = rt.checkpoint.x;
        p.components.Transform.y = rt.checkpoint.y + 10;
        p.components.Transform.z = rt.checkpoint.z;
        p.vx = 0; p.vy = 0; p.vz = 0;
        showToast("Respawned at Checkpoint (" + rt.lives + " lives left)");
      }
    }
  }

  function step3D(dt) {
    if (!rt) return;
    const sc = getScene();
    rt.time += dt;
    rt.timerLeft = Math.max(0, rt.timerLeft - dt);
    if (rt.timerLeft <= 0) {
      if (sc.rules && sc.rules.win_condition === "survive_timer") {
        end3D(true, "Survived All Waves! Score: " + rt.score);
        return;
      } else if (sc.rules && sc.rules.lose_condition === "timer_expired") {
        end3D(false, "Time ran out!");
        return;
      }
    }

    const p = rt.player;
    if (p && p.alive && p.components.CharacterController) {
      const cc = p.components.CharacterController;
      const pt = p.components.Transform;
      if (p.invuln > 0) p.invuln = Math.max(0, p.invuln - dt);
      if (p.shootCd > 0) p.shootCd = Math.max(0, p.shootCd - dt);

      // Orbit / look yaw controls
      if (keys.KeyQ) rt.cam.yaw -= 2.2 * dt;
      if (keys.KeyE) rt.cam.yaw += 2.2 * dt;

      const fwd = (keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0);
      const strafe = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0);
      const boost = (keys.ShiftLeft || keys.ShiftRight) ? Number(cc.boost_mult || 1.55) : 1.0;
      const spd = Number(cc.speed || 240) * boost;

      if (cc.mode === "3d_vehicle") {
        const turn = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0);
        const curRot = Number(pt.rot_y || 0);
        const turnSpd = Number(cc.turn_speed || 150) * (Math.PI / 180);
        const ny = curRot + turn * turnSpd * dt * (fwd >= 0 ? 1 : -1);
        pt.rot_y = ny;
        rt.cam.yaw += (ny - rt.cam.yaw) * 0.08;
        const targetSpd = fwd * spd;
        p.vx += (Math.sin(ny) * targetSpd - p.vx) * 5.0 * dt;
        p.vz += (Math.cos(ny) * targetSpd - p.vz) * 5.0 * dt;
        rt.speedKmh = Math.round(Math.hypot(p.vx, p.vz) * 0.35);
        if (boost > 1.1 && fwd > 0 && Math.random() < 0.45) {
          spawnParticles3D(pt.x - Math.sin(ny) * 35, pt.y + 10, pt.z - Math.cos(ny) * 35, "#fb8c6c", 1);
        }
      } else {
        const lookYaw = cc.mode === "3d_first_person" ? rt.cam.yaw : rt.cam.yaw;
        const fx = Math.sin(lookYaw), fz = Math.cos(lookYaw);
        const rx = Math.cos(lookYaw), rz = -Math.sin(lookYaw);
        let mx = fx * fwd + rx * strafe;
        let mz = fz * fwd + rz * strafe;
        const len = Math.hypot(mx, mz);
        if (len > 0.01) {
          p.vx = (mx / len) * spd;
          p.vz = (mz / len) * spd;
          if (cc.mode !== "3d_first_person") pt.rot_y = Math.atan2(mx, mz);
          else pt.rot_y = rt.cam.yaw;
        } else {
          p.vx *= 0.72; p.vz *= 0.72;
        }
      }

      // Gravity + Jump
      const grav = Number(cc.gravity || sc.gravity || 980);
      p.vy -= grav * dt;
      if (justPressed.Space && (p.onGround || (cc.double_jump && p.jumpsLeft > 0))) {
        p.vy = Number(cc.jump_force || 480);
        if (!p.onGround) p.jumpsLeft--; else p.jumpsLeft = cc.double_jump ? 1 : 0;
        p.onGround = false;
        playSfx("jump");
        spawnParticles3D(pt.x, pt.y, pt.z, "#93c5fd", 6);
      }

      // 3D Shoot
      if ((justPressed.KeyF) && cc.can_shoot && p.shootCd <= 0) {
        p.shootCd = 0.22;
        const syaw = cc.mode === "3d_first_person" ? rt.cam.yaw : (pt.rot_y || 0);
        rt.projectiles.push({
          x: pt.x + Math.sin(syaw) * 26, y: pt.y + pt.h * 0.6, z: pt.z + Math.cos(syaw) * 26,
          vx: Math.sin(syaw) * 650, vy: 0, vz: Math.cos(syaw) * 650,
          friendly: true, damage: 1, life: 1.8, col: "#2563eb"
        });
        playSfx("shoot");
      }

      // Solid 3D AABB physics (X, Z, then Y)
      const solids = rt.objects.filter(function (o) {
        return o.alive && o.id !== p.id && o.components.Collider && !o.components.Collider.is_trigger && o.tag !== "Enemy";
      });

      pt.x += p.vx * dt;
      solids.forEach(function (s) {
        const st = s.components.Transform;
        if (aabb3D(pt, st)) {
          if (p.vx > 0) pt.x = st.x - st.w * 0.5 - pt.w * 0.5 - 0.1;
          else if (p.vx < 0) pt.x = st.x + st.w * 0.5 + pt.w * 0.5 + 0.1;
          p.vx = 0;
        }
      });

      pt.z += p.vz * dt;
      solids.forEach(function (s) {
        const st = s.components.Transform;
        if (aabb3D(pt, st)) {
          if (p.vz > 0) pt.z = st.z - st.d * 0.5 - pt.d * 0.5 - 0.1;
          else if (p.vz < 0) pt.z = st.z + st.d * 0.5 + pt.d * 0.5 + 0.1;
          p.vz = 0;
        }
      });

      pt.y += p.vy * dt;
      p.onGround = false;
      if (pt.y <= 0) {
        pt.y = 0; p.vy = 0; p.onGround = true; p.jumpsLeft = 2;
      }
      solids.forEach(function (s) {
        const st = s.components.Transform;
        if (aabb3D(pt, st)) {
          if (p.vy <= 0) {
            pt.y = st.y + st.h; p.vy = 0; p.onGround = true; p.jumpsLeft = 2;
          } else {
            pt.y = st.y - pt.h; p.vy = 0;
          }
        }
      });

      // Keep inside arena bounds if walls aren't reached
      if (pt.y < -220) damagePlayer3D(5);
      if (cc.mode !== "3d_tower_defense") {
        rt.cam.tx += (pt.x - rt.cam.tx) * 0.16;
        rt.cam.ty += (pt.y - rt.cam.ty) * 0.16;
        rt.cam.tz += (pt.z - rt.cam.tz) * 0.16;
      }
    }

    // Entities AI, Defense Towers, Spawners, Spinners
    rt.objects.forEach(function (o) {
      if (!o.alive) return;
      const tr = o.components.Transform;
      if (o.components.Animator && Number(o.components.Animator.spin_speed || 0) !== 0) {
        tr.rot_y = (Number(tr.rot_y || 0) + (Number(o.components.Animator.spin_speed) * Math.PI / 180) * dt);
      }
      if (o.shootCd > 0) o.shootCd = Math.max(0, o.shootCd - dt);

      // Spawner
      if (o.components.Spawner) {
        o.spawnTimer += dt;
        const aliveE = rt.objects.filter(function (x) { return x.alive && x.tag === "Enemy"; }).length;
        if (o.spawnTimer >= Number(o.components.Spawner.interval || 4.0) && aliveE < Number(o.components.Spawner.max_count || 6)) {
          o.spawnTimer = 0;
          rt.objects.push({
            id: "sp_" + Math.random().toString(36).slice(2, 7),
            name: "Wave Drone", tag: "Enemy", layer: "Gameplay", active: true, visible: true, alive: true,
            vx: 0, vy: 0, vz: 0, invuln: 0, shootCd: 0, wpIndex: 1, wpDir: 1,
            spawnX: tr.x, spawnY: tr.y, spawnZ: tr.z || 0,
            components: {
              Transform: { x: tr.x, y: tr.y, z: tr.z || 0, w: 40, h: 40, d: 40, rot_y: 0 },
              MeshRenderer: { model: "drone", color: "#dc2626", accent_color: "#fca5a5" },
              Collider: { shape: "box", is_trigger: false },
              EnemyController: { ai_mode: "chase", patrol_speed: 85, chase_range: 1200, attack_damage: 1 },
              Health: { current: 3, maximum: 3, destroy_on_zero: true }
            }
          });
          spawnParticles3D(tr.x, tr.y + 20, tr.z || 0, "#8b5cf6", 8);
        }
      }

      // Friendly Defense Tower (tag === 'Door' or obj_type === 'tower_3d')
      if (o.components.EnemyController && o.components.EnemyController.ai_mode === "turret" && o.tag !== "Enemy") {
        const enemies = rt.objects.filter(function (e) { return e.alive && e.tag === "Enemy"; });
        let nearest = null, bestD = Number(o.components.EnemyController.chase_range || 440);
        enemies.forEach(function (e) {
          const et = e.components.Transform;
          const d = Math.hypot(et.x - tr.x, (et.z || 0) - (tr.z || 0));
          if (d < bestD) { bestD = d; nearest = e; }
        });
        if (nearest) {
          const nt = nearest.components.Transform;
          tr.rot_y = Math.atan2(nt.x - tr.x, (nt.z || 0) - (tr.z || 0));
          if (o.shootCd <= 0) {
            o.shootCd = Number(o.components.EnemyController.shoot_interval || 1.1);
            const dx = nt.x - tr.x, dy = (nt.y + 18) - (tr.y + 68), dz = (nt.z || 0) - (tr.z || 0);
            const d = Math.max(1, Math.hypot(dx, dy, dz));
            rt.projectiles.push({
              x: tr.x, y: tr.y + 68, z: tr.z || 0,
              vx: (dx / d) * 620, vy: (dy / d) * 620, vz: (dz / d) * 620,
              friendly: true, damage: 1, life: 1.5, col: "#fb8c6c"
            });
            playSfx("shoot");
          }
        }
      }

      // Hostile Enemies
      if (o.tag === "Enemy" && o.components.EnemyController) {
        const ec = o.components.EnemyController;
        const spd = Number(ec.patrol_speed || 95);
        const goalObj = rt.objects.find(function (g) { return g.alive && g.tag === "Goal"; });
        const targetObj = (p && p.components.CharacterController && p.components.CharacterController.mode === "3d_tower_defense" && goalObj) ? goalObj : p;
        if (targetObj) {
          const tt = targetObj.components.Transform;
          const dx = tt.x - tr.x, dz = (tt.z || 0) - (tr.z || 0);
          const dist = Math.hypot(dx, dz);
          if ((ec.ai_mode === "chase" || ec.ai_mode === "boss") && dist <= Number(ec.chase_range || 380)) {
            tr.x += (dx / Math.max(1, dist)) * spd * dt;
            tr.z = (tr.z || 0) + (dz / Math.max(1, dist)) * spd * dt;
            tr.rot_y = Math.atan2(dx, dz);
          } else if (ec.ai_mode === "patrol") {
            tr.x += o.wpDir * spd * dt;
            if (Math.abs(tr.x - o.spawnX) >= Number(ec.patrol_range || 150)) o.wpDir *= -1;
            tr.rot_y = o.wpDir > 0 ? Math.PI / 2 : -Math.PI / 2;
          }
          if (Number(ec.shoot_interval || 0) > 0 && dist <= Number(ec.chase_range || 380) && o.shootCd <= 0) {
            o.shootCd = Number(ec.shoot_interval);
            rt.projectiles.push({
              x: tr.x, y: tr.y + 22, z: tr.z || 0,
              vx: (dx / Math.max(1, dist)) * 320, vy: 0, vz: (dz / Math.max(1, dist)) * 320,
              friendly: false, damage: 1, life: 2.2, col: "#ef4444"
            });
          }
        }
      }
    });

    // 3D Projectiles
    for (let i = rt.projectiles.length - 1; i >= 0; i--) {
      const pr = rt.projectiles[i];
      pr.x += pr.vx * dt; pr.y += pr.vy * dt; pr.z += pr.vz * dt;
      pr.life -= dt;
      let rem = pr.life <= 0;
      const prBox = { x: pr.x, y: pr.y - 6, z: pr.z, w: 14, h: 14, d: 14 };
      for (let j = 0; j < rt.objects.length && !rem; j++) {
        const o = rt.objects[j];
        if (!o.alive) continue;
        if (!aabb3D(prBox, o.components.Transform)) continue;
        if (o.tag === "Ground") { rem = true; }
        else if (pr.friendly && o.tag === "Enemy" && o.components.Health) {
          rem = true;
          o.components.Health.current -= pr.damage;
          spawnParticles3D(pr.x, pr.y, pr.z, "#fb8c6c", 8);
          if (o.components.Health.current <= 0) {
            o.alive = false;
            rt.score += 25;
            playSfx("hit");
          }
        } else if (!pr.friendly && o.tag === "Player") {
          rem = true;
          damagePlayer3D(pr.damage);
        }
      }
      if (rem) rt.projectiles.splice(i, 1);
    }

    // Player Triggers & Pickups
    if (p && p.alive) {
      const pt = p.components.Transform;
      rt.objects.forEach(function (o) {
        if (!o.alive || o.id === p.id) return;
        const ot = o.components.Transform;
        if (!aabb3D(pt, ot)) return;

        if (o.tag === "Collectible" && o.components.Collectible) {
          o.alive = false;
          rt.score += Number(o.components.Collectible.score_value || 10);
          if (Number(o.components.Collectible.heal_value || 0) > 0 && p.components.Health) {
            p.components.Health.current = Math.min(p.components.Health.maximum, p.components.Health.current + Number(o.components.Collectible.heal_value));
          }
          playSfx("coin");
          spawnParticles3D(ot.x, ot.y + 20, ot.z || 0, "#f59e0b", 10);
        } else if (o.tag === "Enemy") {
          if (p.components.CharacterController && p.components.CharacterController.mode === "3d_tower_defense") return;
          damagePlayer3D(1);
        } else if (o.tag === "Checkpoint" && o.components.SavePoint) {
          if (!o.components.SavePoint.activated) {
            o.components.SavePoint.activated = true;
            rt.checkpoint = { x: ot.x, y: ot.y + 10, z: ot.z || 0 };
            playSfx("coin");
            showToast("3D Checkpoint Activated!");
          }
        } else if (o.components.TriggerZone) {
          const tz = o.components.TriggerZone;
          if (tz.event_action === "win_game" || o.tag === "Goal") {
            end3D(true, "Completed " + sc.name + " with Score " + rt.score + "!");
          } else if (tz.event_action === "build_tower" && !o._built) {
            if (rt.score >= 30) {
              o._built = true;
              rt.score -= 30;
              rt.objects.push({
                id: "tw_" + Math.random().toString(36).slice(2, 7),
                name: "Auto Tower", tag: "Door", layer: "Gameplay", active: true, visible: true, alive: true,
                shootCd: 0,
                components: {
                  Transform: { x: ot.x, y: ot.y + 14, z: ot.z || 0, w: 48, h: 88, d: 48, rot_y: 0 },
                  MeshRenderer: { model: "tower", color: "#0b1528", accent_color: "#2563eb" },
                  Collider: { shape: "box", is_trigger: false },
                  EnemyController: { ai_mode: "turret", chase_range: 440, shoot_interval: 1.0, attack_damage: 1 }
                }
              });
              playSfx("coin");
              showToast("Constructed 3D Defense Tower!");
            }
          }
        }
      });
    }

    // Tower Defense win/lose checks
    if (sc.rules && sc.rules.win_condition === "eliminate_all" && rt.initialEnemies > 0) {
      const left = rt.objects.filter(function (o) { return o.alive && o.tag === "Enemy"; }).length;
      if (left === 0) end3D(true, "All 3D Hostiles Eliminated! Score: " + rt.score);
    }

    // Particles
    for (let i = rt.particles.length - 1; i >= 0; i--) {
      const pt = rt.particles[i];
      pt.x += pt.vx * dt; pt.y += pt.vy * dt; pt.z += pt.vz * dt;
      pt.vy -= 260 * dt;
      pt.life -= dt;
      if (pt.life <= 0) rt.particles.splice(i, 1);
    }

    for (const k in justPressed) delete justPressed[k];
  }

  // Render 3D World Frame
  let screenHitList = [];
  function draw3D() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const cw = wrap.clientWidth, ch = wrap.clientHeight;
    if (canvas.width !== Math.floor(cw * dpr) || canvas.height !== Math.floor(ch * dpr)) {
      canvas.width = Math.max(1, Math.floor(cw * dpr));
      canvas.height = Math.max(1, Math.floor(ch * dpr));
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const sc = getScene();
    const grad = ctx.createLinearGradient(0, 0, 0, ch);
    grad.addColorStop(0, sc.bg_top || "#eef4ff");
    grad.addColorStop(0.65, sc.bg_bottom || "#dbeafe");
    grad.addColorStop(1, "#cbd5e1");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, cw, ch);

    const cam = buildCam(cw, ch);
    const isPlaying = (mode === "PLAY" || mode === "PAUSE" || mode === "WIN" || mode === "LOSE");

    // 3D Ground Grid Plane at Y = 0
    ctx.strokeStyle = "rgba(37, 99, 235, 0.16)";
    ctx.lineWidth = 1;
    const gHalf = 720, gStep = 120;
    for (let g = -gHalf; g <= gHalf; g += gStep) {
      const p1 = project3D(g, 0, -gHalf, cam), p2 = project3D(g, 0, gHalf, cam);
      if (p1 && p2) { ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke(); }
      const q1 = project3D(-gHalf, 0, g, cam), q2 = project3D(gHalf, 0, g, cam);
      if (q1 && q2) { ctx.beginPath(); ctx.moveTo(q1.x, q1.y); ctx.lineTo(q2.x, q2.y); ctx.stroke(); }
    }

    // Gather all 3D polygons from active scene objects
    const rawList = (isPlaying && rt ? rt.objects : (sc.objects || []));
    const polyQueue = [];
    screenHitList = [];
    const sun = { x: 0.45, y: 0.80, z: 0.38 };
    const nowSec = performance.now() * 0.001;

    rawList.forEach(function (o) {
      if ((isPlaying && !o.alive) || o.visible === false) return;
      if (isPlaying && o.invuln > 0 && Math.floor(nowSec * 16) % 2 === 0) return;
      const tr = o.components.Transform;
      const sx = Number(tr.w || 60), sy = Number(tr.h || 60), sz = Number(tr.d || tr.w || 60);
      const bob = (o.components.Collectible && o.components.Collectible.float_bob) ? Math.sin(nowSec * 3.5 + tr.x * 0.03) * 6 : 0;
      const ry = Number(tr.rot_y || 0);
      const cr = Math.cos(ry), sr = Math.sin(ry);
      const wzBase = tr.z || 0;
      const wyBase = (tr.y || 0) + bob;

      // Ground shadow disc
      const shP = project3D(tr.x, 0.5, wzBase, cam);
      if (shP) {
        const shRad = Math.max(4, (Math.max(sx, sz) * 0.45 / shP.z) * cam.fov);
        ctx.fillStyle = "rgba(15, 23, 42, 0.14)";
        ctx.beginPath();
        ctx.ellipse(shP.x, shP.y, shRad, shRad * 0.42, 0, 0, Math.PI * 2);
        ctx.fill();
      }

      // Skip rendering self-mesh in First Person view
      if (isPlaying && o.tag === "Player" && o.components.CharacterController && o.components.CharacterController.mode === "3d_first_person") {
        return;
      }

      const faces = getObjFaces(o);
      let minX = 1e9, maxX = -1e9, minY = 1e9, maxY = -1e9, avgObjZ = 0, projVertsCount = 0;

      faces.forEach(function (face) {
        const worldPts = face.pts.map(function (lv) {
          const lx = lv[0] * sx, ly = lv[1] * sy, lz = lv[2] * sz;
          return [
            tr.x + lx * cr + lz * sr,
            wyBase + ly,
            wzBase - lx * sr + lz * cr
          ];
        });
        const spts = [];
        let ok = true, zSum = 0;
        for (let k = 0; k < worldPts.length; k++) {
          const wp = worldPts[k];
          const sp = project3D(wp[0], wp[1], wp[2], cam);
          if (!sp) { ok = false; break; }
          spts.push(sp);
          zSum += sp.z;
          minX = Math.min(minX, sp.x); maxX = Math.max(maxX, sp.x);
          minY = Math.min(minY, sp.y); maxY = Math.max(maxY, sp.y);
          avgObjZ += sp.z; projVertsCount++;
        }
        if (!ok || spts.length < 3) return;

        // Compute directional sun shading
        const a = worldPts[0], b = worldPts[1], c = worldPts[2];
        const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2];
        const vx = c[0] - a[0], vy = c[1] - a[1], vz = c[2] - a[2];
        let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
        const nlen = Math.max(1e-5, Math.hypot(nx, ny, nz));
        nx /= nlen; ny /= nlen; nz /= nlen;
        const light = 0.56 + 0.44 * Math.abs(nx * sun.x + ny * sun.y + nz * sun.z);
        polyQueue.push({
          pts: spts,
          depth: zSum / spts.length,
          fill: shadeHex(face.col, light),
          isSelected: (!isPlaying && o.id === selectedId)
        });
      });

      if (projVertsCount > 0) {
        screenHitList.push({ id: o.id, obj: o, minX: minX, maxX: maxX, minY: minY, maxY: maxY, depth: avgObjZ / projVertsCount });
      }
    });

    // Painter's Sort back-to-front
    polyQueue.sort(function (a, b) { return b.depth - a.depth; });
    polyQueue.forEach(function (poly) {
      ctx.beginPath();
      ctx.moveTo(poly.pts[0].x, poly.pts[0].y);
      for (let i = 1; i < poly.pts.length; i++) ctx.lineTo(poly.pts[i].x, poly.pts[i].y);
      ctx.closePath();
      if (!wireframe) {
        ctx.fillStyle = poly.fill;
        ctx.fill();
      }
      ctx.strokeStyle = poly.isSelected ? "#fb8c6c" : (wireframe ? "#2563eb" : "rgba(15, 23, 42, 0.16)");
      ctx.lineWidth = poly.isSelected ? 1.5 : 0.8;
      ctx.stroke();
    });

    // Draw 3D Projectiles & Particles
    if (isPlaying && rt) {
      rt.projectiles.forEach(function (pr) {
        const sp = project3D(pr.x, pr.y, pr.z, cam);
        if (!sp) return;
        const r = Math.max(3, (8 / sp.z) * cam.fov);
        ctx.beginPath(); ctx.arc(sp.x, sp.y, r, 0, Math.PI * 2);
        ctx.fillStyle = pr.col; ctx.fill();
      });
      rt.particles.forEach(function (pt) {
        const sp = project3D(pt.x, pt.y, pt.z, cam);
        if (!sp) return;
        const r = Math.max(2, (5 / sp.z) * cam.fov);
        ctx.globalAlpha = Math.max(0, pt.life / pt.maxLife);
        ctx.fillStyle = pt.col;
        ctx.fillRect(sp.x - r * 0.5, sp.y - r * 0.5, r, r);
        ctx.globalAlpha = 1;
      });
    }

    // Draw 3D RGB Axis Gizmo for selected object in Edit Mode
    if (!isPlaying && selectedId) {
      const sel = rawList.find(function (o) { return o.id === selectedId; });
      if (sel) {
        const t = sel.components.Transform;
        const gz = t.z || 0;
        const org = project3D(t.x, t.y + t.h * 0.5, gz, cam);
        const ax = project3D(t.x + 70, t.y + t.h * 0.5, gz, cam);
        const ay = project3D(t.x, t.y + t.h * 0.5 + 70, gz, cam);
        const az = project3D(t.x, t.y + t.h * 0.5, gz + 70, cam);
        if (org) {
          [[ax, "#ef4444", "X"], [ay, "#22c55e", "Y"], [az, "#2563eb", "Z"]].forEach(function (pair) {
            if (!pair[0]) return;
            ctx.strokeStyle = pair[1]; ctx.lineWidth = 2.6;
            ctx.beginPath(); ctx.moveTo(org.x, org.y); ctx.lineTo(pair[0].x, pair[0].y); ctx.stroke();
            ctx.fillStyle = pair[1]; ctx.font = "700 10px monospace";
            ctx.fillText(pair[2], pair[0].x + 3, pair[0].y - 3);
          });
        }
      }
    }

    // HUD & Profiler update
    if (isPlaying && rt) {
      hudBar.style.display = "flex";
      const p = rt.player;
      const curHp = p && p.components.Health ? p.components.Health.current : 0;
      const maxHp = p && p.components.Health ? p.components.Health.maximum : 5;
      document.getElementById("hudLevel").textContent = sc.name.toUpperCase();
      document.getElementById("hudScore").textContent = rt.score;
      const spdEl = document.getElementById("hudSpeed");
      if (p && p.components.CharacterController && p.components.CharacterController.mode === "3d_vehicle") {
        spdEl.style.display = "inline"; spdEl.textContent = rt.speedKmh + " KM/H";
      } else spdEl.style.display = "none";
      document.getElementById("hudHpFill").style.width = Math.max(0, Math.min(100, (curHp / Math.max(1, maxHp)) * 100)) + "%";
      document.getElementById("hudHpText").textContent = curHp + "/" + maxHp;
      document.getElementById("hudLives").innerHTML = "&#9829; " + rt.lives;
      document.getElementById("hudTimer").textContent = Math.ceil(rt.timerLeft) + "s";
      document.getElementById("hudObjCard").textContent = "OBJECTIVE: " + String((sc.rules && sc.rules.win_condition) || "reach_goal").replace("_", " ").toUpperCase();
    } else {
      hudBar.style.display = "none";
    }

    if (showDebug) {
      document.getElementById("debugMetrics").textContent =
        "FPS: " + Math.round((rt && rt.fps) || 60) + " | Polygons: " + polyQueue.length + " | Objects: " + rawList.length;
      document.getElementById("debugVars").textContent =
        "Cam Yaw: " + edCam.yaw.toFixed(2) + " | Pitch: " + edCam.pitch.toFixed(2) + " | Dist: " + Math.round(edCam.dist);
    }
  }

  // 3D Pointer Interaction (Pick / Drag / Orbit)
  let drag = null;
  canvas.addEventListener("contextmenu", function (e) { e.preventDefault(); });
  canvas.addEventListener("mousedown", function (e) {
    canvas.focus();
    const r = canvas.getBoundingClientRect();
    const sx = e.clientX - r.left, sy = e.clientY - r.top;

    if (mode === "PLAY" && rt) {
      // Check if clicking build pad in tower defense
      let clickedPad = null;
      screenHitList.slice().sort(function (a, b) { return a.depth - b.depth; }).some(function (h) {
        if (h.obj.obj_type === "pad_3d" && sx >= h.minX && sx <= h.maxX && sy >= h.minY && sy <= h.maxY) {
          clickedPad = h.obj; return true;
        }
        return false;
      });
      if (clickedPad && !clickedPad._built && rt.score >= 30) {
        clickedPad._built = true; rt.score -= 30;
        const ot = clickedPad.components.Transform;
        rt.objects.push({
          id: "tw_" + Math.random().toString(36).slice(2, 7),
          name: "Auto Tower", tag: "Door", layer: "Gameplay", active: true, visible: true, alive: true, shootCd: 0,
          components: {
            Transform: { x: ot.x, y: ot.y + 14, z: ot.z || 0, w: 48, h: 88, d: 48, rot_y: 0 },
            MeshRenderer: { model: "tower", color: "#0b1528", accent_color: "#2563eb" },
            Collider: { shape: "box", is_trigger: false },
            EnemyController: { ai_mode: "turret", chase_range: 440, shoot_interval: 1.0, attack_damage: 1 }
          }
        });
        playSfx("coin"); showToast("Built 3D Defense Tower!");
        return;
      }
      // Or fire 3D bolt
      if (rt.player && rt.player.components.CharacterController && rt.player.components.CharacterController.can_shoot) {
        const pt = rt.player.components.Transform;
        const syaw = rt.player.components.CharacterController.mode === "3d_first_person" ? rt.cam.yaw : (pt.rot_y || 0);
        rt.projectiles.push({
          x: pt.x + Math.sin(syaw) * 26, y: pt.y + pt.h * 0.6, z: (pt.z || 0) + Math.cos(syaw) * 26,
          vx: Math.sin(syaw) * 650, vy: 0, vz: Math.cos(syaw) * 650,
          friendly: true, damage: 1, life: 1.8, col: "#2563eb"
        });
        playSfx("shoot");
      }
      drag = { kind: "play_look", sx: e.clientX, sy: e.clientY, yaw: rt.cam.yaw, pitch: rt.cam.pitch };
      return;
    }

    if (e.button === 2) {
      drag = { kind: "orbit", sx: e.clientX, sy: e.clientY, yaw: edCam.yaw, pitch: edCam.pitch };
      return;
    }

    // Ray pick projected bounding boxes front-to-back
    const hit = screenHitList.slice().sort(function (a, b) { return a.depth - b.depth; }).find(function (h) {
      return sx >= h.minX && sx <= h.maxX && sy >= h.minY && sy <= h.maxY;
    });
    if (hit) {
      selectedId = hit.id;
      renderInspector();
      undoStack.push(JSON.stringify(project));
      const tr = hit.obj.components.Transform;
      drag = {
        kind: e.shiftKey ? "move_y" : tool,
        obj: hit.obj, sx: e.clientX, sy: e.clientY,
        ox: tr.x, oy: tr.y, oz: tr.z || 0, ow: tr.w, oh: tr.h, od: tr.d || tr.w, orot: tr.rot_y || 0
      };
    } else {
      selectedId = null;
      renderInspector();
      drag = { kind: "orbit", sx: e.clientX, sy: e.clientY, yaw: edCam.yaw, pitch: edCam.pitch };
    }
  });

  window.addEventListener("mousemove", function (e) {
    if (!drag) return;
    const dx = e.clientX - drag.sx, dy = e.clientY - drag.sy;
    if (drag.kind === "play_look" && rt) {
      rt.cam.yaw = drag.yaw + dx * 0.006;
      rt.cam.pitch = Math.max(-0.5, Math.min(0.8, drag.pitch + dy * 0.004));
      return;
    }
    if (drag.kind === "orbit") {
      edCam.yaw = drag.yaw + dx * 0.008;
      edCam.pitch = Math.max(0.05, Math.min(1.35, drag.pitch + dy * 0.007));
      return;
    }
    if (mode !== "EDIT" || !drag.obj) return;
    const t = drag.obj.components.Transform;
    const sc = getScene();
    const snap = sc.snap_to_grid !== false ? 16 : 1;
    if (drag.kind === "move_xz") {
      const cy = Math.cos(edCam.yaw), sy = Math.sin(edCam.yaw);
      const wx = dx * cy + dy * sy;
      const wz = -dx * sy - dy * cy;
      t.x = Math.round((drag.ox + wx * 1.2) / snap) * snap;
      t.z = Math.round((drag.oz + wz * 1.2) / snap) * snap;
    } else if (drag.kind === "move_y") {
      t.y = Math.max(0, Math.round((drag.oy - dy * 1.1) / snap) * snap);
    } else if (drag.kind === "resize") {
      t.w = Math.max(16, Math.round((drag.ow + dx) / 8) * 8);
      t.d = Math.max(16, Math.round((drag.od + dx) / 8) * 8);
      t.h = Math.max(16, Math.round((drag.oh - dy) / 8) * 8);
    } else if (drag.kind === "rotate") {
      t.rot_y = drag.orot + dx * 0.015;
    }
    renderInspector();
  });
  window.addEventListener("mouseup", function () { drag = null; });
  canvas.addEventListener("wheel", function (e) {
    e.preventDefault();
    edCam.dist = Math.max(180, Math.min(1600, edCam.dist + e.deltaY * 0.6));
  }, { passive: false });

  function renderInspector() {
    const list = (mode === "PLAY" && rt) ? rt.objects : (getScene().objects || []);
    const obj = list.find(function (o) { return o.id === selectedId; });
    if (!obj) {
      document.getElementById("inspTitle").textContent = "3D Live Inspector";
      document.getElementById("inspTag").textContent = "";
      inspBody.innerHTML = '<div style="color:#64748b;">Click any 3D model to inspect MeshRenderer, X/Y/Z Transform, or Controller.</div>';
      return;
    }
    document.getElementById("inspTitle").textContent = obj.name;
    document.getElementById("inspTag").textContent = obj.tag;
    const t = obj.components.Transform;
    const mr = obj.components.MeshRenderer || (obj.components.MeshRenderer = { model: "box", color: "#2563eb", accent_color: "#93c5fd" });
    const cc = obj.components.CharacterController;
    const models = ["box", "sphere", "cylinder", "cone", "pyramid", "torus", "character_mech", "car", "drone", "tree", "tower", "portal_3d"];
    const opts = models.map(function (m) { return '<option value="' + m + '"' + (mr.model === m ? ' selected' : '') + '>' + m + '</option>'; }).join("");
    inspBody.innerHTML =
      '<div class="field"><label>Name</label><input id="i3Name" value="' + obj.name + '"></div>' +
      '<div class="field-row"><div class="field"><label>3D Model</label><select id="i3Mod">' + opts + '</select></div>' +
      '<div class="field"><label>Color</label><input id="i3Col" type="color" value="' + (mr.color || "#2563eb") + '"></div></div>' +
      '<div class="field-row-3"><div class="field"><label>Pos X</label><input id="i3X" type="number" value="' + Math.round(t.x) + '"></div>' +
      '<div class="field"><label>Elev Y</label><input id="i3Y" type="number" value="' + Math.round(t.y) + '"></div>' +
      '<div class="field"><label>Pos Z</label><input id="i3Z" type="number" value="' + Math.round(t.z || 0) + '"></div></div>' +
      '<div class="field-row-3"><div class="field"><label>Width</label><input id="i3W" type="number" value="' + Math.round(t.w) + '"></div>' +
      '<div class="field"><label>Height</label><input id="i3H" type="number" value="' + Math.round(t.h) + '"></div>' +
      '<div class="field"><label>Depth</label><input id="i3D" type="number" value="' + Math.round(t.d || t.w) + '"></div></div>' +
      '<div class="field"><label>Rotate Yaw (deg)</label><input id="i3Rot" type="number" value="' + Math.round((t.rot_y || 0) * 180 / Math.PI) + '"></div>' +
      (cc ? '<div class="field-row"><div class="field"><label>3D Mode</label><select id="i3Cc">' +
        ['3d_third_person', '3d_first_person', '3d_vehicle', '3d_tower_defense'].map(function (m) {
          return '<option value="' + m + '"' + (cc.mode === m ? ' selected' : '') + '>' + m.replace("3d_", "") + '</option>';
        }).join("") + '</select></div><div class="field"><label>Speed</label><input id="i3Spd" type="number" value="' + cc.speed + '"></div></div>' : '');

    function b(id, fn) { const el = document.getElementById(id); if (el) el.addEventListener("input", function () { fn(el.value); }); }
    b("i3Name", function (v) { obj.name = v; });
    b("i3Mod", function (v) { mr.model = v; });
    b("i3Col", function (v) { mr.color = v; });
    b("i3X", function (v) { t.x = Number(v); });
    b("i3Y", function (v) { t.y = Number(v); });
    b("i3Z", function (v) { t.z = Number(v); });
    b("i3W", function (v) { t.w = Math.max(8, Number(v)); });
    b("i3H", function (v) { t.h = Math.max(8, Number(v)); });
    b("i3D", function (v) { t.d = Math.max(8, Number(v)); });
    b("i3Rot", function (v) { t.rot_y = Number(v) * Math.PI / 180; });
    b("i3Cc", function (v) { if (cc) cc.mode = v; });
    b("i3Spd", function (v) { if (cc) cc.speed = Number(v); });
  }

  // Toolbar Bindings
  function setTool(t) {
    tool = t;
    [["toolMoveXZ", "move_xz"], ["toolMoveY", "move_y"], ["toolResize", "resize"], ["toolRotate", "rotate"]].forEach(function (pair) {
      document.getElementById(pair[0]).classList.toggle("active", t === pair[1]);
    });
  }
  document.getElementById("toolMoveXZ").onclick = function () { setTool("move_xz"); };
  document.getElementById("toolMoveY").onclick = function () { setTool("move_y"); };
  document.getElementById("toolResize").onclick = function () { setTool("resize"); };
  document.getElementById("toolRotate").onclick = function () { setTool("rotate"); };
  document.getElementById("btnSnap").onclick = function (e) {
    const sc = getScene(); sc.snap_to_grid = !sc.snap_to_grid; e.currentTarget.classList.toggle("active", sc.snap_to_grid);
  };
  document.getElementById("btnWire").onclick = function (e) {
    wireframe = !wireframe; e.currentTarget.classList.toggle("active", wireframe);
  };
  document.getElementById("camPreset").onchange = function (e) {
    const v = e.target.value;
    if (v === "persp") { edCam.yaw = 0.45; edCam.pitch = 0.42; edCam.dist = 760; }
    else if (v === "iso") { edCam.yaw = 0.785; edCam.pitch = 0.62; edCam.dist = 820; }
    else if (v === "top") { edCam.yaw = 0.0; edCam.pitch = 1.38; edCam.dist = 880; }
    else if (v === "front") { edCam.yaw = 0.0; edCam.pitch = 0.14; edCam.dist = 720; }
  };
  document.getElementById("btnPlay").onclick = function () {
    modal.classList.remove("show"); ensureAudio();
    if (mode === "PAUSE") mode = "PLAY"; else { mode = "PLAY"; initRuntime3D(false); }
    canvas.focus();
    document.getElementById("statusLeft").textContent = "3D PLAYING | WASD Move · Q/E Turn/Orbit · Space Jump · Shift Boost · F/Click Shoot · Esc Pause";
  };
  document.getElementById("btnPause").onclick = function () { mode = mode === "PLAY" ? "PAUSE" : (mode === "PAUSE" ? "PLAY" : mode); };
  document.getElementById("btnStep").onclick = function () { if (!rt) initRuntime3D(false); mode = "PAUSE"; step3D(1 / 60); showToast("Stepped 1 frame"); };
  document.getElementById("btnStop").onclick = function () { mode = "EDIT"; crosshair.style.display = "none"; modal.classList.remove("show"); };
  document.getElementById("btnRestart").onclick = function () { modal.classList.remove("show"); mode = "PLAY"; initRuntime3D(false); canvas.focus(); };
  document.getElementById("sceneSelect").onchange = function (e) { project.active_scene_id = e.target.value; selectedId = null; renderInspector(); if (mode === "PLAY") initRuntime3D(false); };
  document.getElementById("btnUndo").onclick = function () { if (undoStack.length) { project = JSON.parse(undoStack.pop()); renderInspector(); } };
  document.getElementById("btnDup").onclick = function () {
    if (!selectedId) return;
    const sc = getScene(), o = sc.objects.find(function (x) { return x.id === selectedId; });
    if (!o) return;
    undoStack.push(JSON.stringify(project));
    const c = JSON.parse(JSON.stringify(o));
    c.id = "obj_" + Math.random().toString(36).slice(2, 8); c.name += " Copy";
    c.components.Transform.x += 50; c.components.Transform.z = (c.components.Transform.z || 0) + 50;
    sc.objects.push(c); selectedId = c.id; renderInspector();
  };
  document.getElementById("btnDel").onclick = function () {
    if (!selectedId) return;
    undoStack.push(JSON.stringify(project));
    const sc = getScene(); sc.objects = sc.objects.filter(function (x) { return x.id !== selectedId; });
    selectedId = null; renderInspector();
  };
  document.getElementById("btnAudio").onclick = function (e) { audioMuted = !audioMuted; e.currentTarget.textContent = audioMuted ? "Sound: OFF" : "Sound: ON"; };
  document.getElementById("btnDebug").onclick = function (e) { showDebug = !showDebug; e.currentTarget.classList.toggle("active", showDebug); document.getElementById("debugPanel").classList.toggle("show", showDebug); };
  document.getElementById("btnMobile").onclick = function (e) { showMobile = !showMobile; e.currentTarget.classList.toggle("active", showMobile); document.getElementById("mobilePad").classList.toggle("show", showMobile); };
  document.getElementById("btnInspectorToggle").onclick = function () { inspDrawer.classList.toggle("hidden"); };
  document.getElementById("btnShot").onclick = function () {
    const a = document.createElement("a"); a.download = (project.slug || "ck_3d_game") + "_3d.png"; a.href = canvas.toDataURL("image/png"); a.click();
    showToast("3D Screenshot Saved!");
  };
  document.getElementById("btnCopyJson").onclick = function () {
    if (navigator.clipboard) navigator.clipboard.writeText(JSON.stringify(project, null, 2)).catch(function () {});
    showToast("Copied 3D Project JSON!");
  };
  document.getElementById("btnExportHtml").onclick = function () {
    const blob = new Blob([document.documentElement.outerHTML], { type: "text/html" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = (project.slug || "ck_3d_game") + "_playable.html"; a.click();
    showToast("Exported Playable 3D Game!");
  };

  // Quick-add 3D objects
  const addSpecs = {
    block_3d: { tag: "Ground", model: "box", w: 180, h: 36, d: 180, col: "#1e293b", acc: "#cbd5e1", comps: { Rigidbody: { is_static: true }, Collider: { shape: "box" } } },
    pillar_3d: { tag: "Ground", model: "cylinder", w: 56, h: 140, d: 56, col: "#2563eb", acc: "#93c5fd", comps: { Rigidbody: { is_static: true }, Collider: { shape: "box" } } },
    sphere_3d: { tag: "Default", model: "sphere", w: 56, h: 56, d: 56, col: "#3b82f6", acc: "#dbeafe", comps: { Collider: { shape: "box" } } },
    pyramid_3d: { tag: "Ground", model: "pyramid", w: 84, h: 84, d: 84, col: "#f59e0b", acc: "#fde68a", comps: { Rigidbody: { is_static: true }, Collider: { shape: "box" } } },
    torus_3d: { tag: "Default", model: "torus", w: 64, h: 64, d: 64, col: "#8b5cf6", acc: "#ddd6fe", comps: { Animator: { spin_speed: 75 } } },
    tree_3d: { tag: "Default", model: "tree", w: 58, h: 115, d: 58, col: "#16a34a", acc: "#86efac", comps: {} },
    player_3d: { tag: "Player", model: "character_mech", w: 36, h: 64, d: 36, col: "#2563eb", acc: "#93c5fd", comps: { Rigidbody: { is_static: false }, Collider: { shape: "box" }, CharacterController: { mode: "3d_third_person", speed: 240, jump_force: 480, double_jump: true, can_shoot: true }, Health: { current: 5, maximum: 5 } } },
    car_3d: { tag: "Player", model: "car", w: 52, h: 32, d: 84, col: "#fb8c6c", acc: "#0b1528", comps: { Rigidbody: { is_static: false }, Collider: { shape: "box" }, CharacterController: { mode: "3d_vehicle", speed: 380, turn_speed: 155 }, Health: { current: 5, maximum: 5 } } },
    enemy_3d: { tag: "Enemy", model: "drone", w: 42, h: 42, d: 42, col: "#dc2626", acc: "#fca5a5", comps: { Collider: { shape: "box" }, EnemyController: { ai_mode: "chase", patrol_speed: 95, chase_range: 360 }, Health: { current: 3, maximum: 3 } } },
    tower_3d: { tag: "Door", model: "tower", w: 48, h: 88, d: 48, col: "#0b1528", acc: "#2563eb", comps: { Collider: { shape: "box" }, EnemyController: { ai_mode: "turret", chase_range: 420, shoot_interval: 1.1 } } },
    pad_3d: { tag: "Trigger", model: "box", w: 64, h: 14, d: 64, col: "#8b5cf6", acc: "#ddd6fe", comps: { Collider: { shape: "box", is_trigger: true }, TriggerZone: { target_tag: "Player", event_action: "build_tower" } } },
    coin_3d: { tag: "Collectible", model: "torus", w: 32, h: 32, d: 32, col: "#f59e0b", acc: "#fef08a", comps: { Collider: { shape: "circle", is_trigger: true }, Collectible: { score_value: 10, destroy_on_collect: true, float_bob: true }, Animator: { spin_speed: 110 } } },
    checkpoint_3d: { tag: "Checkpoint", model: "torus", w: 52, h: 52, d: 52, col: "#0ea5e9", acc: "#bae6fd", comps: { Collider: { shape: "box", is_trigger: true }, SavePoint: { save_slot: "cp", heal_on_touch: true }, Animator: { spin_speed: 70 } } },
    portal_3d: { tag: "Goal", model: "portal_3d", w: 78, h: 96, d: 32, col: "#fb8c6c", acc: "#fff4f0", comps: { Collider: { shape: "box", is_trigger: true }, TriggerZone: { target_tag: "Player", event_action: "win_game" } } }
  };

  document.querySelectorAll("[data-add3d]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const k = btn.getAttribute("data-add3d"), sp = addSpecs[k];
      if (!sp) return;
      undoStack.push(JSON.stringify(project));
      const sc = getScene();
      const obj = {
        id: "obj_" + Math.random().toString(36).slice(2, 8),
        name: k.replace("_3d", "").toUpperCase() + " " + (sc.objects.length + 1),
        obj_type: k, tag: sp.tag, layer: "Gameplay", active: true, visible: true, locked: false,
        components: Object.assign({
          Transform: { x: Math.round(edCam.tx), y: 0, z: Math.round(edCam.tz), w: sp.w, h: sp.h, d: sp.d, rot_y: 0 },
          MeshRenderer: { model: sp.model, color: sp.col, accent_color: sp.acc }
        }, JSON.parse(JSON.stringify(sp.comps)))
      };
      sc.objects.push(obj); selectedId = obj.id; renderInspector();
    });
  });

  if (IS_STANDALONE) {
    document.getElementById("modalTitle").textContent = project.name || "CK 3D Game";
    document.getElementById("modalDesc").textContent = "3D Game built with CK Labs Engine. Controls: WASD/Arrows Move, Q/E Turn/Orbit, Space Jump, Shift Boost, F/Click Shoot.";
    const acts = document.getElementById("modalActions");
    const sb = document.createElement("button");
    sb.className = "btn play"; sb.textContent = "Start 3D Game";
    sb.onclick = function () { modal.classList.remove("show"); mode = "PLAY"; ensureAudio(); initRuntime3D(false); canvas.focus(); };
    acts.appendChild(sb);
    modal.classList.add("show");
  }

  let lastFrame = performance.now();
  function loop(now) {
    const dt = Math.min(0.033, Math.max(0.001, (now - lastFrame) / 1000));
    lastFrame = now;
    if (mode === "PLAY" && rt) {
      rt.fps = rt.fps * 0.9 + (1 / dt) * 0.1;
      step3D(dt);
    }
    draw3D();
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
})();
</script>
</body>
</html>
"""


def build_3d_engine_html(project: Dict[str, Any], standalone: bool = False) -> str:
    """Build complete offline 60fps 3D Scene Editor + Multi-Genre 3D Runtime HTML."""
    safe_json = json.dumps(project).replace("<", "\\u003c")
    return (
        _ENGINE_3D_TEMPLATE.replace("__PROJECT_JSON__", safe_json)
        .replace("__STANDALONE_FLAG__", "true" if standalone else "false")
    )


def render_game_lab_3d_viewport(project: Dict[str, Any], height: int = 660) -> None:
    """Render the interactive 60fps 3D Game Lab Engine viewport inside Streamlit."""
    html = build_3d_engine_html(project, standalone=False)
    components.html(html, height=height, scrolling=False)
