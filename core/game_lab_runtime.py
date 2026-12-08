"""
CK LABS — 60fps Visual Scene Editor, Play-Test Runtime & Standalone HTML5 Exporter
==================================================================================
Renders an offline-first, 60fps HTML5 Canvas Scene Editor + Game Engine inside Streamlit
or as a self-contained standalone playable HTML file.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

import streamlit.components.v1 as components

from core.game_lab_3d_runtime import build_3d_engine_html
from core.game_lab_engine import PROJECTS_ROOT, get_active_scene, slugify


_ENGINE_HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>CK Game Lab Engine</title>
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 100%; height: 100%; overflow: hidden;
    background: #f8f9fb; color: #0f172a;
    font-family: 'Space Grotesk', 'Plus Jakarta Sans', 'Segoe UI', system-ui, sans-serif;
    -webkit-font-smoothing: antialiased;
    user-select: none;
  }
  .engine-shell {
    width: 100%; height: 100%;
    display: flex; flex-direction: column;
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 14px;
    overflow: hidden;
  }
  .toolbar {
    display: flex; align-items: center; justify-content: space-between;
    gap: 8px; padding: 7px 10px;
    background: #ffffff; border-bottom: 1px solid #e5e7eb;
    flex-wrap: wrap; flex-shrink: 0;
  }
  .tb-group {
    display: flex; align-items: center; gap: 4px; flex-wrap: wrap;
  }
  .tb-sep { width: 1px; height: 22px; background: #e5e7eb; margin: 0 3px; }
  .btn {
    padding: 4px 9px; border-radius: 7px; border: 1px solid #e5e7eb;
    background: #f8f9fb; color: #0f172a; font-family: inherit;
    font-size: 11px; font-weight: 600; cursor: pointer;
    display: inline-flex; align-items: center; gap: 4px;
    transition: all 0.14s ease; white-space: nowrap;
  }
  .btn:hover { border-color: #2563eb; color: #2563eb; background: #eff6ff; }
  .btn.active { background: #0b1528; border-color: #0b1528; color: #ffffff; }
  .btn.play { background: #2563eb; border-color: #2563eb; color: #ffffff; }
  .btn.play:hover { background: #1d4ed8; color: #ffffff; }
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
    color: #64748b; letter-spacing: 0.8px; margin-right: 4px; text-transform: uppercase;
  }
  .workspace {
    flex: 1; display: flex; min-height: 0; position: relative;
  }
  .viewport-wrap {
    flex: 1; position: relative; background: #eef2f7; overflow: hidden; min-width: 0;
  }
  canvas#gameCanvas {
    width: 100%; height: 100%; display: block; outline: none;
  }
  .inspector-drawer {
    width: 248px; background: #ffffff; border-left: 1px solid #e5e7eb;
    display: flex; flex-direction: column; overflow-y: auto; flex-shrink: 0;
    font-size: 11.5px;
  }
  .inspector-drawer.hidden { display: none; }
  .insp-head {
    padding: 9px 11px; border-bottom: 1px solid #e5e7eb;
    display: flex; align-items: center; justify-content: space-between;
    font-weight: 700; font-size: 12px; background: #f8f9fb;
  }
  .insp-body { padding: 10px; display: flex; flex-direction: column; gap: 8px; }
  .field-row { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }
  .field label {
    display: block; font-size: 10px; font-weight: 700; color: #64748b;
    margin-bottom: 2px; font-family: 'JetBrains Mono', monospace;
  }
  .field input, .field select {
    width: 100%; padding: 4px 6px; border: 1px solid #cbd5e1;
    border-radius: 6px; font-size: 11px; color: #0f172a; background: #ffffff;
  }
  .hud-bar {
    position: absolute; top: 24px; left: 24px; right: 14px;
    display: flex; align-items: center; justify-content: space-between;
    pointer-events: none; gap: 8px; flex-wrap: wrap;
  }
  .hud-card {
    background: rgba(255, 255, 255, 0.92); border: 1px solid #e5e7eb;
    backdrop-filter: blur(6px); border-radius: 999px;
    padding: 5px 12px; display: inline-flex; align-items: center; gap: 12px;
    font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 700;
    color: #0f172a; box-shadow: 0 6px 18px rgba(15, 23, 42, 0.08);
    pointer-events: auto;
  }
  .hp-wrap {
    width: 78px; height: 8px; background: #e2e8f0; border-radius: 999px; overflow: hidden;
  }
  .hp-fill { height: 100%; background: linear-gradient(90deg, #2563eb, #fb8c6c); width: 100%; transition: width 0.15s; }
  .overlay-modal {
    position: absolute; inset: 0; background: rgba(11, 21, 40, 0.72);
    backdrop-filter: blur(5px); display: none; align-items: center; justify-content: center;
    z-index: 20;
  }
  .overlay-modal.show { display: flex; }
  .modal-card {
    background: #ffffff; border: 1px solid #e5e7eb; border-radius: 16px;
    padding: 22px 26px; max-width: 400px; width: 90%; text-align: center;
    box-shadow: 0 22px 45px rgba(15, 23, 42, 0.22);
  }
  .modal-card h2 { font-size: 20px; margin-bottom: 6px; color: #0f172a; }
  .modal-card p { font-size: 12.5px; color: #475569; margin-bottom: 14px; line-height: 1.45; }
  .modal-actions { display: flex; gap: 8px; justify-content: center; flex-wrap: wrap; }
  .debug-panel {
    position: absolute; left: 26px; bottom: 12px;
    background: rgba(11, 21, 40, 0.90); color: #e2e8f0;
    border-radius: 10px; padding: 8px 11px; font-family: 'JetBrains Mono', monospace;
    font-size: 10.5px; max-width: 360px; display: none; pointer-events: auto;
  }
  .debug-panel.show { display: block; }
  .console-feed { max-height: 76px; overflow-y: auto; margin-top: 5px; color: #93c5fd; font-size: 10px; }
  .mobile-pad {
    position: absolute; left: 26px; right: 26px; bottom: 16px;
    display: none; justify-content: space-between; align-items: flex-end;
    pointer-events: none; z-index: 10;
  }
  .mobile-pad.show { display: flex; }
  .pad-cluster { display: flex; gap: 6px; pointer-events: auto; }
  .pad-btn {
    width: 46px; height: 46px; border-radius: 12px;
    background: rgba(11, 21, 40, 0.72); color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.25);
    font-weight: 800; font-size: 14px; cursor: pointer;
    display: flex; align-items: center; justify-content: center;
  }
  .pad-btn:active { background: #2563eb; transform: scale(0.95); }
  .toast-msg {
    position: absolute; top: 64px; left: 50%; transform: translateX(-50%);
    background: #0b1528; color: #ffffff; padding: 6px 14px; border-radius: 999px;
    font-size: 11.5px; font-weight: 600; z-index: 15; display: none;
    box-shadow: 0 8px 20px rgba(15, 23, 42, 0.18);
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
<div class="engine-shell" id="engineShell">
  <div class="toolbar">
    <div class="tb-group">
      <button class="btn play" id="btnPlay" title="Play Test">&#9654; Play</button>
      <button class="btn" id="btnPause" title="Pause">&#9208; Pause</button>
      <button class="btn" id="btnStep" title="Step 1 Frame">&#9197; Step</button>
      <button class="btn stop" id="btnStop" title="Stop & Return to Editor">&#9209; Stop</button>
      <button class="btn" id="btnRestart" title="Restart Level">&#8635; Restart</button>
      <span class="tb-sep"></span>
      <select class="select-mini" id="sceneSelect" title="Switch Scene"></select>
    </div>

    <div class="tb-group" id="editorToolsGroup">
      <button class="btn active" id="toolMove" title="Move Tool (V)">Move</button>
      <button class="btn" id="toolResize" title="Resize Tool (R)">Resize</button>
      <button class="btn" id="toolRotate" title="Rotate Tool (E)">Rotate</button>
      <button class="btn active" id="btnSnap" title="Snap to Grid (G)">Grid Snap</button>
      <button class="btn" id="btnZoomOut" title="Zoom Out">-</button>
      <button class="btn" id="btnZoomReset" title="Reset Zoom">100%</button>
      <button class="btn" id="btnZoomIn" title="Zoom In">+</button>
      <button class="btn" id="btnFocus" title="Focus Selected (F)">Focus</button>
      <span class="tb-sep"></span>
      <button class="btn" id="btnUndo" title="Undo (Ctrl+Z)">Undo</button>
      <button class="btn" id="btnRedo" title="Redo (Ctrl+Y)">Redo</button>
      <button class="btn" id="btnDup" title="Duplicate Selected (Ctrl+D)">Dup</button>
      <button class="btn" id="btnDel" title="Delete Selected (Del)">Del</button>
    </div>

    <div class="tb-group">
      <button class="btn" id="btnSaveSlot" title="Save Player Progress">Save Slot</button>
      <button class="btn" id="btnLoadSlot" title="Load Saved Progress">Load Slot</button>
      <button class="btn" id="btnAudio" title="Mute/Unmute Audio">Sound: ON</button>
      <button class="btn" id="btnDebug" title="Toggle Debug & Profiler">Debug</button>
      <button class="btn" id="btnMobile" title="Toggle On-Screen Mobile Pad">Mobile Pad</button>
      <button class="btn" id="btnShot" title="Capture Screenshot PNG">Shot</button>
      <button class="btn" id="btnInspectorToggle" title="Toggle Live Inspector">Inspector</button>
      <button class="btn" id="btnCopyJson" title="Copy Modified Project JSON to Clipboard">Copy JSON</button>
      <button class="btn coral" id="btnExportHtml" title="Download Standalone Playable HTML5 Game">Export HTML</button>
    </div>
  </div>

  <div class="palette-bar" id="paletteBar">
    <span class="pal-lbl">Quick Add:</span>
    <button class="btn" data-add="platform">+ Platform</button>
    <button class="btn" data-add="moving_platform">+ Moving Plat</button>
    <button class="btn" data-add="one_way_platform">+ One-Way</button>
    <button class="btn" data-add="player">+ Player</button>
    <button class="btn" data-add="enemy">+ Enemy</button>
    <button class="btn" data-add="coin">+ Coin</button>
    <button class="btn" data-add="medkit">+ Medkit</button>
    <button class="btn" data-add="hazard">+ Hazard</button>
    <button class="btn" data-add="checkpoint">+ Checkpoint</button>
    <button class="btn" data-add="trigger">+ Switch</button>
    <button class="btn" data-add="door">+ Door</button>
    <button class="btn" data-add="goal">+ Goal</button>
    <button class="btn" data-add="light">+ Light</button>
    <button class="btn" data-add="particles">+ Particles</button>
    <button class="btn" data-add="text">+ Text UI</button>
  </div>

  <div class="workspace">
    <div class="viewport-wrap" id="viewportWrap">
      <canvas id="gameCanvas" tabindex="0"></canvas>

      <div class="hud-bar" id="hudBar" style="display:none;">
        <div class="hud-card">
          <span id="hudLevel">LEVEL 1</span>
          <span>SCORE <span id="hudScore" style="color:#2563eb;">0</span></span>
          <span id="hudCombo" style="color:#ea580c; display:none;">x1</span>
          <div style="display:flex; align-items:center; gap:5px;">
            <span>HP</span>
            <div class="hp-wrap"><div class="hp-fill" id="hudHpFill"></div></div>
            <span id="hudHpText">5/5</span>
          </div>
          <span>LIVES <span id="hudLives">&#9829; 3</span></span>
          <span>TIME <span id="hudTimer">90s</span></span>
        </div>
        <div class="hud-card" id="hudObjectiveCard">OBJECTIVE: REACH GOAL</div>
      </div>

      <div class="toast-msg" id="toastMsg"></div>

      <div class="debug-panel" id="debugPanel">
        <div id="debugMetrics">FPS: 60 | Entities: 0 | Draws: 0</div>
        <div id="debugVars" style="color:#fb8c6c; margin-top:3px;"></div>
        <div class="console-feed" id="consoleFeed">Console ready.</div>
      </div>

      <div class="mobile-pad" id="mobilePad">
        <div class="pad-cluster">
          <button class="pad-btn" data-key="ArrowLeft">&larr;</button>
          <button class="pad-btn" data-key="ArrowUp">&uarr;</button>
          <button class="pad-btn" data-key="ArrowDown">&darr;</button>
          <button class="pad-btn" data-key="ArrowRight">&rarr;</button>
        </div>
        <div class="pad-cluster">
          <button class="pad-btn" data-key="KeyF" style="background:rgba(251,140,108,0.85);">FIRE</button>
          <button class="pad-btn" data-key="Space" style="background:rgba(37,99,235,0.85); width:62px;">JUMP</button>
        </div>
      </div>

      <div class="overlay-modal" id="overlayModal">
        <div class="modal-card">
          <h2 id="modalTitle">CK Game Lab</h2>
          <p id="modalDesc">Ready to play.</p>
          <div class="modal-actions" id="modalActions"></div>
        </div>
      </div>
    </div>

    <div class="inspector-drawer" id="inspectorDrawer">
      <div class="insp-head">
        <span id="inspTitle">Live Inspector</span>
        <span id="inspTagBadge" style="font-family:monospace;font-size:10px;color:#2563eb;"></span>
      </div>
      <div class="insp-body" id="inspBody">
        <div style="color:#64748b;">Click any object on the canvas to inspect or drag it live.</div>
      </div>
    </div>
  </div>

  <div class="status-strip">
    <span id="statusLeft">Mode: EDITOR | Drag objects, resize corners, or press Play</span>
    <span id="statusRight">Scale: 100% | Grid: 32px</span>
  </div>
</div>

<script>
(function () {
  const INITIAL_PROJECT = __PROJECT_JSON__;
  const IS_STANDALONE = __STANDALONE_FLAG__;

  let project = JSON.parse(JSON.stringify(INITIAL_PROJECT));
  let mode = IS_STANDALONE ? "MENU" : "EDIT"; // EDIT | PLAY | PAUSE | MENU | WIN | LOSE
  let selectedId = null;
  let tool = "move"; // move | resize | rotate
  let zoom = 1.0;
  let camEdit = { x: 0, y: 0 };
  let showDebug = false;
  let showMobile = false;
  let audioMuted = false;

  const undoStack = [];
  const redoStack = [];
  const canvas = document.getElementById("gameCanvas");
  const ctx = canvas.getContext("2d");
  const wrap = document.getElementById("viewportWrap");
  const inspBody = document.getElementById("inspBody");
  const inspDrawer = document.getElementById("inspectorDrawer");
  const hudBar = document.getElementById("hudBar");
  const modal = document.getElementById("overlayModal");
  const consoleFeed = document.getElementById("consoleFeed");

  if (IS_STANDALONE) {
    document.getElementById("paletteBar").style.display = "none";
    document.getElementById("editorToolsGroup").style.display = "none";
    inspDrawer.classList.add("hidden");
  }

  // Image texture cache for imported assets
  const imageCache = {};
  function preloadAssetImages() {
    (project.assets || []).forEach(function (a) {
      if (a.category === "image" && a.data_uri && !imageCache[a.name]) {
        const im = new Image();
        im.src = a.data_uri;
        imageCache[a.name] = im;
      }
    });
  }
  preloadAssetImages();

  // Audio synthesizer (WebAudio API, 100% offline)
  let audioCtx = null;
  let bgmTimer = null;
  let bgmStep = 0;
  function ensureAudio() {
    if (audioMuted) return null;
    if (!audioCtx && (window.AudioContext || window.webkitAudioContext)) {
      const AC = window.AudioContext || window.webkitAudioContext;
      audioCtx = new AC();
    }
    if (audioCtx && audioCtx.state === "suspended") {
      audioCtx.resume().catch(function () {});
    }
    return audioCtx;
  }

  function playSfx(kind) {
    if (audioMuted) return;
    const ac = ensureAudio();
    if (!ac) return;
    // Check if an imported audio asset matches name
    const matchAsset = (project.assets || []).find(function (a) {
      return a.category === "audio" && a.data_uri && a.name.toLowerCase().includes(String(kind).toLowerCase());
    });
    if (matchAsset) {
      try {
        const aud = new Audio(matchAsset.data_uri);
        aud.volume = Number((project.settings && project.settings.audio_sfx_vol) || 0.7);
        aud.play().catch(function () {});
        return;
      } catch (e) {}
    }

    const now = ac.currentTime;
    const osc = ac.createOscillator();
    const gain = ac.createGain();
    const vol = Number((project.settings && project.settings.audio_sfx_vol) || 0.6) * 0.16;
    osc.connect(gain);
    gain.connect(ac.destination);

    if (kind === "jump") {
      osc.type = "triangle";
      osc.frequency.setValueAtTime(240, now);
      osc.frequency.exponentialRampToValueAtTime(520, now + 0.14);
      gain.gain.setValueAtTime(vol, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.15);
      osc.start(now); osc.stop(now + 0.16);
    } else if (kind === "coin") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(740, now);
      osc.frequency.setValueAtTime(1040, now + 0.06);
      gain.gain.setValueAtTime(vol, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.19);
      osc.start(now); osc.stop(now + 0.20);
    } else if (kind === "shoot") {
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(620, now);
      osc.frequency.exponentialRampToValueAtTime(140, now + 0.10);
      gain.gain.setValueAtTime(vol * 0.75, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.11);
      osc.start(now); osc.stop(now + 0.12);
    } else if (kind === "hit" || kind === "explosion") {
      osc.type = "square";
      osc.frequency.setValueAtTime(160, now);
      osc.frequency.exponentialRampToValueAtTime(48, now + 0.18);
      gain.gain.setValueAtTime(vol, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.19);
      osc.start(now); osc.stop(now + 0.20);
    } else if (kind === "win") {
      [523, 659, 784, 1046].forEach(function (freq, i) {
        const o2 = ac.createOscillator();
        const g2 = ac.createGain();
        o2.type = "triangle"; o2.frequency.value = freq;
        o2.connect(g2); g2.connect(ac.destination);
        g2.gain.setValueAtTime(vol, now + i * 0.09);
        g2.gain.exponentialRampToValueAtTime(0.001, now + i * 0.09 + 0.22);
        o2.start(now + i * 0.09); o2.stop(now + i * 0.09 + 0.23);
      });
    } else {
      osc.type = "sine";
      osc.frequency.setValueAtTime(440, now);
      gain.gain.setValueAtTime(vol * 0.7, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + 0.12);
      osc.start(now); osc.stop(now + 0.13);
    }
  }

  function startBgm() {
    stopBgm();
    const sc = getScene();
    if (audioMuted || !sc.rules || sc.rules.bgm_enabled === false) return;
    const scale = [261.6, 329.6, 392.0, 440.0, 392.0, 329.6, 293.7, 349.2];
    bgmTimer = setInterval(function () {
      if (mode !== "PLAY" || audioMuted) return;
      const ac = ensureAudio();
      if (!ac) return;
      const now = ac.currentTime;
      const o = ac.createOscillator();
      const g = ac.createGain();
      o.type = "triangle";
      o.frequency.value = scale[bgmStep % scale.length];
      bgmStep++;
      const mvol = Number((project.settings && project.settings.audio_music_vol) || 0.4) * 0.06;
      o.connect(g); g.connect(ac.destination);
      g.gain.setValueAtTime(mvol, now);
      g.gain.exponentialRampToValueAtTime(0.001, now + 0.22);
      o.start(now); o.stop(now + 0.24);
    }, 260);
  }
  function stopBgm() {
    if (bgmTimer) { clearInterval(bgmTimer); bgmTimer = null; }
  }

  function logMsg(txt) {
    const line = document.createElement("div");
    line.textContent = "> " + txt;
    consoleFeed.appendChild(line);
    if (consoleFeed.children.length > 25) consoleFeed.removeChild(consoleFeed.firstChild);
    consoleFeed.scrollTop = consoleFeed.scrollHeight;
  }

  let toastTimer = null;
  function showToast(msg) {
    const el = document.getElementById("toastMsg");
    el.textContent = msg;
    el.style.display = "block";
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { el.style.display = "none"; }, 2100);
  }

  function getScene() {
    const list = project.scenes || [];
    for (let i = 0; i < list.length; i++) {
      if (list[i].id === project.active_scene_id) return list[i];
    }
    if (list.length) {
      project.active_scene_id = list[0].id;
      return list[0];
    }
    return { id: "default", name: "Level 1", width: 960, height: 560, gravity: 980, objects: [], events: [], rules: {} };
  }

  function refreshSceneSelector() {
    const sel = document.getElementById("sceneSelect");
    sel.innerHTML = "";
    (project.scenes || []).forEach(function (sc) {
      const opt = document.createElement("option");
      opt.value = sc.id;
      opt.textContent = sc.name;
      if (sc.id === project.active_scene_id) opt.selected = true;
      sel.appendChild(opt);
    });
  }
  refreshSceneSelector();

  function pushUndo() {
    undoStack.push(JSON.stringify(project));
    if (undoStack.length > 35) undoStack.shift();
    redoStack.length = 0;
  }

  function saveDraft() {
    try {
      localStorage.setItem("ck_gle_draft_" + (project.slug || "default"), JSON.stringify(project));
    } catch (e) {}
  }

  // Runtime state container
  let rt = null;

  function initRuntime(keepStats) {
    const sc = getScene();
    const prevScore = keepStats && rt ? rt.score : 0;
    const prevLives = keepStats && rt ? rt.lives : Number((sc.rules && sc.rules.starting_lives) || 3);
    const objs = JSON.parse(JSON.stringify(sc.objects || [])).map(function (o) {
      const tr = o.components.Transform;
      return Object.assign({}, o, {
        vx: 0, vy: 0, onGround: false, jumpsLeft: 2,
        facing: 1, invuln: 0, shootCd: 0, spawnTimer: 0,
        spawnX: tr.x, spawnY: tr.y,
        wpIndex: 1, wpDir: 1,
        alive: o.active !== false
      });
    });
    const player = objs.find(function (o) { return o.tag === "Player"; });
    const startHp = Number((sc.rules && sc.rules.starting_health) || (player && player.components.Health ? player.components.Health.maximum : 5));
    if (player && player.components.Health) {
      player.components.Health.maximum = startHp;
      player.components.Health.current = startHp;
    }

    rt = {
      time: 0,
      score: prevScore,
      combo: 1,
      comboTimer: 0,
      lives: prevLives,
      timerLeft: Number((sc.rules && sc.rules.time_limit) || 90),
      checkpoint: player ? { x: player.spawnX, y: player.spawnY } : { x: 80, y: 300 },
      cam: { x: 0, y: 0, shake: 0 },
      objects: objs,
      projectiles: [],
      particles: [],
      vars: JSON.parse(JSON.stringify(sc.variables || {})),
      firedOnce: {},
      initialCoins: objs.filter(function (o) { return o.tag === "Collectible" && (!o.components.Collectible || o.components.Collectible.heal_value === 0); }).length,
      initialEnemies: objs.filter(function (o) { return o.tag === "Enemy"; }).length,
      drawCalls: 0,
      fps: 60,
      frameMs: 16.7
    };

    runVisualEvents("on_start", null, null);
    logMsg("Play Started: " + sc.name);
    startBgm();
  }

  function spawnParticles(x, y, color, count, speed) {
    if (!rt) return;
    for (let i = 0; i < count; i++) {
      const ang = Math.random() * Math.PI * 2;
      const sp = (0.3 + Math.random() * 0.7) * (speed || 150);
      rt.particles.push({
        x: x, y: y, vx: Math.cos(ang) * sp, vy: Math.sin(ang) * sp - 40,
        life: 0.45 + Math.random() * 0.4, maxLife: 0.85,
        size: 2.5 + Math.random() * 3.5, color: color || "#fb8c6c"
      });
    }
  }

  function checkCondition(cond) {
    if (!cond || !cond.type || cond.type === "always") return true;
    const v = Number(cond.value || 0);
    const p = rt.objects.find(function (o) { return o.tag === "Player"; });
    const hp = p && p.components.Health ? p.components.Health.current : 0;
    if (cond.type === "score_gte") return rt.score >= v;
    if (cond.type === "health_lte") return hp <= v;
    if (cond.type === "timer_lte") return rt.timerLeft <= v;
    if (cond.type === "var_eq") return String(rt.vars[cond.var_name || "door_open"]) === String(cond.value);
    if (cond.type === "var_gte") return Number(rt.vars[cond.var_name || "combo_bonus"] || 0) >= v;
    if (cond.type === "remaining_coins_eq") {
      const rem = rt.objects.filter(function (o) { return o.alive && o.tag === "Collectible"; }).length;
      return rem === v;
    }
    if (cond.type === "remaining_enemies_eq") {
      const rem = rt.objects.filter(function (o) { return o.alive && o.tag === "Enemy"; }).length;
      return rem === v;
    }
    return true;
  }

  function executeAction(act, targetObj) {
    if (!act || !rt) return;
    const a = act.action;
    const val = act.value;
    const tname = act.target;
    if (a === "add_score") {
      rt.score += Number(val || 10);
      playSfx("coin");
    } else if (a === "heal") {
      const p = rt.objects.find(function (o) { return o.tag === "Player"; });
      if (p && p.components.Health) {
        p.components.Health.current = Math.min(p.components.Health.maximum, p.components.Health.current + Number(val || 1));
      }
    } else if (a === "damage") {
      damagePlayer(Number(val || 1));
    } else if (a === "play_sound") {
      playSfx(String(val || "coin"));
    } else if (a === "show_message") {
      showToast(String(val || "Event Triggered!"));
    } else if (a === "destroy_target" && targetObj) {
      targetObj.alive = false;
    } else if (a === "enable_object" || a === "disable_object") {
      rt.objects.forEach(function (o) {
        if (o.name === tname) o.alive = (a === "enable_object");
      });
    } else if (a === "open_door") {
      rt.vars.door_open = true;
      let opened = false;
      rt.objects.forEach(function (o) {
        if ((tname && o.name === tname) || (!tname && o.tag === "Door")) {
          o.alive = false;
          opened = true;
          const tr = o.components.Transform;
          spawnParticles(tr.x + tr.w / 2, tr.y + tr.h / 2, "#8b5cf6", 16, 170);
        }
      });
      if (opened) {
        playSfx("door");
        showToast("Door Unlocked!");
      }
    } else if (a === "set_var") {
      rt.vars[tname || "flag"] = val;
    } else if (a === "change_scene" || a === "next_scene") {
      advanceToScene(val);
    } else if (a === "restart_level") {
      initRuntime(false);
    } else if (a === "win_game") {
      triggerEnd("WIN", "Victory! You completed " + getScene().name + " with Score " + rt.score + "!");
    } else if (a === "lose_game") {
      triggerEnd("LOSE", "Game Over — Better luck next run!");
    }
  }

  function runVisualEvents(trig, subj, targ) {
    const sc = getScene();
    (sc.events || []).forEach(function (ev) {
      if (ev.enabled === false || !ev.when) return;
      if (ev.when.trigger !== trig) return;
      if (subj && ev.when.subject_tag && ev.when.subject_tag !== "Any" && subj.tag !== ev.when.subject_tag) return;
      if (targ && ev.when.target_tag && ev.when.target_tag !== "Any" && targ.tag !== ev.when.target_tag) return;
      if (!checkCondition(ev.if_cond)) return;
      (ev.do || []).forEach(function (act) { executeAction(act, targ); });
    });
  }

  function advanceToScene(sceneName) {
    const scenes = project.scenes || [];
    let nextSc = null;
    if (sceneName) {
      nextSc = scenes.find(function (s) { return s.name === sceneName || s.id === sceneName; });
    }
    if (!nextSc) {
      const curIdx = scenes.findIndex(function (s) { return s.id === project.active_scene_id; });
      if (curIdx >= 0 && curIdx + 1 < scenes.length) nextSc = scenes[curIdx + 1];
    }
    if (nextSc) {
      project.active_scene_id = nextSc.id;
      refreshSceneSelector();
      playSfx("win");
      showToast("Entering " + nextSc.name + "!");
      initRuntime(true);
    } else {
      triggerEnd("WIN", "All Levels Completed! Final Score: " + rt.score);
    }
  }

  function triggerEnd(status, desc) {
    mode = status;
    stopBgm();
    playSfx(status === "WIN" ? "win" : "hit");
    document.getElementById("modalTitle").textContent = status === "WIN" ? "VICTORY!" : "GAME OVER";
    document.getElementById("modalDesc").textContent = desc;
    const acts = document.getElementById("modalActions");
    acts.innerHTML = "";
    const b1 = document.createElement("button");
    b1.className = "btn play";
    b1.textContent = "Play Again";
    b1.onclick = function () { modal.classList.remove("show"); mode = "PLAY"; initRuntime(false); };
    acts.appendChild(b1);
    if (!IS_STANDALONE) {
      const b2 = document.createElement("button");
      b2.className = "btn";
      b2.textContent = "Back to Editor";
      b2.onclick = function () { modal.classList.remove("show"); stopGame(); };
      acts.appendChild(b2);
    }
    modal.classList.add("show");
  }

  function damagePlayer(amount) {
    const p = rt.objects.find(function (o) { return o.alive && o.tag === "Player"; });
    if (!p || p.invuln > 0) return;
    const hp = p.components.Health;
    if (!hp) return;
    hp.current = Math.max(0, hp.current - amount);
    p.invuln = Number(hp.invuln_sec || 0.75);
    p.vy = -240;
    rt.cam.shake = 10;
    playSfx("hit");
    spawnParticles(p.components.Transform.x + 18, p.components.Transform.y + 20, "#ef4444", 12, 160);
    if (hp.current <= 0) {
      rt.lives -= 1;
      if (rt.lives <= 0) {
        triggerEnd("LOSE", "Out of lives! Final Score: " + rt.score);
      } else {
        hp.current = hp.maximum;
        p.components.Transform.x = rt.checkpoint.x;
        p.components.Transform.y = rt.checkpoint.y;
        p.vx = 0; p.vy = 0;
        showToast("Respawned at Checkpoint (" + rt.lives + " lives left)");
      }
    }
  }

  function aabb(a, b) {
    return a.x < b.x + b.w && a.x + a.w > b.x && a.y < b.y + b.h && a.y + a.h > b.y;
  }

  function hasLineOfSight(ax, ay, bx, by) {
    const steps = 10;
    for (let s = 1; s < steps; s++) {
      const px = ax + (bx - ax) * (s / steps);
      const py = ay + (by - ay) * (s / steps);
      for (let i = 0; i < rt.objects.length; i++) {
        const o = rt.objects[i];
        if (!o.alive || o.tag !== "Ground") continue;
        const t = o.components.Transform;
        if (px >= t.x && px <= t.x + t.w && py >= t.y && py <= t.y + t.h) return false;
      }
    }
    return true;
  }

  // Input state
  const keys = {};
  const justPressed = {};
  window.addEventListener("keydown", function (e) {
    if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"].includes(e.code) && document.activeElement === canvas) {
      e.preventDefault();
    }
    if (!keys[e.code]) justPressed[e.code] = true;
    keys[e.code] = true;

    if (mode === "EDIT" && document.activeElement === canvas) {
      if (e.key === "v" || e.key === "V") setTool("move");
      else if (e.key === "r" || e.key === "R") setTool("resize");
      else if (e.key === "e" || e.key === "E") setTool("rotate");
      else if (e.key === "g" || e.key === "G") document.getElementById("btnSnap").click();
      else if (e.key === "Delete" || e.key === "Backspace") document.getElementById("btnDel").click();
      else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "d") { e.preventDefault(); document.getElementById("btnDup").click(); }
      else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") { e.preventDefault(); document.getElementById("btnUndo").click(); }
    }
    if ((e.key === "Escape" || e.key === "p" || e.key === "P") && (mode === "PLAY" || mode === "PAUSE")) {
      togglePause();
    }
  });
  window.addEventListener("keyup", function (e) { keys[e.code] = false; });

  // Mobile buttons
  document.querySelectorAll(".pad-btn").forEach(function (btn) {
    const k = btn.getAttribute("data-key");
    const down = function (ev) { ev.preventDefault(); if (!keys[k]) justPressed[k] = true; keys[k] = true; };
    const up = function (ev) { ev.preventDefault(); keys[k] = false; };
    btn.addEventListener("mousedown", down); btn.addEventListener("mouseup", up); btn.addEventListener("mouseleave", up);
    btn.addEventListener("touchstart", down); btn.addEventListener("touchend", up);
  });

  function pollGamepad() {
    if (!navigator.getGamepads) return;
    const gps = navigator.getGamepads();
    const gp = gps && gps[0];
    if (!gp) return;
    if (gp.axes[0] < -0.35) keys.GpLeft = true; else keys.GpLeft = false;
    if (gp.axes[0] > 0.35) keys.GpRight = true; else keys.GpRight = false;
    if (gp.axes[1] < -0.35) keys.GpUp = true; else keys.GpUp = false;
    if (gp.axes[1] > 0.35) keys.GpDown = true; else keys.GpDown = false;
    if (gp.buttons[0] && gp.buttons[0].pressed) { if (!keys.GpJump) justPressed.GpJump = true; keys.GpJump = true; } else keys.GpJump = false;
    if (gp.buttons[2] && gp.buttons[2].pressed) { if (!keys.GpFire) justPressed.GpFire = true; keys.GpFire = true; } else keys.GpFire = false;
  }

  function stepSimulation(dt) {
    if (!rt) return;
    const sc = getScene();
    pollGamepad();
    rt.time += dt;
    rt.timerLeft = Math.max(0, rt.timerLeft - dt);
    if (rt.timerLeft <= 0) {
      if (sc.rules && sc.rules.win_condition === "survive_timer") {
        triggerEnd("WIN", "Survived the Timer! Score: " + rt.score);
        return;
      } else if (sc.rules && sc.rules.lose_condition === "timer_expired") {
        triggerEnd("LOSE", "Time expired!");
        return;
      }
    }
    if (rt.comboTimer > 0) {
      rt.comboTimer -= dt;
      if (rt.comboTimer <= 0) rt.combo = 1;
    }

    const player = rt.objects.find(function (o) { return o.alive && o.tag === "Player"; });

    // Moving platforms (Waypoints)
    const platformDeltas = {};
    rt.objects.forEach(function (o) {
      if (!o.alive || !o.components.Waypoint) return;
      const wp = o.components.Waypoint;
      const pts = wp.points || [];
      if (pts.length < 2) return;
      const tr = o.components.Transform;
      const targetPt = pts[o.wpIndex % pts.length];
      const tx = o.spawnX + targetPt[0];
      const ty = o.spawnY + targetPt[1];
      const dx = tx - tr.x, dy = ty - tr.y;
      const dist = Math.hypot(dx, dy);
      const spd = Number(wp.move_speed || 80);
      if (dist < 4) {
        if (wp.loop) {
          o.wpIndex = (o.wpIndex + 1) % pts.length;
        }
      } else {
        const mx = (dx / dist) * Math.min(dist, spd * dt);
        const my = (dy / dist) * Math.min(dist, spd * dt);
        tr.x += mx; tr.y += my;
        platformDeltas[o.id] = { dx: mx, dy: my };
      }
    });

    // Player movement & controller
    if (player && player.components.CharacterController) {
      const cc = player.components.CharacterController;
      const tr = player.components.Transform;
      const rb = player.components.Rigidbody || {};
      if (player.invuln > 0) player.invuln = Math.max(0, player.invuln - dt);
      if (player.shootCd > 0) player.shootCd = Math.max(0, player.shootCd - dt);

      const left = keys.ArrowLeft || keys.KeyA || keys.GpLeft;
      const right = keys.ArrowRight || keys.KeyD || keys.GpRight;
      const up = keys.ArrowUp || keys.KeyW || keys.GpUp;
      const down = keys.ArrowDown || keys.KeyS || keys.GpDown;
      const jumpPress = justPressed.Space || justPressed.ArrowUp || justPressed.KeyW || justPressed.GpJump;
      const firePress = justPressed.KeyF || justPressed.GpFire || (cc.mode === "topdown" && justPressed.Space);
      const dashMult = (keys.ShiftLeft || keys.ShiftRight) ? Number(cc.run_multiplier || 1.4) : 1.0;
      const spd = Number(cc.speed || 260) * dashMult;

      if (cc.mode === "topdown") {
        let mx = (right ? 1 : 0) - (left ? 1 : 0);
        let my = (down ? 1 : 0) - (up ? 1 : 0);
        if (mx !== 0 || my !== 0) {
          const len = Math.hypot(mx, my);
          player.vx = (mx / len) * spd;
          player.vy = (my / len) * spd;
          player.facing = mx !== 0 ? Math.sign(mx) : player.facing;
          player._aimY = my / len;
          player._aimX = mx / len;
        } else {
          player.vx *= 0.72;
          player.vy *= 0.72;
        }
      } else {
        if (cc.mode === "runner") {
          player.vx = spd;
          player.facing = 1;
        } else {
          if (left && !right) { player.vx = -spd; player.facing = -1; }
          else if (right && !left) { player.vx = spd; player.facing = 1; }
          else { player.vx *= 0.72; }
        }
        const grav = Number(cc.gravity !== undefined ? cc.gravity : (sc.gravity || 980)) * Number(rb.gravity_scale !== undefined ? rb.gravity_scale : 1);
        player.vy += grav * dt;

        if (jumpPress && (player.onGround || (cc.double_jump && player.jumpsLeft > 0))) {
          player.vy = -Number(cc.jump_force || 510);
          if (!player.onGround) player.jumpsLeft--;
          else player.jumpsLeft = cc.double_jump ? 1 : 0;
          player.onGround = false;
          playSfx("jump");
          spawnParticles(tr.x + tr.w / 2, tr.y + tr.h, "#93c5fd", 6, 90);
        }
      }

      if (firePress && cc.can_shoot && player.shootCd <= 0) {
        player.shootCd = 0.22;
        const ax = (cc.mode === "topdown" && (player._aimX || player._aimY)) ? player._aimX : player.facing;
        const ay = (cc.mode === "topdown" && (player._aimX || player._aimY)) ? player._aimY : 0;
        rt.projectiles.push({
          x: tr.x + tr.w / 2, y: tr.y + tr.h / 2, w: 12, h: 8,
          vx: ax * 520, vy: ay * 520, friendly: true, damage: 1, life: 1.6, color: "#2563eb"
        });
        playSfx("shoot");
      }

      // Solid physics move X then Y
      const solids = rt.objects.filter(function (o) {
        return o.alive && o.id !== player.id && o.components.Collider && !o.components.Collider.is_trigger && o.tag !== "Enemy";
      });
      tr.x += player.vx * dt;
      for (let i = 0; i < solids.length; i++) {
        const s = solids[i];
        if (s.components.Collider.one_way) continue;
        const st = s.components.Transform;
        if (aabb(tr, st)) {
          if (player.vx > 0) tr.x = st.x - tr.w;
          else if (player.vx < 0) tr.x = st.x + st.w;
          player.vx = 0;
        }
      }

      const prevBottom = tr.y + tr.h;
      tr.y += player.vy * dt;
      player.onGround = false;
      for (let i = 0; i < solids.length; i++) {
        const s = solids[i];
        const st = s.components.Transform;
        const oneWay = s.components.Collider.one_way;
        if (oneWay) {
          if (player.vy >= 0 && prevBottom <= st.y + 8 && aabb(tr, st)) {
            tr.y = st.y - tr.h;
            player.vy = 0;
            player.onGround = true;
            player.jumpsLeft = 2;
          }
          continue;
        }
        if (aabb(tr, st)) {
          if (player.vy >= 0) {
            tr.y = st.y - tr.h;
            player.vy = 0;
            player.onGround = true;
            player.jumpsLeft = 2;
            if (platformDeltas[s.id]) {
              tr.x += platformDeltas[s.id].dx;
              tr.y += platformDeltas[s.id].dy;
            }
          } else if (player.vy < 0) {
            tr.y = st.y + st.h;
            player.vy = 0;
          }
        }
      }

      // World bounds & pit fall
      tr.x = Math.max(0, Math.min(sc.width - tr.w, tr.x));
      if (cc.mode !== "topdown" && tr.y > sc.height + 70) {
        damagePlayer(player.components.Health ? player.components.Health.current : 5);
      } else if (cc.mode === "topdown") {
        tr.y = Math.max(0, Math.min(sc.height - tr.h, tr.y));
      }
    }

    // Enemy AI + Spawners
    rt.objects.forEach(function (o) {
      if (!o.alive) return;

      // Animator spin/bob
      if (o.components.Animator && Number(o.components.Animator.spin_speed || 0) !== 0) {
        o.components.Transform.rotation = (Number(o.components.Transform.rotation || 0) + Number(o.components.Animator.spin_speed) * dt) % 360;
      }

      // Spawner
      if (o.components.Spawner) {
        const sp = o.components.Spawner;
        o.spawnTimer += dt;
        const aliveEnemies = rt.objects.filter(function (x) { return x.alive && x.tag === "Enemy"; }).length;
        if (o.spawnTimer >= Number(sp.interval || 4.0) && aliveEnemies < Number(sp.max_count || 4) + rt.initialEnemies) {
          o.spawnTimer = 0;
          const tr = o.components.Transform;
          rt.objects.push({
            id: "spawn_" + Math.random().toString(36).slice(2, 8),
            name: "Spawned Bot", tag: "Enemy", layer: "Gameplay", active: true, visible: true, alive: true,
            vx: 0, vy: 0, onGround: false, facing: 1, invuln: 0, shootCd: 0,
            spawnX: tr.x, spawnY: tr.y, wpIndex: 1, wpDir: 1,
            components: {
              Transform: { x: tr.x, y: tr.y, w: 34, h: 34, rotation: 0, scale_x: 1, scale_y: 1 },
              SpriteRenderer: { shape: "rect", color: "#dc2626", accent_color: "#fca5a5", opacity: 1, sorting_order: 4 },
              Rigidbody: { gravity_scale: (getScene().gravity === 0 ? 0 : 1) },
              Collider: { shape: "box", is_trigger: false },
              EnemyController: { ai_mode: "chase", patrol_speed: 95, patrol_range: 150, chase_range: 340, attack_damage: 1 },
              Health: { current: 2, maximum: 2, destroy_on_zero: true }
            }
          });
          spawnParticles(tr.x + 18, tr.y + 18, "#7c3aed", 10, 110);
        }
      }

      // Custom Script component
      if (o.components.Script && o.components.Script.enabled && o.components.Script.code) {
        try {
          const fn = new Function("api", o.components.Script.code);
          const api = {
            x: o.components.Transform.x, y: o.components.Transform.y,
            vx: o.vx, vy: o.vy, rotation: o.components.Transform.rotation || 0,
            dt: dt, time: rt.time, score: rt.score, keys: keys, vars: rt.vars,
            showToast: showToast, log: logMsg
          };
          fn(api);
          o.components.Transform.x = api.x; o.components.Transform.y = api.y;
          o.vx = api.vx; o.vy = api.vy;
          o.components.Transform.rotation = api.rotation;
        } catch (err) {
          o.components.Script.enabled = false;
          logMsg("Script Error (" + o.name + "): " + err.message);
        }
      }

      // Enemy controller AI
      if (o.tag === "Enemy" && o.components.EnemyController) {
        const ec = o.components.EnemyController;
        const et = o.components.Transform;
        const hp = o.components.Health;
        const isPhase2 = ec.ai_mode === "boss" && hp && hp.current <= hp.maximum * 0.5;
        const mult = isPhase2 ? Number(ec.phase_two_mult || 1.5) : 1.0;
        let spd = Number(ec.patrol_speed || 90) * mult;
        const distToPlayer = player ? Math.hypot(player.components.Transform.x - et.x, player.components.Transform.y - et.y) : 9999;
        const inRange = distToPlayer <= Number(ec.chase_range || 240);
        const los = player && inRange ? hasLineOfSight(et.x + et.w / 2, et.y + et.h / 2, player.components.Transform.x + 18, player.components.Transform.y + 20) : false;
        o._hasLos = los;

        if (ec.ai_mode === "flee" && hp && hp.current <= hp.maximum * Number(ec.flee_threshold || 0.35) && player) {
          const dir = Math.sign(et.x - player.components.Transform.x) || 1;
          et.x += dir * spd * 1.35 * dt;
        } else if ((ec.ai_mode === "chase" || ec.ai_mode === "boss") && inRange && los && player) {
          const dx = player.components.Transform.x - et.x;
          const dy = player.components.Transform.y - et.y;
          const d = Math.max(1, Math.hypot(dx, dy));
          et.x += (dx / d) * spd * dt;
          if (sc.gravity === 0) et.y += (dy / d) * spd * dt;
        } else if (ec.ai_mode !== "idle" && ec.ai_mode !== "turret" && spd > 0) {
          et.x += o.wpDir * spd * dt;
          if (Math.abs(et.x - o.spawnX) >= Number(ec.patrol_range || 120)) o.wpDir *= -1;
        }

        // Enemy turret / boss shooting
        if (Number(ec.shoot_interval || 0) > 0 && player && inRange) {
          o.shootCd += dt;
          const iv = Number(ec.shoot_interval) / mult;
          if (o.shootCd >= iv) {
            o.shootCd = 0;
            const dx = player.components.Transform.x - et.x;
            const dy = player.components.Transform.y - et.y;
            const d = Math.max(1, Math.hypot(dx, dy));
            rt.projectiles.push({
              x: et.x + et.w / 2, y: et.y + et.h / 2, w: 10, h: 10,
              vx: (dx / d) * 280, vy: (dy / d) * 280, friendly: false,
              damage: Number(ec.attack_damage || 1), life: 2.2, color: "#ef4444"
            });
          }
        }
      }
    });

    // Projectiles update
    for (let i = rt.projectiles.length - 1; i >= 0; i--) {
      const pr = rt.projectiles[i];
      pr.x += pr.vx * dt;
      pr.y += pr.vy * dt;
      pr.life -= dt;
      let remove = pr.life <= 0;

      for (let j = 0; j < rt.objects.length && !remove; j++) {
        const o = rt.objects[j];
        if (!o.alive) continue;
        const ot = o.components.Transform;
        if (!aabb(pr, ot)) continue;
        if (o.tag === "Ground" || o.tag === "Door") {
          remove = true;
          spawnParticles(pr.x, pr.y, pr.color, 4, 80);
        } else if (pr.friendly && o.tag === "Enemy") {
          remove = true;
          const hp = o.components.Health;
          if (hp) {
            hp.current -= pr.damage;
            spawnParticles(ot.x + ot.w / 2, ot.y + ot.h / 2, "#fb8c6c", 8, 120);
            if (hp.current <= 0) {
              o.alive = false;
              rt.score += 25;
              playSfx("explosion");
              runVisualEvents("on_object_destroyed", o, player);
            } else {
              playSfx("hit");
            }
          }
        } else if (!pr.friendly && o.tag === "Player") {
          remove = true;
          damagePlayer(pr.damage);
        }
      }
      if (remove) rt.projectiles.splice(i, 1);
    }

    // Player trigger & enemy interactions
    if (player) {
      const pt = player.components.Transform;
      rt.objects.forEach(function (o) {
        if (!o.alive || o.id === player.id) return;
        const ot = o.components.Transform;
        if (!aabb(pt, ot)) return;

        if (o.tag === "Collectible" && o.components.Collectible) {
          const col = o.components.Collectible;
          if (col.destroy_on_collect) o.alive = false;
          rt.combo = Math.min(5, rt.combo + (rt.comboTimer > 0 ? 1 : 0));
          rt.comboTimer = 2.6;
          rt.score += Number(col.score_value || 10) * rt.combo;
          if (Number(col.heal_value || 0) > 0 && player.components.Health) {
            player.components.Health.current = Math.min(player.components.Health.maximum, player.components.Health.current + Number(col.heal_value));
          }
          playSfx(col.sound || "coin");
          spawnParticles(ot.x + ot.w / 2, ot.y + ot.h / 2, "#f59e0b", 10, 140);
          runVisualEvents("on_trigger_enter", player, o);
        } else if (o.tag === "Hazard") {
          damagePlayer(1);
        } else if (o.tag === "Enemy") {
          // Mario stomp check
          if (player.vy > 80 && (pt.y + pt.h) < (ot.y + ot.h * 0.6) && sc.gravity > 0) {
            player.vy = -380;
            const hp = o.components.Health;
            if (hp) {
              hp.current -= 1;
              if (hp.current <= 0) { o.alive = false; rt.score += 25; }
            }
            playSfx("explosion");
            spawnParticles(ot.x + ot.w / 2, ot.y + ot.h / 2, "#fb8c6c", 12, 160);
          } else {
            damagePlayer(o.components.EnemyController ? Number(o.components.EnemyController.attack_damage || 1) : 1);
          }
        } else if (o.tag === "Checkpoint" && o.components.SavePoint) {
          if (!o.components.SavePoint.activated) {
            o.components.SavePoint.activated = true;
            rt.checkpoint = { x: ot.x, y: ot.y - pt.h + ot.h };
            if (o.components.SavePoint.heal_on_touch && player.components.Health) {
              player.components.Health.current = Math.min(player.components.Health.maximum, player.components.Health.current + 1);
            }
            playSfx("checkpoint");
            showToast("Checkpoint Activated!");
            spawnParticles(ot.x + ot.w / 2, ot.y + 10, "#0ea5e9", 14, 150);
          }
        } else if (o.components.TriggerZone) {
          const tz = o.components.TriggerZone;
          const key = "tz_" + o.id;
          if (tz.once && rt.firedOnce[key]) return;
          rt.firedOnce[key] = true;
          executeAction({ action: tz.event_action, target: tz.action_value, value: tz.action_value }, o);
        }
      });
    }

    // Rule-based global Win checks
    const winCond = sc.rules && sc.rules.win_condition;
    if (winCond === "collect_all" && rt.initialCoins > 0) {
      const left = rt.objects.filter(function (o) { return o.alive && o.tag === "Collectible" && (!o.components.Collectible || o.components.Collectible.heal_value === 0); }).length;
      if (left === 0) triggerEnd("WIN", "Collected ALL items! Score: " + rt.score);
    } else if (winCond === "eliminate_all" && rt.initialEnemies > 0) {
      const leftE = rt.objects.filter(function (o) { return o.alive && o.tag === "Enemy"; }).length;
      if (leftE === 0) triggerEnd("WIN", "All Enemies Eliminated! Score: " + rt.score);
    }

    runVisualEvents("on_update", player, null);

    // Particles update
    for (let i = rt.particles.length - 1; i >= 0; i--) {
      const p = rt.particles[i];
      p.x += p.vx * dt; p.y += p.vy * dt;
      p.life -= dt;
      if (p.life <= 0) rt.particles.splice(i, 1);
    }

    // Smooth camera follow
    if (player) {
      const vw = canvas.clientWidth, vh = canvas.clientHeight;
      const pt = player.components.Transform;
      const targetX = Math.max(0, Math.min(Math.max(0, sc.width - vw), pt.x + pt.w / 2 - vw / 2));
      const targetY = Math.max(0, Math.min(Math.max(0, sc.height - vh), pt.y + pt.h / 2 - vh / 2));
      rt.cam.x += (targetX - rt.cam.x) * 0.14;
      rt.cam.y += (targetY - rt.cam.y) * 0.14;
    }
    if (rt.cam.shake > 0) rt.cam.shake = Math.max(0, rt.cam.shake - dt * 28);

    for (const k in justPressed) delete justPressed[k];
  }

  // Rendering Engine
  function drawScene() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const cw = wrap.clientWidth, ch = wrap.clientHeight;
    if (canvas.width !== Math.floor(cw * dpr) || canvas.height !== Math.floor(ch * dpr)) {
      canvas.width = Math.max(1, Math.floor(cw * dpr));
      canvas.height = Math.max(1, Math.floor(ch * dpr));
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const sc = getScene();
    const grad = ctx.createLinearGradient(0, 0, 0, ch);
    grad.addColorStop(0, sc.bg_top || "#f8fafc");
    grad.addColorStop(1, sc.bg_bottom || "#e2e8f0");
    ctx.fillStyle = grad;
    ctx.fillRect(0, 0, cw, ch);

    const isPlaying = (mode === "PLAY" || mode === "PAUSE" || mode === "WIN" || mode === "LOSE");
    const camX = isPlaying && rt ? rt.cam.x + (rt.cam.shake ? (Math.random() - 0.5) * rt.cam.shake : 0) : camEdit.x;
    const camY = isPlaying && rt ? rt.cam.y + (rt.cam.shake ? (Math.random() - 0.5) * rt.cam.shake : 0) : camEdit.y;
    const scZoom = isPlaying ? 1.0 : zoom;

    ctx.save();
    ctx.scale(scZoom, scZoom);
    ctx.translate(-camX, -camY);

    // Editor grid & boundary
    if (!isPlaying && sc.show_grid !== false) {
      const g = Number(sc.grid_size || 32);
      ctx.strokeStyle = "rgba(148, 163, 184, 0.22)";
      ctx.lineWidth = 1;
      for (let gx = 0; gx <= sc.width; gx += g) {
        ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, sc.height); ctx.stroke();
      }
      for (let gy = 0; gy <= sc.height; gy += g) {
        ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(sc.width, gy); ctx.stroke();
      }
      ctx.strokeStyle = "#2563eb";
      ctx.setLineDash([6, 4]);
      ctx.strokeRect(0, 0, sc.width, sc.height);
      ctx.setLineDash([]);
    }

    const list = (isPlaying && rt ? rt.objects : sc.objects || []).slice().sort(function (a, b) {
      const sa = (a.components.SpriteRenderer && a.components.SpriteRenderer.sorting_order) || 0;
      const sb = (b.components.SpriteRenderer && b.components.SpriteRenderer.sorting_order) || 0;
      return sa - sb;
    });

    let draws = 0;
    const nowSec = performance.now() * 0.001;

    // Draw dynamic lights first (soft radial aura)
    list.forEach(function (o) {
      if ((isPlaying && !o.alive) || !o.visible || !o.components.Light) return;
      const tr = o.components.Transform;
      const lt = o.components.Light;
      const lx = tr.x + tr.w / 2, ly = tr.y + tr.h / 2;
      const r = Number(lt.range || 160);
      const rg = ctx.createRadialGradient(lx, ly, 4, lx, ly, r);
      rg.addColorStop(0, "rgba(251, 140, 108, " + (Number(lt.intensity || 0.6) * 0.45) + ")");
      rg.addColorStop(1, "rgba(251, 140, 108, 0)");
      ctx.fillStyle = rg;
      ctx.beginPath(); ctx.arc(lx, ly, r, 0, Math.PI * 2); ctx.fill();
      draws++;
    });

    // Draw entities
    list.forEach(function (o) {
      if ((isPlaying && !o.alive) || o.visible === false) return;
      const tr = o.components.Transform;
      let drawY = tr.y;
      if (o.components.Collectible && o.components.Collectible.float_bob) {
        drawY += Math.sin(nowSec * 3.5 + tr.x * 0.05) * 4;
      }
      if (o.invuln > 0 && Math.floor(nowSec * 16) % 2 === 0) return;

      // Ambient particles for ParticleEffect emitters
      if (isPlaying && o.components.ParticleEffect && Math.random() < 0.25) {
        spawnParticles(tr.x + tr.w / 2, tr.y + tr.h / 2, o.components.ParticleEffect.color || "#fb8c6c", 1, 70);
      }

      ctx.save();
      ctx.translate(tr.x + tr.w / 2, drawY + tr.h / 2);
      ctx.rotate((Number(tr.rotation || 0) * Math.PI) / 180);

      // 2.5D Isometric extrusion when scene.mode === "2.5D" or MeshRenderer attached
      if (sc.mode === "2.5D" || o.components.MeshRenderer) {
        const mr = o.components.MeshRenderer || {};
        const depth = Number(mr.depth_z || 18);
        const topCol = mr.top_color || "#93c5fd";
        const sideCol = mr.color || (o.components.SpriteRenderer ? o.components.SpriteRenderer.color : "#2563eb");
        // Top oblique face
        ctx.fillStyle = topCol;
        ctx.beginPath();
        ctx.moveTo(-tr.w / 2, -tr.h / 2);
        ctx.lineTo(-tr.w / 2 + depth * 0.55, -tr.h / 2 - depth * 0.45);
        ctx.lineTo(tr.w / 2 + depth * 0.55, -tr.h / 2 - depth * 0.45);
        ctx.lineTo(tr.w / 2, -tr.h / 2);
        ctx.closePath(); ctx.fill();
        // Right side oblique face
        ctx.fillStyle = sideCol;
        ctx.globalAlpha = 0.82;
        ctx.beginPath();
        ctx.moveTo(tr.w / 2, -tr.h / 2);
        ctx.lineTo(tr.w / 2 + depth * 0.55, -tr.h / 2 - depth * 0.45);
        ctx.lineTo(tr.w / 2 + depth * 0.55, tr.h / 2 - depth * 0.45);
        ctx.lineTo(tr.w / 2, tr.h / 2);
        ctx.closePath(); ctx.fill();
        ctx.globalAlpha = 1.0;
      }

      if (o.components.SpriteRenderer) {
        const sr = o.components.SpriteRenderer;
        ctx.globalAlpha = Number(sr.opacity !== undefined ? sr.opacity : 1);
        const img = sr.sprite_asset ? imageCache[sr.sprite_asset] : null;
        if (img && img.complete && img.naturalWidth > 0) {
          ctx.drawImage(img, -tr.w / 2, -tr.h / 2, tr.w, tr.h);
        } else if (sr.shape === "circle") {
          ctx.beginPath();
          ctx.arc(0, 0, Math.min(tr.w, tr.h) / 2, 0, Math.PI * 2);
          ctx.fillStyle = sr.color || "#f59e0b";
          ctx.fill();
          ctx.strokeStyle = sr.accent_color || "#ffffff";
          ctx.lineWidth = 2; ctx.stroke();
        } else if (sr.shape === "spike") {
          const spikes = Math.max(2, Math.round(tr.w / 14));
          const sw = tr.w / spikes;
          ctx.fillStyle = sr.color || "#ef4444";
          for (let k = 0; k < spikes; k++) {
            const sx = -tr.w / 2 + k * sw;
            ctx.beginPath();
            ctx.moveTo(sx, tr.h / 2);
            ctx.lineTo(sx + sw / 2, -tr.h / 2);
            ctx.lineTo(sx + sw, tr.h / 2);
            ctx.closePath(); ctx.fill();
          }
        } else if (sr.shape === "diamond") {
          ctx.beginPath();
          ctx.moveTo(0, -tr.h / 2); ctx.lineTo(tr.w / 2, 0);
          ctx.lineTo(0, tr.h / 2); ctx.lineTo(-tr.w / 2, 0);
          ctx.closePath();
          ctx.fillStyle = (o.components.SavePoint && o.components.SavePoint.activated) ? "#22c55e" : (sr.color || "#0ea5e9");
          ctx.fill();
        } else {
          ctx.fillStyle = sr.color || "#0b1528";
          ctx.beginPath();
          ctx.roundRect(-tr.w / 2, -tr.h / 2, tr.w, tr.h, sr.shape === "capsule" ? 10 : 5);
          ctx.fill();
          if (sr.accent_color) {
            ctx.strokeStyle = sr.accent_color;
            ctx.lineWidth = 1.5;
            ctx.stroke();
          }
        }
        if (sr.label_glyph) {
          ctx.fillStyle = "#ffffff";
          ctx.font = "700 13px sans-serif";
          ctx.textAlign = "center"; ctx.textBaseline = "middle";
          ctx.fillText(sr.label_glyph, 0, 1);
        }
      } else if (o.components.TextUI) {
        const tu = o.components.TextUI;
        ctx.fillStyle = tu.color || "#0f172a";
        ctx.font = "700 " + (tu.size || 16) + "px 'Space Grotesk', sans-serif";
        ctx.textAlign = "left"; ctx.textBaseline = "top";
        ctx.fillText(tu.text || "Label", -tr.w / 2, -tr.h / 2);
      } else if (o.components.ButtonUI) {
        const bu = o.components.ButtonUI;
        ctx.fillStyle = bu.bg_color || "#0b1528";
        ctx.beginPath(); ctx.roundRect(-tr.w / 2, -tr.h / 2, tr.w, tr.h, 8); ctx.fill();
        ctx.fillStyle = bu.text_color || "#ffffff";
        ctx.font = "700 12px 'Space Grotesk', sans-serif";
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(bu.label || "Button", 0, 0);
      } else if (!isPlaying) {
        ctx.strokeStyle = "#2563eb";
        ctx.setLineDash([4, 3]);
        ctx.strokeRect(-tr.w / 2, -tr.h / 2, tr.w, tr.h);
        ctx.fillStyle = "#2563eb";
        ctx.font = "700 10px monospace";
        ctx.textAlign = "center";
        ctx.fillText(o.tag, 0, 3);
      }

      // Debug Collider & AI LOS overlay
      if (showDebug && o.components.Collider) {
        ctx.strokeStyle = o.components.Collider.is_trigger ? "#f59e0b" : "#22c55e";
        ctx.lineWidth = 1.5;
        ctx.setLineDash([]);
        ctx.strokeRect(-tr.w / 2, -tr.h / 2, tr.w, tr.h);
      }
      ctx.restore();

      // Editor selection handles
      if (!isPlaying && o.id === selectedId) {
        ctx.save();
        ctx.strokeStyle = "#2563eb";
        ctx.lineWidth = 2;
        ctx.strokeRect(tr.x - 2, tr.y - 2, tr.w + 4, tr.h + 4);
        ctx.fillStyle = "#ffffff";
        ctx.strokeStyle = "#2563eb";
        [[tr.x, tr.y], [tr.x + tr.w, tr.y], [tr.x, tr.y + tr.h], [tr.x + tr.w, tr.y + tr.h]].forEach(function (pt) {
          ctx.fillRect(pt[0] - 4, pt[1] - 4, 8, 8);
          ctx.strokeRect(pt[0] - 4, pt[1] - 4, 8, 8);
        });
        ctx.restore();
      }
      draws++;
    });

    // Draw Projectiles & Particles
    if (isPlaying && rt) {
      rt.projectiles.forEach(function (pr) {
        ctx.fillStyle = pr.color;
        ctx.beginPath(); ctx.arc(pr.x, pr.y, 5, 0, Math.PI * 2); ctx.fill();
        draws++;
      });
      rt.particles.forEach(function (pt) {
        ctx.globalAlpha = Math.max(0, pt.life / pt.maxLife);
        ctx.fillStyle = pt.color;
        ctx.fillRect(pt.x - pt.size / 2, pt.y - pt.size / 2, pt.size, pt.size);
        ctx.globalAlpha = 1;
      });
    }

    // Alignment guides while dragging in Edit mode
    if (!isPlaying && dragState && dragState.guideX !== null) {
      ctx.strokeStyle = "#fb8c6c"; ctx.lineWidth = 1; ctx.setLineDash([4, 4]);
      ctx.beginPath(); ctx.moveTo(dragState.guideX, 0); ctx.lineTo(dragState.guideX, sc.height); ctx.stroke();
      ctx.setLineDash([]);
    }
    ctx.restore();

    // Rulers along top & left in Editor mode
    if (!isPlaying) {
      ctx.fillStyle = "rgba(255,255,255,0.9)";
      ctx.fillRect(0, 0, cw, 18);
      ctx.fillRect(0, 0, 20, ch);
      ctx.fillStyle = "#64748b";
      ctx.font = "600 9px monospace";
      for (let x = 0; x < cw; x += 80) ctx.fillText(Math.round(x / scZoom + camX), x + 22, 12);
      for (let y = 20; y < ch; y += 80) ctx.fillText(Math.round(y / scZoom + camY), 2, y + 10);
    }

    // HUD & Profiler sync
    if (isPlaying && rt) {
      hudBar.style.display = "flex";
      const p = rt.objects.find(function (o) { return o.tag === "Player"; });
      const curHp = p && p.components.Health ? p.components.Health.current : 0;
      const maxHp = p && p.components.Health ? p.components.Health.maximum : 5;
      document.getElementById("hudLevel").textContent = sc.name.toUpperCase();
      document.getElementById("hudScore").textContent = rt.score;
      const cmb = document.getElementById("hudCombo");
      if (rt.combo > 1) { cmb.style.display = "inline"; cmb.textContent = "x" + rt.combo; } else { cmb.style.display = "none"; }
      document.getElementById("hudHpFill").style.width = Math.max(0, Math.min(100, (curHp / Math.max(1, maxHp)) * 100)) + "%";
      document.getElementById("hudHpText").textContent = curHp + "/" + maxHp;
      document.getElementById("hudLives").innerHTML = "&#9829; " + rt.lives;
      document.getElementById("hudTimer").textContent = Math.ceil(rt.timerLeft) + "s";
      document.getElementById("hudObjectiveCard").textContent = "OBJECTIVE: " + String((sc.rules && sc.rules.win_condition) || "reach_goal").replace("_", " ").toUpperCase();
    } else {
      hudBar.style.display = "none";
    }

    if (showDebug) {
      document.getElementById("debugMetrics").textContent =
        "FPS: " + Math.round((rt && rt.fps) || 60) + " | Entities: " + list.length + " | Draws: " + draws;
      document.getElementById("debugVars").textContent = rt ? ("Vars: " + JSON.stringify(rt.vars)) : "Vars: Edit Mode";
    }
  }

  // Editor Canvas Pointer Interactions
  let dragState = null;
  function screenToWorld(clientX, clientY) {
    const r = canvas.getBoundingClientRect();
    return {
      x: (clientX - r.left) / zoom + camEdit.x,
      y: (clientY - r.top) / zoom + camEdit.y
    };
  }

  canvas.addEventListener("mousedown", function (e) {
    canvas.focus();
    const wp = screenToWorld(e.clientX, e.clientY);
    if (mode === "PLAY") {
      // Check clickable ButtonUI first, else fire projectile toward cursor
      const clickedBtn = (rt && rt.objects || []).find(function (o) {
        const t = o.components.Transform;
        return o.alive && o.components.ButtonUI && wp.x >= t.x && wp.x <= t.x + t.w && wp.y >= t.y && wp.y <= t.y + t.h;
      });
      if (clickedBtn) {
        executeAction({ action: clickedBtn.components.ButtonUI.click_action, value: clickedBtn.components.ButtonUI.action_value }, clickedBtn);
      } else if (rt) {
        const player = rt.objects.find(function (o) { return o.alive && o.tag === "Player"; });
        if (player && player.components.CharacterController && player.components.CharacterController.can_shoot) {
          const pt = player.components.Transform;
          const dx = wp.x + rt.cam.x - (pt.x + pt.w / 2);
          const dy = wp.y + rt.cam.y - (pt.y + pt.h / 2);
          const d = Math.max(1, Math.hypot(dx, dy));
          rt.projectiles.push({
            x: pt.x + pt.w / 2, y: pt.y + pt.h / 2, w: 12, h: 8,
            vx: (dx / d) * 520, vy: (dy / d) * 520, friendly: true, damage: 1, life: 1.6, color: "#2563eb"
          });
          playSfx("shoot");
        }
      }
      return;
    }

    const sc = getScene();
    const objs = sc.objects || [];
    // Check resize handle on selected
    if (selectedId && tool === "resize") {
      const sel = objs.find(function (o) { return o.id === selectedId; });
      if (sel) {
        const t = sel.components.Transform;
        if (Math.hypot(wp.x - (t.x + t.w), wp.y - (t.y + t.h)) < 16) {
          pushUndo();
          dragState = { kind: "resize", obj: sel, ox: wp.x, oy: wp.y, sw: t.w, sh: t.h, guideX: null };
          return;
        }
      }
    }

    let hit = null;
    for (let i = objs.length - 1; i >= 0; i--) {
      const t = objs[i].components.Transform;
      if (wp.x >= t.x && wp.x <= t.x + t.w && wp.y >= t.y && wp.y <= t.y + t.h) { hit = objs[i]; break; }
    }
    if (hit) {
      selectedId = hit.id;
      renderInspector();
      if (!hit.locked) {
        pushUndo();
        const t = hit.components.Transform;
        dragState = {
          kind: tool, obj: hit,
          ox: wp.x - t.x, oy: wp.y - t.y,
          sw: t.w, sh: t.h, srot: Number(t.rotation || 0), startX: wp.x, guideX: null
        };
      }
    } else {
      selectedId = null;
      renderInspector();
      dragState = { kind: "pan", sx: e.clientX, sy: e.clientY, cx: camEdit.x, cy: camEdit.y, guideX: null };
    }
  });

  window.addEventListener("mousemove", function (e) {
    if (!dragState || mode !== "EDIT") return;
    if (dragState.kind === "pan") {
      camEdit.x = Math.max(-100, dragState.cx - (e.clientX - dragState.sx) / zoom);
      camEdit.y = Math.max(-100, dragState.cy - (e.clientY - dragState.sy) / zoom);
      return;
    }
    const wp = screenToWorld(e.clientX, e.clientY);
    const t = dragState.obj.components.Transform;
    const sc = getScene();
    const g = sc.snap_to_grid !== false ? Number(sc.grid_size || 32) / 2 : 1;
    if (dragState.kind === "move") {
      let nx = Math.round((wp.x - dragState.ox) / g) * g;
      let ny = Math.round((wp.y - dragState.oy) / g) * g;
      dragState.guideX = null;
      (sc.objects || []).forEach(function (other) {
        if (other.id !== dragState.obj.id && Math.abs(other.components.Transform.x - nx) < 6) {
          nx = other.components.Transform.x;
          dragState.guideX = nx;
        }
      });
      t.x = nx; t.y = ny;
    } else if (dragState.kind === "resize") {
      t.w = Math.max(16, Math.round((wp.x - t.x) / 8) * 8);
      t.h = Math.max(16, Math.round((wp.y - t.y) / 8) * 8);
    } else if (dragState.kind === "rotate") {
      t.rotation = Math.round(dragState.srot + (wp.x - dragState.startX)) % 360;
    }
    renderInspector();
  });
  window.addEventListener("mouseup", function () {
    if (dragState) { dragState = null; saveDraft(); }
  });

  function renderInspector() {
    const list = (mode === "PLAY" && rt) ? rt.objects : (getScene().objects || []);
    const obj = list.find(function (o) { return o.id === selectedId; });
    if (!obj) {
      document.getElementById("inspTitle").textContent = "Live Inspector";
      document.getElementById("inspTagBadge").textContent = "";
      inspBody.innerHTML = '<div style="color:#64748b;">Click any object on the canvas to inspect or tweak values live (even during Play Mode!).</div>';
      return;
    }
    document.getElementById("inspTitle").textContent = obj.name;
    document.getElementById("inspTagBadge").textContent = obj.tag;
    const tr = obj.components.Transform;
    const sr = obj.components.SpriteRenderer || {};
    const cc = obj.components.CharacterController;
    const ec = obj.components.EnemyController;
    inspBody.innerHTML =
      '<div class="field"><label>Name</label><input id="iName" value="' + obj.name + '"></div>' +
      '<div class="field-row"><div class="field"><label>X</label><input id="iX" type="number" value="' + Math.round(tr.x) + '"></div>' +
      '<div class="field"><label>Y</label><input id="iY" type="number" value="' + Math.round(tr.y) + '"></div></div>' +
      '<div class="field-row"><div class="field"><label>Width</label><input id="iW" type="number" value="' + Math.round(tr.w) + '"></div>' +
      '<div class="field"><label>Height</label><input id="iH" type="number" value="' + Math.round(tr.h) + '"></div></div>' +
      '<div class="field-row"><div class="field"><label>Rot</label><input id="iRot" type="number" value="' + Math.round(tr.rotation || 0) + '"></div>' +
      '<div class="field"><label>Color</label><input id="iCol" type="color" value="' + (sr.color || "#2563eb") + '"></div></div>' +
      (cc ? '<div class="field-row"><div class="field"><label>Speed</label><input id="iSpd" type="number" value="' + cc.speed + '"></div><div class="field"><label>Jump</label><input id="iJmp" type="number" value="' + cc.jump_force + '"></div></div>' : '') +
      (ec ? '<div class="field"><label>Enemy Speed</label><input id="iESpd" type="number" value="' + ec.patrol_speed + '"></div>' : '');

    function bind(id, cb) {
      const el = document.getElementById(id);
      if (el) el.addEventListener("input", function () { cb(el.value); saveDraft(); });
    }
    bind("iName", function (v) { obj.name = v; });
    bind("iX", function (v) { tr.x = Number(v); });
    bind("iY", function (v) { tr.y = Number(v); });
    bind("iW", function (v) { tr.w = Math.max(8, Number(v)); });
    bind("iH", function (v) { tr.h = Math.max(8, Number(v)); });
    bind("iRot", function (v) { tr.rotation = Number(v); });
    bind("iCol", function (v) { if (obj.components.SpriteRenderer) obj.components.SpriteRenderer.color = v; });
    bind("iSpd", function (v) { if (cc) cc.speed = Number(v); });
    bind("iJmp", function (v) { if (cc) cc.jump_force = Number(v); });
    bind("iESpd", function (v) { if (ec) ec.patrol_speed = Number(v); });
  }

  // Toolbar Actions
  function setTool(t) {
    tool = t;
    document.getElementById("toolMove").classList.toggle("active", t === "move");
    document.getElementById("toolResize").classList.toggle("active", t === "resize");
    document.getElementById("toolRotate").classList.toggle("active", t === "rotate");
  }
  function stopGame() {
    mode = "EDIT";
    stopBgm();
    modal.classList.remove("show");
    document.getElementById("statusLeft").textContent = "Mode: EDITOR | Drag objects, resize corners, or press Play";
  }
  function togglePause() {
    if (mode === "PLAY") { mode = "PAUSE"; showToast("Paused"); }
    else if (mode === "PAUSE") { mode = "PLAY"; showToast("Resumed"); }
  }

  document.getElementById("btnPlay").onclick = function () {
    modal.classList.remove("show");
    ensureAudio();
    if (mode === "PAUSE") { mode = "PLAY"; }
    else { mode = "PLAY"; initRuntime(false); }
    canvas.focus();
    document.getElementById("statusLeft").textContent = "Mode: PLAYING | Controls: Arrows/WASD + Space + Shift + F/Click";
  };
  document.getElementById("btnPause").onclick = togglePause;
  document.getElementById("btnStep").onclick = function () {
    if (mode !== "PLAY" && mode !== "PAUSE") initRuntime(false);
    mode = "PAUSE";
    stepSimulation(1 / 60);
    showToast("Stepped 1 frame (16.7ms)");
  };
  document.getElementById("btnStop").onclick = stopGame;
  document.getElementById("btnRestart").onclick = function () { modal.classList.remove("show"); mode = "PLAY"; initRuntime(false); canvas.focus(); };
  document.getElementById("sceneSelect").onchange = function (e) {
    project.active_scene_id = e.target.value;
    selectedId = null;
    renderInspector();
    if (mode === "PLAY") initRuntime(false);
  };
  document.getElementById("toolMove").onclick = function () { setTool("move"); };
  document.getElementById("toolResize").onclick = function () { setTool("resize"); };
  document.getElementById("toolRotate").onclick = function () { setTool("rotate"); };
  document.getElementById("btnSnap").onclick = function (e) {
    const sc = getScene();
    sc.snap_to_grid = !sc.snap_to_grid;
    e.currentTarget.classList.toggle("active", sc.snap_to_grid);
  };
  document.getElementById("btnZoomIn").onclick = function () { zoom = Math.min(2.0, zoom + 0.15); document.getElementById("statusRight").textContent = "Scale: " + Math.round(zoom * 100) + "%"; };
  document.getElementById("btnZoomOut").onclick = function () { zoom = Math.max(0.5, zoom - 0.15); document.getElementById("statusRight").textContent = "Scale: " + Math.round(zoom * 100) + "%"; };
  document.getElementById("btnZoomReset").onclick = function () { zoom = 1.0; camEdit = { x: 0, y: 0 }; document.getElementById("statusRight").textContent = "Scale: 100%"; };
  document.getElementById("btnFocus").onclick = function () {
    const obj = (getScene().objects || []).find(function (o) { return o.id === selectedId; });
    if (obj) {
      camEdit.x = Math.max(0, obj.components.Transform.x - wrap.clientWidth * 0.4);
      camEdit.y = Math.max(0, obj.components.Transform.y - wrap.clientHeight * 0.4);
    }
  };
  document.getElementById("btnUndo").onclick = function () {
    if (!undoStack.length) return;
    redoStack.push(JSON.stringify(project));
    project = JSON.parse(undoStack.pop());
    renderInspector();
  };
  document.getElementById("btnRedo").onclick = function () {
    if (!redoStack.length) return;
    undoStack.push(JSON.stringify(project));
    project = JSON.parse(redoStack.pop());
    renderInspector();
  };
  document.getElementById("btnDup").onclick = function () {
    if (!selectedId) return;
    const sc = getScene();
    const o = sc.objects.find(function (x) { return x.id === selectedId; });
    if (!o) return;
    pushUndo();
    const c = JSON.parse(JSON.stringify(o));
    c.id = "obj_" + Math.random().toString(36).slice(2, 8);
    c.name += " Copy";
    c.components.Transform.x += 32; c.components.Transform.y += 32;
    sc.objects.push(c);
    selectedId = c.id;
    renderInspector(); saveDraft();
  };
  document.getElementById("btnDel").onclick = function () {
    if (!selectedId) return;
    pushUndo();
    const sc = getScene();
    sc.objects = sc.objects.filter(function (x) { return x.id !== selectedId; });
    selectedId = null;
    renderInspector(); saveDraft();
  };
  document.getElementById("btnDebug").onclick = function (e) {
    showDebug = !showDebug;
    e.currentTarget.classList.toggle("active", showDebug);
    document.getElementById("debugPanel").classList.toggle("show", showDebug);
  };
  document.getElementById("btnMobile").onclick = function (e) {
    showMobile = !showMobile;
    e.currentTarget.classList.toggle("active", showMobile);
    document.getElementById("mobilePad").classList.toggle("show", showMobile);
  };
  document.getElementById("btnAudio").onclick = function (e) {
    audioMuted = !audioMuted;
    e.currentTarget.textContent = audioMuted ? "Sound: OFF" : "Sound: ON";
    if (audioMuted) stopBgm(); else if (mode === "PLAY") startBgm();
  };
  document.getElementById("btnInspectorToggle").onclick = function () { inspDrawer.classList.toggle("hidden"); };
  document.getElementById("btnShot").onclick = function () {
    const a = document.createElement("a");
    a.download = (project.slug || "ck_game") + "_screenshot.png";
    a.href = canvas.toDataURL("image/png");
    a.click();
    showToast("Screenshot Saved!");
  };
  document.getElementById("btnSaveSlot").onclick = function () {
    if (!rt) return showToast("Start Play mode first to save progress!");
    localStorage.setItem("ck_save_slot_1_" + project.slug, JSON.stringify({ sceneId: project.active_scene_id, score: rt.score, lives: rt.lives, checkpoint: rt.checkpoint }));
    showToast("Progress Saved to Slot 1!");
  };
  document.getElementById("btnLoadSlot").onclick = function () {
    const raw = localStorage.getItem("ck_save_slot_1_" + project.slug);
    if (!raw) return showToast("No saved progress in Slot 1");
    const sv = JSON.parse(raw);
    project.active_scene_id = sv.sceneId;
    mode = "PLAY"; initRuntime(false);
    rt.score = sv.score; rt.lives = sv.lives; rt.checkpoint = sv.checkpoint;
    const p = rt.objects.find(function (o) { return o.tag === "Player"; });
    if (p) { p.components.Transform.x = sv.checkpoint.x; p.components.Transform.y = sv.checkpoint.y; }
    showToast("Loaded Save Slot 1!");
  };
  document.getElementById("btnCopyJson").onclick = function () {
    const txt = JSON.stringify(project, null, 2);
    if (navigator.clipboard) navigator.clipboard.writeText(txt).catch(function () {});
    showToast("Copied Project JSON to Clipboard!");
  };
  document.getElementById("btnExportHtml").onclick = function () {
    let html = document.documentElement.outerHTML;
    const blob = new Blob([html], { type: "text/html" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = (project.slug || "ck_game") + "_playable.html";
    a.click();
    showToast("Exported Playable HTML5 Game!");
  };

  // Quick-add palette objects
  const quickSpecs = {
    platform: { tag: "Ground", w: 180, h: 26, color: "#0b1528", shape: "rect", comps: { Rigidbody: { is_static: true, gravity_scale: 0 }, Collider: { shape: "box", is_trigger: false } } },
    moving_platform: { tag: "Ground", w: 140, h: 22, color: "#1d4ed8", shape: "rect", comps: { Rigidbody: { is_kinematic: true, gravity_scale: 0 }, Collider: { shape: "box" }, Waypoint: { points: [[0,0],[160,0]], loop: true, move_speed: 85 } } },
    one_way_platform: { tag: "Ground", w: 150, h: 18, color: "#475569", shape: "rect", comps: { Rigidbody: { is_static: true, gravity_scale: 0 }, Collider: { shape: "box", one_way: true } } },
    player: { tag: "Player", w: 36, h: 46, color: "#2563eb", shape: "capsule", comps: { Rigidbody: { is_static: false, gravity_scale: 1 }, Collider: { shape: "box" }, CharacterController: { mode: "platformer", speed: 260, jump_force: 510, double_jump: true, can_shoot: true }, Health: { current: 5, maximum: 5 } } },
    enemy: { tag: "Enemy", w: 38, h: 42, color: "#dc2626", shape: "rect", comps: { Rigidbody: { is_static: false, gravity_scale: 1 }, Collider: { shape: "box" }, EnemyController: { ai_mode: "patrol", patrol_speed: 95, patrol_range: 130, chase_range: 240, attack_damage: 1 }, Health: { current: 2, maximum: 2 } } },
    coin: { tag: "Collectible", w: 26, h: 26, color: "#f59e0b", shape: "circle", comps: { Collider: { shape: "circle", is_trigger: true }, Collectible: { score_value: 10, sound: "coin", destroy_on_collect: true, float_bob: true } } },
    medkit: { tag: "Collectible", w: 28, h: 28, color: "#16a34a", shape: "rect", comps: { Collider: { shape: "box", is_trigger: true }, Collectible: { score_value: 5, heal_value: 2, destroy_on_collect: true } } },
    hazard: { tag: "Hazard", w: 48, h: 24, color: "#ef4444", shape: "spike", comps: { Collider: { shape: "box", is_trigger: true } } },
    checkpoint: { tag: "Checkpoint", w: 30, h: 54, color: "#0ea5e9", shape: "diamond", comps: { Collider: { shape: "box", is_trigger: true }, SavePoint: { save_slot: "cp", heal_on_touch: true } } },
    trigger: { tag: "Trigger", w: 44, h: 44, color: "#8b5cf6", shape: "diamond", comps: { Collider: { shape: "box", is_trigger: true }, TriggerZone: { target_tag: "Player", event_action: "open_door", once: true } } },
    door: { tag: "Door", w: 32, h: 96, color: "#4f46e5", shape: "door", comps: { Rigidbody: { is_static: true }, Collider: { shape: "box" } } },
    goal: { tag: "Goal", w: 46, h: 68, color: "#fb8c6c", shape: "door", comps: { Collider: { shape: "box", is_trigger: true }, TriggerZone: { target_tag: "Player", event_action: "win_game", once: true } } },
    light: { tag: "Light", w: 28, h: 28, color: "#fb8c6c", shape: "circle", comps: { Light: { light_type: "point", color: "#fb8c6c", intensity: 0.75, range: 180 } } },
    particles: { tag: "Default", w: 28, h: 28, color: "#fb8c6c", shape: "star", comps: { ParticleEffect: { preset: "sparkle", color: "#fb8c6c" } } },
    text: { tag: "UI", w: 200, h: 30, color: "#0f172a", shape: "rect", comps: { TextUI: { text: "New Label", size: 17, color: "#0f172a" } } }
  };

  document.querySelectorAll("[data-add]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const kind = btn.getAttribute("data-add");
      const spec = quickSpecs[kind];
      if (!spec) return;
      pushUndo();
      const sc = getScene();
      const obj = {
        id: "obj_" + Math.random().toString(36).slice(2, 8),
        name: kind.charAt(0).toUpperCase() + kind.slice(1).replace("_", " "),
        obj_type: kind, tag: spec.tag, layer: "Gameplay", active: true, visible: true, locked: false,
        components: Object.assign({
          Transform: { x: Math.round(camEdit.x + 260), y: Math.round(camEdit.y + 220), w: spec.w, h: spec.h, rotation: 0, scale_x: 1, scale_y: 1 },
          SpriteRenderer: { shape: spec.shape, color: spec.color, accent_color: "#e2e8f0", opacity: 1, sorting_order: 3 }
        }, JSON.parse(JSON.stringify(spec.comps)))
      };
      if (kind === "light" || kind === "particles" || kind === "text") delete obj.components.SpriteRenderer;
      sc.objects.push(obj);
      selectedId = obj.id;
      renderInspector(); saveDraft();
    });
  });

  if (IS_STANDALONE) {
    document.getElementById("modalTitle").textContent = project.name || "CK Game";
    document.getElementById("modalDesc").textContent = "Built with CK Labs Game Lab Engine. Controls: Arrow Keys / WASD to Move, Space to Jump, F or Click to Shoot.";
    const acts = document.getElementById("modalActions");
    const sb = document.createElement("button");
    sb.className = "btn play"; sb.textContent = "Start Game";
    sb.onclick = function () { modal.classList.remove("show"); mode = "PLAY"; ensureAudio(); initRuntime(false); canvas.focus(); };
    acts.appendChild(sb);
    modal.classList.add("show");
  }

  let lastFrame = performance.now();
  function loop(now) {
    const dt = Math.min(0.033, Math.max(0.001, (now - lastFrame) / 1000));
    lastFrame = now;
    if (mode === "PLAY" && rt) {
      rt.frameMs = dt * 1000;
      rt.fps = rt.fps * 0.9 + (1 / dt) * 0.1;
      stepSimulation(dt);
    }
    drawScene();
    requestAnimationFrame(loop);
  }
  requestAnimationFrame(loop);
})();
</script>
</body>
</html>
"""


def _is_3d_project(project: Dict[str, Any]) -> bool:
    if str(project.get("mode", "")).upper() == "3D":
        return True
    sc = get_active_scene(project)
    return str(sc.get("mode", "")).upper() == "3D"


def build_engine_html(project: Dict[str, Any], standalone: bool = False) -> str:
    """Build complete HTML5 Interactive Scene Editor + Playable Engine page (3D or 2D)."""
    if _is_3d_project(project):
        return build_3d_engine_html(project, standalone=standalone)
    safe_json = json.dumps(project).replace("<", "\\u003c")
    return (
        _ENGINE_HTML_TEMPLATE.replace("__PROJECT_JSON__", safe_json)
        .replace("__STANDALONE_FLAG__", "true" if standalone else "false")
    )


def render_game_lab_viewport(project: Dict[str, Any], height: int = 640) -> None:
    """Render the interactive 60fps Game Lab Engine viewport inside Streamlit."""
    html = build_engine_html(project, standalone=False)
    components.html(html, height=height, scrolling=False)


def export_playable_html(project: Dict[str, Any]) -> str:
    """Generate a self-contained standalone playable HTML5 game file."""
    return build_engine_html(project, standalone=True)


def save_exported_build(project: Dict[str, Any], root_dir: Path = PROJECTS_ROOT) -> Path:
    """Write standalone playable HTML5 build into data/game_projects/<slug>/builds/."""
    slug = project.get("slug") or slugify(project.get("name", "game"))
    builds_dir = Path(root_dir) / slug / "builds"
    builds_dir.mkdir(parents=True, exist_ok=True)
    out_path = builds_dir / f"{slug}_playable.html"
    out_path.write_text(export_playable_html(project), encoding="utf-8")
    return out_path
