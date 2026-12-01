"""
Chandu AI Lab — OLAP Data Warehouse & 3D Multidimensional Cube Page
===================================================================
Interactive OLAP analytics workspace featuring:
  - 3D Isometric Multidimensional Cube (styled after the classic OLAP cube
    with Gold X-slice, Emerald Y-slice, and Orange intersection cell)
  - All 5 OLAP Operations: Roll-up, Drill-down, Slice, Dice, Pivot (Rotate)
  - Feature × Memory/Data Layer × Time analysis
  - Star Schema Warehouse Explorer & Live ETL Pipeline
"""

from __future__ import annotations

import json
import streamlit as st
import streamlit.components.v1 as components

from core.olap_warehouse import (
    DIMENSION_LABELS,
    FEATURE_HIERARCHY,
    MEASURE_CONFIG,
    MEMORY_HIERARCHY,
    OLAPCube,
    PRESET_WAREHOUSE_QUERIES,
    TIME_HIERARCHY,
    get_disk_memory_footprint,
    get_live_process_metrics,
    get_warehouse_summary,
    log_feature_access,
    query_warehouse_table,
    run_analytical_sql,
    run_etl,
)


def _render_isometric_olap_cube(
    df,
    y_dim: str,
    x_dim: str,
    z_dim: str,
    measure_label: str,
    light_mode: bool = False,
) -> None:
    """
    True Interactive 3D Animated OLAP Cube Studio (60fps HTML5 3D Perspective Engine).
    Performs REAL client-side OLAP aggregations over live Chandu AI Lab warehouse rows
    with physical 3D animations for all 5 OLAP operations:
      - Roll-up    : Voxels physically converge & merge into higher-level summary blocks
      - Drill-down : Summary blocks physically split & expand into detailed child voxels
      - Slice      : Selected 2D plane physically slides out of the 3D cube like a drawer
      - Dice       : Focused sub-cube detaches & zooms forward while outer cells recede
      - Pivot      : Entire 3D cube smoothly rotates 90° and swaps its 3 dimensions live
    """
    cols = [
        "year",
        "quarter",
        "month_label",
        "date",
        "feature_category",
        "feature_name",
        "memory_tier",
        "memory_layer",
        "action_type",
        "model_or_engine",
        "access_count",
        "memory_kb",
        "duration_sec",
        "success_pct",
    ]
    safe_df = df[[c for c in cols if c in df.columns]].copy()
    for c in safe_df.columns:
        if c not in ("access_count", "memory_kb", "duration_sec", "success_pct"):
            safe_df[c] = safe_df[c].astype(str)
    records = safe_df.to_dict(orient="records")

    payload = {
        "records": records,
        "initY": y_dim,
        "initX": x_dim,
        "initZ": z_dim,
        "measure": measure_label,
        "dimLabels": DIMENSION_LABELS,
        "lightMode": light_mode,
    }

    bg = "#f8fafc" if light_mode else "#0b0f19"
    card_bg = "#ffffff" if light_mode else "#141b2b"
    border = "#d6dde8" if light_mode else "#243047"
    text_main = "#0f172a" if light_mode else "#e8eaed"
    text_sub = "#475569" if light_mode else "#9aa0a6"
    btn_bg = "#eef2f7" if light_mode else "#1c263b"
    btn_hover = "#dde5f0" if light_mode else "#273552"

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8" />
    <style>
      * {{ box-sizing: border-box; margin: 0; padding: 0; font-family: 'DM Sans', 'Segoe UI', sans-serif; }}
      body {{ background: {bg}; color: {text_main}; overflow: hidden; }}
      .wrap {{
        display: grid;
        grid-template-columns: 1.72fr 1fr;
        gap: 14px;
        padding: 14px;
        background: {bg};
        border: 1px solid {border};
        border-radius: 16px;
        height: 620px;
      }}
      @media (max-width: 840px) {{
        .wrap {{ grid-template-columns: 1fr; height: auto; }}
      }}
      .stage-col {{
        display: flex;
        flex-direction: column;
        gap: 9px;
        min-width: 0;
      }}
      .op-bar {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        justify-content: space-between;
        gap: 6px;
        background: {card_bg};
        border: 1px solid {border};
        border-radius: 12px;
        padding: 8px 10px;
      }}
      .btn-row {{ display: flex; gap: 6px; flex-wrap: wrap; align-items: center; }}
      .op-btn {{
        background: {btn_bg};
        color: {text_main};
        border: 1px solid {border};
        border-radius: 8px;
        padding: 6px 11px;
        font-size: 11.5px;
        font-weight: 700;
        cursor: pointer;
        transition: all 0.15s ease;
      }}
      .op-btn:hover {{ background: {btn_hover}; border-color: #60a5fa; transform: translateY(-1px); }}
      .op-btn.active {{
        background: rgba(242, 106, 33, 0.22);
        border-color: #f26a21;
        color: #ff9f66;
      }}
      .op-btn.blue.active {{
        background: rgba(26, 115, 232, 0.24);
        border-color: #3b82f6;
        color: #60a5fa;
      }}
      .slider-wrap {{
        display: flex;
        align-items: center;
        gap: 7px;
        font-size: 11px;
        color: {text_sub};
        font-weight: 600;
      }}
      .slider-wrap input[type=range] {{
        width: 82px;
        accent-color: #f3c63f;
        cursor: pointer;
      }}
      .canvas-box {{
        position: relative;
        flex: 1;
        background: radial-gradient(circle at 50% 45%, {"#ffffff" if light_mode else "#162238"} 0%, {bg} 80%);
        border: 1px solid {border};
        border-radius: 14px;
        overflow: hidden;
      }}
      canvas {{ width: 100%; height: 100%; display: block; cursor: grab; }}
      canvas:active {{ cursor: grabbing; }}
      .op-banner {{
        position: absolute;
        top: 10px;
        left: 12px;
        right: 12px;
        display: flex;
        justify-content: space-between;
        align-items: center;
        pointer-events: none;
      }}
      .op-pill {{
        font-size: 11px;
        font-weight: 700;
        color: #fde047;
        background: rgba(11, 15, 25, 0.82);
        border: 1px solid rgba(243, 198, 63, 0.45);
        padding: 5px 11px;
        border-radius: 99px;
      }}
      .level-pill {{
        font-size: 10.5px;
        font-weight: 600;
        color: #93c5fd;
        background: rgba(11, 15, 25, 0.82);
        border: 1px solid rgba(59, 130, 246, 0.4);
        padding: 4px 10px;
        border-radius: 99px;
      }}
      .hint {{
        position: absolute;
        bottom: 10px;
        left: 12px;
        font-size: 11px;
        color: {text_sub};
        background: {"rgba(255,255,255,0.85)" if light_mode else "rgba(11,15,25,0.78)"};
        border: 1px solid {border};
        padding: 4px 10px;
        border-radius: 99px;
        pointer-events: none;
      }}
      .side-panel {{
        background: {card_bg};
        border: 1px solid {border};
        border-radius: 14px;
        padding: 15px;
        display: flex;
        flex-direction: column;
        gap: 11px;
        overflow-y: auto;
      }}
      .badge {{
        display: inline-block;
        font-size: 10.5px;
        font-weight: 700;
        letter-spacing: 0.7px;
        text-transform: uppercase;
        padding: 3px 9px;
        border-radius: 99px;
        background: rgba(74, 222, 128, 0.15);
        color: #4ade80;
        width: fit-content;
      }}
      .title {{ font-size: 15px; font-weight: 700; color: {text_main}; }}
      .sub {{ font-size: 11.8px; color: {text_sub}; line-height: 1.45; }}
      .legend {{ display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }}
      .leg-item {{ display: flex; align-items: center; gap: 7px; font-size: 11.5px; color: {text_sub}; }}
      .swatch {{ width: 12px; height: 12px; border-radius: 3px; flex-shrink: 0; }}
      .inspector {{
        background: rgba(26, 115, 232, 0.08);
        border: 1px solid {border};
        border-radius: 12px;
        padding: 12px;
      }}
      .insp-head {{
        display: flex;
        justify-content: space-between;
        font-size: 10.5px;
        text-transform: uppercase;
        letter-spacing: 0.7px;
        color: #60a5fa;
        font-weight: 700;
        margin-bottom: 6px;
      }}
      .insp-coords {{ font-size: 12.5px; font-weight: 700; margin-bottom: 10px; color: {text_main}; line-height: 1.4; }}
      .metrics {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }}
      .m-box {{ background: {bg}; border: 1px solid {border}; border-radius: 8px; padding: 8px 10px; }}
      .m-lbl {{ font-size: 10px; text-transform: uppercase; color: {text_sub}; letter-spacing: 0.5px; }}
      .m-val {{ font-size: 16px; font-weight: 700; color: {text_main}; margin-top: 2px; }}
      .log-box {{
        background: {bg};
        border: 1px solid {border};
        border-radius: 10px;
        padding: 10px;
        font-size: 11px;
        color: {text_sub};
        line-height: 1.5;
      }}
      .log-box b {{ color: {text_main}; }}
    </style>
    </head>
    <body>
      <div class="wrap">
        <div class="stage-col">
          <!-- OLAP OPERATIONS ANIMATION BAR -->
          <div class="op-bar">
            <div class="btn-row">
              <button class="op-btn" id="btnRollup" title="Zoom Out / Merge Voxels">▲ Roll-up</button>
              <button class="op-btn" id="btnDrilldown" title="Zoom In / Split Voxels">▼ Drill-down</button>
              <button class="op-btn" id="btnSlice" title="Slide Out One Dimension Plane">▭ Slice</button>
              <button class="op-btn" id="btnDice" title="Extract 2x2x2 Sub-Cube">◫ Dice</button>
              <button class="op-btn" id="btnPivot" title="Rotate Cube 90° & Swap Axes">↻ Pivot</button>
              <button class="op-btn" id="btnReset" title="Reassemble Full Cube">⟲ Reset</button>
            </div>
            <div class="btn-row">
              <button class="op-btn blue active" id="btnSpin">Auto-Spin</button>
              <div class="slider-wrap">
                <span>Explode</span>
                <input type="range" id="explodeSlider" min="0" max="100" value="15" />
              </div>
            </div>
          </div>

          <div class="canvas-box">
            <canvas id="cubeCanvas"></canvas>
            <div class="op-banner">
              <div class="op-pill" id="opPill">LIVE 3D CUBE • Ready</div>
              <div class="level-pill" id="levelPill">Y × X × Z</div>
            </div>
            <div class="hint">Drag to orbit 360° • Scroll to zoom • Click any 3D voxel to Slice/Focus</div>
          </div>
        </div>

        <div class="side-panel">
          <span class="badge">● REAL-TIME 3D OLAP ENGINE</span>
          <div class="title">Live Animated OLAP Operations</div>
          <div class="sub">
            Every button runs a <b>real OLAP query</b> on your live Chandu AI Lab data
            and physically animates the 3D voxels — merging on <b>Roll-up</b>, splitting on
            <b>Drill-down</b>, sliding planes out on <b>Slice</b>, extracting sub-cubes on <b>Dice</b>,
            and rotating axes on <b>Pivot</b>.
          </div>

          <div class="legend">
            <div class="leg-item"><span class="swatch" style="background:#f26a21;"></span>Dice / Active Cell</div>
            <div class="leg-item"><span class="swatch" style="background:#47b580;"></span>Y-Axis Slice</div>
            <div class="leg-item"><span class="swatch" style="background:#efc033;"></span>X-Axis Slice</div>
            <div class="leg-item"><span class="swatch" style="background:#235a94;"></span>Populated Data</div>
          </div>

          <div class="inspector">
            <div class="insp-head">
              <span>Live Voxel Inspector</span>
              <span id="inspMode">LIVE</span>
            </div>
            <div class="insp-coords" id="inspCoords">Hover or click any 3D voxel...</div>
            <div class="metrics">
              <div class="m-box"><div class="m-lbl">{measure_label}</div><div class="m-val" id="mPrimary">—</div></div>
              <div class="m-box"><div class="m-lbl">Accesses</div><div class="m-val" id="mAccesses">—</div></div>
              <div class="m-box"><div class="m-lbl">Memory (KB)</div><div class="m-val" id="mMem">—</div></div>
              <div class="m-box"><div class="m-lbl">Success %</div><div class="m-val" id="mSucc">—</div></div>
            </div>
          </div>

          <div class="log-box" id="opLog">
            <b>Operation Effect:</b><br/>
            Click <b>▲ Roll-up</b>, <b>▼ Drill-down</b>, <b>▭ Slice</b>, <b>◫ Dice</b>, or <b>↻ Pivot</b> above to watch the 3D cube transform live!
          </div>
        </div>
      </div>

      <script>
        const PAYLOAD = {json.dumps(payload)};
        const RECORDS = PAYLOAD.records || [];
        const DIM_LABELS = PAYLOAD.dimLabels || {{}};
        const MEASURE = PAYLOAD.measure || "Access Count";

        const canvas = document.getElementById("cubeCanvas");
        const ctx = canvas.getContext("2d");

        // Hierarchies for real Roll-up / Drill-down
        const FEAT_HIER = ["feature_category", "feature_name", "action_type"];
        const MEM_HIER  = ["memory_tier", "memory_layer", "model_or_engine"];
        const TIME_HIER = ["year", "quarter", "month_label", "date"];

        let featLevel = Math.max(0, FEAT_HIER.indexOf(PAYLOAD.initY));
        let memLevel  = Math.max(0, MEM_HIER.indexOf(PAYLOAD.initX));
        let timeLevel = Math.max(0, TIME_HIER.indexOf(PAYLOAD.initZ));
        if (FEAT_HIER.indexOf(PAYLOAD.initY) === -1) featLevel = 1;
        if (MEM_HIER.indexOf(PAYLOAD.initX) === -1) memLevel = 1;
        if (TIME_HIER.indexOf(PAYLOAD.initZ) === -1) timeLevel = 2;

        // Current axis assignment (can be rotated by Pivot)
        let axisOrder = ["feat", "mem", "time"]; // [Y, X, Z]

        function getDimName(slot) {{
          if (slot === "feat") return FEAT_HIER[featLevel];
          if (slot === "mem")  return MEM_HIER[memLevel];
          return TIME_HIER[timeLevel];
        }}

        // Operation state
        let opMode = "normal"; // normal | slice | dice
        let sliceIndexY = 0;
        let activeKey = "";
        let animPulse = 0.0;       // 0..1 burst/merge transition wave
        let animDirection = 1;     // +1 drill-down burst, -1 roll-up implode

        // 3D Camera State
        let yaw = -0.62, pitch = 0.40, zoom = 1.02;
        let targetYaw = yaw, targetPitch = pitch, targetZoom = zoom;
        let explode = 0.15;
        let autoSpin = true;
        let timeTick = 0;

        // Pointer State
        let isDragging = false, dragMoved = false, lastMX = 0, lastMY = 0;
        let mouseX = -9999, mouseY = -9999;
        let hoveredVoxel = null;

        // Live Aggregated Cube State
        let yDim = "", xDim = "", zDim = "";
        let yLabels = [], xLabels = [], zLabels = [];
        let voxels = []; // each voxel has animated position (ax,ay,az), target (tx,ty,tz), animated scale (as,ts), alpha (aa,ta)

        function shortLbl(s, n = 10) {{
          const t = String(s || "");
          return t.length > n ? t.slice(0, n - 1) + "…" : t;
        }}

        function computeMeasure(acc) {{
          if (MEASURE === "Access Count") return acc.accesses;
          if (MEASURE === "Memory / Data (KB)") return Math.round(acc.memory_kb * 10) / 10;
          if (MEASURE === "Total Duration (s)") return Math.round(acc.duration_sec * 10) / 10;
          if (MEASURE === "Avg Duration (s)") return acc.count ? Math.round((acc.duration_sec / acc.count) * 100) / 100 : 0;
          if (MEASURE === "Success Rate (%)") return acc.count ? Math.round((acc.success_sum / acc.count) * 10) / 10 : 0;
          return acc.accesses;
        }}

        function rebuildCube(reasonText, burstDir = 0) {{
          yDim = getDimName(axisOrder[0]);
          xDim = getDimName(axisOrder[1]);
          zDim = getDimName(axisOrder[2]);

          function topLabels(dim, maxN = 4) {{
            const counts = {{}};
            for (const r of RECORDS) {{
              const v = String(r[dim] ?? "N/A");
              counts[v] = (counts[v] || 0) + (Number(r.access_count) || 1);
            }}
            const keys = Object.keys(counts);
            if (TIME_HIER.includes(dim)) {{
              keys.sort();
              return keys.slice(-maxN);
            }}
            keys.sort((a, b) => counts[b] - counts[a]);
            return keys.slice(0, maxN);
          }}

          yLabels = topLabels(yDim, 4);
          xLabels = topLabels(xDim, 4);
          zLabels = topLabels(zDim, 4);

          if (!yLabels.length) yLabels = ["No Data"];
          if (!xLabels.length) xLabels = ["No Data"];
          if (!zLabels.length) zLabels = ["No Data"];

          // Aggregate real records into cells
          const cellMap = {{}};
          for (const r of RECORDS) {{
            const yv = String(r[yDim] ?? "");
            const xv = String(r[xDim] ?? "");
            const zv = String(r[zDim] ?? "");
            if (!yLabels.includes(yv) || !xLabels.includes(xv) || !zLabels.includes(zv)) continue;
            const k = `${{yv}}|${{xv}}|${{zv}}`;
            if (!cellMap[k]) {{
              cellMap[k] = {{ accesses: 0, memory_kb: 0, duration_sec: 0, success_sum: 0, count: 0 }};
            }}
            const c = cellMap[k];
            c.accesses += Number(r.access_count) || 1;
            c.memory_kb += Number(r.memory_kb) || 0;
            c.duration_sec += Number(r.duration_sec) || 0;
            c.success_sum += Number(r.success_pct) || 100;
            c.count += 1;
          }}

          // Find highest populated voxel
          let bestKey = "", bestVal = -1, populatedCount = 0;
          for (const [k, c] of Object.entries(cellMap)) {{
            c.value = computeMeasure(c);
            c.memory_kb = Math.round(c.memory_kb * 10) / 10;
            c.success_pct = c.count ? Math.round((c.success_sum / c.count) * 10) / 10 : 100;
            if (c.value > 0) populatedCount++;
            if (c.value > bestVal) {{ bestVal = c.value; bestKey = k; }}
          }}
          if (!activeKey || !cellMap[activeKey]) activeKey = bestKey;
          if (sliceIndexY >= yLabels.length) sliceIndexY = 0;

          // Build animated 3D voxel objects
          const nx = xLabels.length, ny = yLabels.length, nz = zLabels.length;
          const prevMap = {{}};
          for (const v of voxels) prevMap[v.key] = v;

          const nextVoxels = [];
          for (let ix = 0; ix < nx; ix++) {{
            for (let iy = 0; iy < ny; iy++) {{
              for (let iz = 0; iz < nz; iz++) {{
                const yLbl = yLabels[iy], xLbl = xLabels[ix], zLbl = zLabels[iz];
                const key = `${{yLbl}}|${{xLbl}}|${{zLbl}}`;
                const info = cellMap[key] || null;
                const old = prevMap[key];

                // Start from center on drill-down burst, or wide on roll-up merge
                const startFactor = burstDir > 0 ? 0.15 : (burstDir < 0 ? 1.85 : 1.0);
                nextVoxels.push({{
                  ix, iy, iz, xLbl, yLbl, zLbl, key, info,
                  ax: old ? old.ax : (ix - (nx - 1) * 0.5) * startFactor,
                  ay: old ? old.ay : (iy - (ny - 1) * 0.5) * startFactor,
                  az: old ? old.az : ((nz - 1 - iz) - (nz - 1) * 0.5) * startFactor,
                  as: old ? old.as : (burstDir !== 0 ? 0.2 : 1.0),
                  aa: old ? old.aa : 0.2,
                }});
              }}
            }}
          }}
          voxels = nextVoxels;

          if (burstDir !== 0) {{
            animPulse = 1.0;
            animDirection = burstDir;
          }}

          const yName = DIM_LABELS[yDim] || yDim;
          const xName = DIM_LABELS[xDim] || xDim;
          const zName = DIM_LABELS[zDim] || zDim;
          document.getElementById("levelPill").textContent = `${{yName}} × ${{xName}} × ${{zName}}`;
          document.getElementById("opPill").textContent = `${{reasonText}} (${{populatedCount}} active cells)`;

          const topV = voxels.find(v => v.key === activeKey) || voxels[0];
          if (topV) updateInspector(topV, opMode.toUpperCase());
        }}

        function updateInspector(v, modeText) {{
          if (!v) return;
          document.getElementById("inspMode").textContent = modeText;
          document.getElementById("inspCoords").textContent = `${{v.yLbl}}  ×  ${{v.xLbl}}  ×  ${{v.zLbl}}`;
          document.getElementById("mPrimary").textContent = v.info ? v.info.value : "0";
          document.getElementById("mAccesses").textContent = v.info ? v.info.accesses : "0";
          document.getElementById("mMem").textContent = v.info ? v.info.memory_kb : "0";
          document.getElementById("mSucc").textContent = v.info ? (v.info.success_pct + "%") : "—";
        }}

        function setOpLog(htmlText) {{
          document.getElementById("opLog").innerHTML = htmlText;
        }}

        // 3D Math Helpers
        function rotatePoint(p, cy, sy, cp, sp) {{
          const x1 = p[0] * cy - p[2] * sy;
          const z1 = p[0] * sy + p[2] * cy;
          const y2 = p[1] * cp - z1 * sp;
          const z2 = p[1] * sp + z1 * cp;
          return [x1, y2, z2];
        }}

        function project(p3, W, H) {{
          const fov = 560 * zoom;
          const camDist = 9.4;
          const z = camDist - p3[2];
          const scale = fov / Math.max(1.5, z);
          return [W * 0.5 + p3[0] * scale, H * 0.53 - p3[1] * scale, z, scale];
        }}

        function shadeColor(hex, factor) {{
          const c = parseInt(hex.slice(1), 16);
          const r = Math.min(255, Math.max(0, Math.round(((c >> 16) & 255) * factor)));
          const g = Math.min(255, Math.max(0, Math.round(((c >> 8) & 255) * factor)));
          const b = Math.min(255, Math.max(0, Math.round((c & 255) * factor)));
          return `rgb(${{r}},${{g}},${{b}})`;
        }}

        function pointInPoly(px, py, pts) {{
          let inside = false;
          for (let i = 0, j = pts.length - 1; i < pts.length; j = i++) {{
            const xi = pts[i][0], yi = pts[i][1];
            const xj = pts[j][0], yj = pts[j][1];
            const intersect = ((yi > py) !== (yj > py)) &&
              (px < (xj - xi) * (py - yi) / ((yj - yi) || 1e-6) + xi);
            if (intersect) inside = !inside;
          }}
          return inside;
        }}

        const CUBE_FACES = [
          {{ idx: [0, 1, 2, 3], n: [0, 0, 1] }},
          {{ idx: [5, 4, 7, 6], n: [0, 0, -1] }},
          {{ idx: [1, 5, 6, 2], n: [1, 0, 0] }},
          {{ idx: [4, 0, 3, 7], n: [-1, 0, 0] }},
          {{ idx: [3, 2, 6, 7], n: [0, 1, 0] }},
          {{ idx: [4, 5, 1, 0], n: [0, -1, 0] }},
        ];
        const L = [0.44, 0.76, 0.48];

        function resizeCanvas() {{
          const rect = canvas.parentElement.getBoundingClientRect();
          const dpr = window.devicePixelRatio || 1;
          canvas.width = Math.max(300, Math.floor(rect.width * dpr));
          canvas.height = Math.max(300, Math.floor(rect.height * dpr));
          ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        }}
        resizeCanvas();
        window.addEventListener("resize", resizeCanvas);

        function drawArrow3D(pStart, pEnd, title, cy, sy, cp, sp, W, H) {{
          const a = project(rotatePoint(pStart, cy, sy, cp, sp), W, H);
          const b = project(rotatePoint(pEnd, cy, sy, cp, sp), W, H);
          ctx.save();
          ctx.strokeStyle = "#f3c63f";
          ctx.fillStyle = "#f3c63f";
          ctx.lineWidth = 2.5;
          ctx.beginPath();
          ctx.moveTo(a[0], a[1]);
          ctx.lineTo(b[0], b[1]);
          ctx.stroke();

          const ang = Math.atan2(b[1] - a[1], b[0] - a[0]);
          const hl = 8.5;
          ctx.beginPath();
          ctx.moveTo(b[0], b[1]);
          ctx.lineTo(b[0] - hl * Math.cos(ang - 0.45), b[1] - hl * Math.sin(ang - 0.45));
          ctx.lineTo(b[0] - hl * Math.cos(ang + 0.45), b[1] - hl * Math.sin(ang + 0.45));
          ctx.closePath();
          ctx.fill();

          ctx.font = "700 11px 'DM Sans', sans-serif";
          ctx.fillStyle = PAYLOAD.lightMode ? "#1e293b" : "#f8fafc";
          ctx.textAlign = "center";
          ctx.fillText(title, b[0] + Math.cos(ang) * 28, b[1] + Math.sin(ang) * 18);
          ctx.restore();
        }}

        function render() {{
          timeTick += 0.04;
          if (animPulse > 0.005) animPulse *= 0.90;
          if (autoSpin && !isDragging) targetYaw += 0.0055;

          yaw += (targetYaw - yaw) * 0.12;
          pitch += (targetPitch - pitch) * 0.12;
          zoom += (targetZoom - zoom) * 0.12;

          const W = canvas.parentElement.clientWidth;
          const H = canvas.parentElement.clientHeight;
          ctx.clearRect(0, 0, W, H);

          const cy = Math.cos(yaw), sy = Math.sin(yaw);
          const cp = Math.cos(pitch), sp = Math.sin(pitch);

          const nx = xLabels.length, ny = yLabels.length, nz = zLabels.length;
          const step = 1.05 + explode * 0.85;
          const offX = (nx - 1) * step * 0.5;
          const offY = (ny - 1) * step * 0.5;
          const offZ = (nz - 1) * step * 0.5;

          const activeParts = (activeKey || "").split("|");
          const focusY = activeParts[0] || yLabels[0];
          const focusX = activeParts[1] || xLabels[0];
          const focusZ = activeParts[2] || zLabels[0];

          const faceList = [];

          for (const v of voxels) {{
            const hasData = !!v.info && v.info.value > 0;
            const isFocus = v.key === activeKey;
            const isYSlice = v.yLbl === focusY;
            const isXSlice = v.xLbl === focusX;

            // Compute animated target 3D position, scale, and opacity based on active OLAP operation!
            let tx = v.ix * step - offX;
            let ty = v.iy * step - offY;
            let tz = (nz - 1 - v.iz) * step - offZ;
            let ts = hasData ? 1.02 : 0.90;
            let ta = hasData ? 0.88 : 0.18;
            let baseColor = hasData ? "#235a94" : (PAYLOAD.lightMode ? "#94a3b8" : "#182840");
            let edgeColor = hasData ? "rgba(147,197,253,0.55)" : "rgba(148,163,184,0.16)";

            if (isYSlice) {{ baseColor = "#47b580"; ta = hasData ? 0.92 : 0.55; edgeColor = "#bbf7d0"; }}
            if (isXSlice) {{ baseColor = "#efc033"; ta = hasData ? 0.92 : 0.55; edgeColor = "#fef08a"; }}
            if (isFocus)  {{ baseColor = "#f26a21"; ta = 1.0; ts = 1.08 + Math.sin(timeTick * 2.2) * 0.04; edgeColor = "#fed7aa"; }}

            if (opMode === "slice") {{
              const slicedY = yLabels[sliceIndexY];
              if (v.yLbl === slicedY) {{
                // Slide the entire selected Y-plane forward & slightly up like pulling a drawer!
                tz += 1.65;
                ty += 0.25;
                ta = hasData ? 0.98 : 0.72;
                baseColor = isFocus ? "#f26a21" : "#47b580";
                edgeColor = "#bbf7d0";
              }} else {{
                tz -= 0.55;
                ts = 0.78;
                ta = 0.10;
              }}
            }} else if (opMode === "dice") {{
              // Extract 2x2x2 sub-cube of top indices!
              const inDice = v.ix < Math.min(2, nx) && v.iy < Math.min(2, ny) && v.iz < Math.min(2, nz);
              if (inDice) {{
                tx -= 0.45;
                ty += 0.45;
                tz += 1.55;
                ts = 1.12;
                ta = 0.98;
                baseColor = isFocus ? "#f26a21" : (hasData ? "#f59e0b" : "#3b82f6");
                edgeColor = "#fde68a";
              }} else {{
                ts = 0.55;
                ta = 0.08;
              }}
            }}

            // Smooth spring interpolation toward target 3D coordinates!
            v.ax += (tx - v.ax) * 0.14;
            v.ay += (ty - v.ay) * 0.14;
            v.az += (tz - v.az) * 0.14;
            v.as += (ts - v.as) * 0.14;
            v.aa += (ta - v.aa) * 0.14;

            const h = 0.42 * v.as;
            const rawVerts = [
              [v.ax - h, v.ay - h, v.az + h],
              [v.ax + h, v.ay - h, v.az + h],
              [v.ax + h, v.ay + h, v.az + h],
              [v.ax - h, v.ay + h, v.az + h],
              [v.ax - h, v.ay - h, v.az - h],
              [v.ax + h, v.ay - h, v.az - h],
              [v.ax + h, v.ay + h, v.az - h],
              [v.ax - h, v.ay + h, v.az - h],
            ];
            const projVerts = rawVerts.map(p => project(rotatePoint(p, cy, sy, cp, sp), W, H));

            for (const f of CUBE_FACES) {{
              const rn = rotatePoint(f.n, cy, sy, cp, sp);
              if (rn[2] <= -0.05) continue;
              const pts = f.idx.map(i => projVerts[i]);
              const avgDepth = pts.reduce((s, p) => s + p[2], 0) / 4;
              const diff = Math.max(0, rn[0] * L[0] + rn[1] * L[1] + rn[2] * L[2]);
              const shade = 0.56 + 0.54 * diff;
              faceList.push({{
                pts,
                depth: avgDepth,
                fill: shadeColor(baseColor, shade),
                alpha: v.aa,
                edge: edgeColor,
                voxel: v,
                isFrontMost: rn[2] > 0.55
              }});
            }}
          }}

          faceList.sort((a, b) => b.depth - a.depth);

          // Hover raycast
          hoveredVoxel = null;
          for (let i = faceList.length - 1; i >= 0; i--) {{
            if (faceList[i].alpha > 0.15 && pointInPoly(mouseX, mouseY, faceList[i].pts)) {{
              hoveredVoxel = faceList[i].voxel;
              break;
            }}
          }}

          for (const f of faceList) {{
            const isHov = hoveredVoxel && hoveredVoxel.key === f.voxel.key;
            ctx.save();
            ctx.globalAlpha = isHov ? 1.0 : f.alpha;
            ctx.beginPath();
            ctx.moveTo(f.pts[0][0], f.pts[0][1]);
            for (let k = 1; k < 4; k++) ctx.lineTo(f.pts[k][0], f.pts[k][1]);
            ctx.closePath();
            ctx.fillStyle = f.fill;
            ctx.fill();
            ctx.lineWidth = isHov ? 2.4 : 1.0;
            ctx.strokeStyle = isHov ? "#38bdf8" : f.edge;
            ctx.stroke();

            if (f.isFrontMost && f.voxel.info && f.voxel.info.value > 0 && (f.alpha >= 0.45 || isHov)) {{
              const mx = (f.pts[0][0] + f.pts[2][0]) * 0.5;
              const my = (f.pts[0][1] + f.pts[2][1]) * 0.5 + 4;
              ctx.globalAlpha = 1.0;
              ctx.font = "700 11px 'DM Sans', sans-serif";
              ctx.fillStyle = "#ffffff";
              ctx.textAlign = "center";
              ctx.fillText(String(f.voxel.info.value), mx, my);
            }}
            ctx.restore();
          }}

          // 3D Projected Axes
          const axPad = 0.9;
          const xMin = -offX - axPad, xMax = offX + axPad + 0.5;
          const yMin = -offY - axPad, yMax = offY + axPad + 0.5;
          const zFront = offZ + axPad, zBack = -offZ - axPad - 0.5;

          drawArrow3D([xMin, yMin, zFront], [xMax, yMin, zFront], (DIM_LABELS[xDim] || xDim).toUpperCase(), cy, sy, cp, sp, W, H);
          drawArrow3D([xMin, yMin, zFront], [xMin, yMax, zFront], (DIM_LABELS[yDim] || yDim).toUpperCase(), cy, sy, cp, sp, W, H);
          drawArrow3D([xMax - 0.35, yMin, zFront], [xMax - 0.35, yMin, zBack], (DIM_LABELS[zDim] || zDim).toUpperCase(), cy, sy, cp, sp, W, H);

          ctx.save();
          ctx.font = "600 10.5px 'DM Sans', sans-serif";
          ctx.textAlign = "center";
          const lblCol = PAYLOAD.lightMode ? "#334155" : "#cbd5e1";
          for (let ix = 0; ix < nx; ix++) {{
            const p = project(rotatePoint([ix * step - offX, yMin - 0.3, zFront], cy, sy, cp, sp), W, H);
            ctx.fillStyle = xLabels[ix] === focusX ? "#efc033" : lblCol;
            ctx.fillText(shortLbl(xLabels[ix], 10), p[0], p[1]);
          }}
          for (let iy = 0; iy < ny; iy++) {{
            const p = project(rotatePoint([xMin - 0.5, iy * step - offY, zFront], cy, sy, cp, sp), W, H);
            ctx.fillStyle = yLabels[iy] === focusY ? "#47b580" : lblCol;
            ctx.fillText(shortLbl(yLabels[iy], 10), p[0], p[1]);
          }}
          for (let iz = 0; iz < nz; iz++) {{
            const p = project(rotatePoint([xMax - 0.1, yMin - 0.25, (nz - 1 - iz) * step - offZ], cy, sy, cp, sp), W, H);
            ctx.fillStyle = zLabels[iz] === focusZ ? "#f26a21" : lblCol;
            ctx.fillText(shortLbl(zLabels[iz], 9), p[0], p[1]);
          }}
          ctx.restore();

          if (hoveredVoxel) updateInspector(hoveredVoxel, "HOVER");
          requestAnimationFrame(render);
        }}

        // ---- INTERACTIVE OLAP OPERATION HANDLERS ----
        function clearActiveBtns() {{
          ["btnSlice", "btnDice"].forEach(id => document.getElementById(id).classList.remove("active"));
        }}

        document.getElementById("btnRollup").onclick = () => {{
          opMode = "normal";
          clearActiveBtns();
          const moved = [];
          if (featLevel > 0) {{ featLevel--; moved.push(`Feature → ${{DIM_LABELS[FEAT_HIER[featLevel]]}}`); }}
          if (timeLevel > 0) {{ timeLevel--; moved.push(`Time → ${{DIM_LABELS[TIME_HIER[timeLevel]]}}`); }}
          if (memLevel > 0)  {{ memLevel--;  moved.push(`Memory → ${{DIM_LABELS[MEM_HIER[memLevel]]}}`); }}
          targetZoom = Math.max(0.85, targetZoom - 0.06);
          rebuildCube("ROLL-UP (Zoom Out / Merged)", -1);
          setOpLog(`<b>▲ ROLL-UP Executed:</b><br/>Merged detailed voxels into higher-level summaries:<br/>${{moved.length ? moved.join("<br/>") : "Already at highest summary level (Category × Tier × Year)."}}`);
        }};

        document.getElementById("btnDrilldown").onclick = () => {{
          opMode = "normal";
          clearActiveBtns();
          const moved = [];
          if (featLevel < FEAT_HIER.length - 1) {{ featLevel++; moved.push(`Feature → ${{DIM_LABELS[FEAT_HIER[featLevel]]}}`); }}
          if (timeLevel < TIME_HIER.length - 1) {{ timeLevel++; moved.push(`Time → ${{DIM_LABELS[TIME_HIER[timeLevel]]}}`); }}
          if (memLevel < MEM_HIER.length - 1)   {{ memLevel++;  moved.push(`Memory → ${{DIM_LABELS[MEM_HIER[memLevel]]}}`); }}
          targetZoom = Math.min(1.25, targetZoom + 0.06);
          rebuildCube("DRILL-DOWN (Zoom In / Split)", +1);
          setOpLog(`<b>▼ DRILL-DOWN Executed:</b><br/>Split summary blocks into finer-grained child voxels:<br/>${{moved.length ? moved.join("<br/>") : "Already at finest detail level (Action × Model × Day)."}}`);
        }};

        document.getElementById("btnSlice").onclick = () => {{
          if (opMode === "slice") {{
            sliceIndexY = (sliceIndexY + 1) % yLabels.length;
          }} else {{
            opMode = "slice";
          }}
          clearActiveBtns();
          document.getElementById("btnSlice").classList.add("active");
          autoSpin = false;
          document.getElementById("btnSpin").classList.remove("active");
          targetYaw = -0.45;
          targetPitch = 0.28;
          const slicedVal = yLabels[sliceIndexY];
          document.getElementById("opPill").textContent = `SLICE: ${{DIM_LABELS[yDim] || yDim}} = ${{slicedVal}}`;
          setOpLog(`<b>▭ SLICE Executed:</b><br/>Pulled out the single 2D plane where <b>${{DIM_LABELS[yDim] || yDim}} = ${{slicedVal}}</b>.<br/>Click <b>▭ Slice</b> again to slide out the next plane!`);
        }};

        document.getElementById("btnDice").onclick = () => {{
          opMode = opMode === "dice" ? "normal" : "dice";
          clearActiveBtns();
          if (opMode === "dice") {{
            document.getElementById("btnDice").classList.add("active");
            autoSpin = false;
            document.getElementById("btnSpin").classList.remove("active");
            targetYaw = -0.55;
            targetPitch = 0.35;
            targetZoom = 1.12;
            document.getElementById("opPill").textContent = `DICE: 2×2×2 Sub-Cube Extracted`;
            setOpLog(`<b>◫ DICE Executed:</b><br/>Extracted focused multi-dimension sub-cube:<br/>Y: <b>${{yLabels.slice(0,2).join(", ")}}</b><br/>X: <b>${{xLabels.slice(0,2).join(", ")}}</b><br/>Z: <b>${{zLabels.slice(0,2).join(", ")}}</b>`);
          }} else {{
            document.getElementById("opPill").textContent = `LIVE 3D CUBE • Reassembled`;
          }}
        }};

        document.getElementById("btnPivot").onclick = () => {{
          opMode = "normal";
          clearActiveBtns();
          // Rotate axes cyclically AND smoothly rotate 3D camera 90°
          axisOrder = [axisOrder[1], axisOrder[2], axisOrder[0]];
          targetYaw += Math.PI * 0.5;
          rebuildCube("PIVOT (Rotated 90°)", +1);
          setOpLog(`<b>↻ PIVOT (Rotate) Executed:</b><br/>Rotated the cube 90° and swapped axes to:<br/><b>${{DIM_LABELS[yDim] || yDim}} × ${{DIM_LABELS[xDim] || xDim}} × ${{DIM_LABELS[zDim] || zDim}}</b>.<br/>Same data, brand-new perspective!`);
        }};

        document.getElementById("btnReset").onclick = () => {{
          opMode = "normal";
          clearActiveBtns();
          featLevel = 1; memLevel = 1; timeLevel = 2;
          axisOrder = ["feat", "mem", "time"];
          targetYaw = -0.62; targetPitch = 0.40; targetZoom = 1.02;
          explode = 0.15;
          document.getElementById("explodeSlider").value = 15;
          rebuildCube("RESET • Full 3D Cube", 0);
          setOpLog(`<b>⟲ Cube Reset:</b><br/>Restored full 3D Feature × Memory × Time cube.`);
        }};

        document.getElementById("btnSpin").onclick = (e) => {{
          autoSpin = !autoSpin;
          e.target.classList.toggle("active", autoSpin);
        }};
        document.getElementById("explodeSlider").oninput = (e) => {{
          explode = Number(e.target.value) / 100.0;
        }};

        // Pointer Controls (Orbit, Zoom, Click-to-Focus)
        canvas.addEventListener("mousedown", (e) => {{
          isDragging = true; dragMoved = false;
          lastMX = e.clientX; lastMY = e.clientY;
        }});
        window.addEventListener("mousemove", (e) => {{
          const rect = canvas.getBoundingClientRect();
          mouseX = e.clientX - rect.left;
          mouseY = e.clientY - rect.top;
          if (!isDragging) return;
          const dx = e.clientX - lastMX, dy = e.clientY - lastMY;
          if (Math.hypot(dx, dy) > 3) dragMoved = true;
          autoSpin = false;
          document.getElementById("btnSpin").classList.remove("active");
          targetYaw += dx * 0.009;
          targetPitch = Math.max(-1.35, Math.min(1.35, targetPitch + dy * 0.009));
          lastMX = e.clientX; lastMY = e.clientY;
        }});
        window.addEventListener("mouseup", () => {{
          if (isDragging && !dragMoved && hoveredVoxel) {{
            activeKey = hoveredVoxel.key;
            updateInspector(hoveredVoxel, "LOCKED");
          }}
          isDragging = false;
        }});
        canvas.addEventListener("wheel", (e) => {{
          e.preventDefault();
          targetZoom = Math.max(0.55, Math.min(2.1, targetZoom - e.deltaY * 0.001));
        }}, {{ passive: false }});

        rebuildCube("LIVE 3D CUBE", 0);
        render();
      </script>
    </body>
    </html>
    """
    components.html(html, height=635, scrolling=False)


def show_olap_warehouse_page(page_header, stat_card):
    page_header(
        "OLAP",
        "OLAP Data Warehouse & 3D Multidimensional Cube",
        "Real-time process telemetry & multidimensional analysis of every feature access and memory layer",
    )

    # Real-time ETL sync on every page load (idempotent SQLite upsert, <15ms)
    st.session_state.olap_last_etl = run_etl()
    proc = get_live_process_metrics()

    # Live Process Telemetry Bar
    bar1, bar2, bar3 = st.columns([3.2, 1.1, 1.1])
    with bar1:
        st.markdown(
            f"""
            <div style="
                background:#141b2b; border:1px solid #243047; border-radius:12px;
                padding:10px 14px; display:flex; align-items:center; gap:14px; flex-wrap:wrap;
                font-size:12.5px; color:#cbd5e1;
            ">
              <span style="color:#4ade80; font-weight:700;">● LIVE PROCESS</span>
              <span>PID <b>{proc['pid']}</b></span>
              <span>Process RAM: <b>{proc['rss_mb']} MB</b></span>
              <span>CPU: <b>{proc['cpu_pct']}%</b></span>
              <span>Threads: <b>{proc['threads']}</b></span>
              <span style="color:#94a3b8;">Synced {proc['timestamp']}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with bar2:
        if st.button("Capture Live Sample", use_container_width=True):
            log_feature_access(
                feature_name="OLAP Warehouse",
                action_type="live_process_sample",
                session_id=st.session_state.get("olap_session_id", "live"),
                duration_sec=0.2,
                model_or_engine="psutil_monitor",
                memory_kb=proc["rss_kb"],
                details=f"PID {proc['pid']} RAM {proc['rss_mb']}MB CPU {proc['cpu_pct']}%",
            )
            st.session_state.olap_last_etl = run_etl()
            st.rerun()
    with bar3:
        if st.button("Refresh Live ETL", use_container_width=True, type="primary"):
            st.session_state.olap_last_etl = run_etl()
            st.rerun()

    cube = OLAPCube.from_warehouse(auto_etl=False)
    wh_summary = get_warehouse_summary()

    # KPI Summary Cards
    total_accesses = int(cube.df["access_count"].sum()) if not cube.is_empty else 0
    total_mem_kb = round(float(cube.df["memory_kb"].sum()), 1) if not cube.is_empty else 0.0
    unique_features = len(cube.distinct_values("feature_name")) if not cube.is_empty else 0
    unique_layers = len(cube.distinct_values("memory_layer")) if not cube.is_empty else 0

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        stat_card("Total Accesses", f"{total_accesses:,}", color="#1a73e8")
    with c2:
        stat_card("Memory / Data (KB)", f"{total_mem_kb:,.1f}", color="#7c4dff")
    with c3:
        stat_card("Active Features", str(unique_features), color="#00897b")
    with c4:
        stat_card("Memory Layers", str(unique_layers), color="#f29900")

    st.markdown("")

    if cube.is_empty:
        st.info("No feature access data in the warehouse yet. Navigate across Chandu AI Lab pages and click Sync ETL.")
        return

    tab_cube, tab_rollup, tab_slice_dice, tab_warehouse = st.tabs(
        [
            "3D Cube & Pivot (Rotate)",
            "Roll-up & Drill-down",
            "Slice & Dice Sub-Cube",
            "Architecture, Memory & SQL",
        ]
    )

    # =========================================================================
    # TAB 1: 3D ISOMETRIC OLAP CUBE + PIVOT (ROTATE)
    # =========================================================================
    with tab_cube:
        st.subheader("3D Multidimensional OLAP Cube & Pivot View")
        st.caption(
            "Explore Chandu AI Lab's Feature Access × Memory/Data Layer × Time cube. "
            "Use **Rotate / Pivot Cube** to change axis orientation without changing the underlying data."
        )

        axis_options = [
            "feature_name",
            "feature_category",
            "memory_layer",
            "memory_tier",
            "month_label",
            "quarter",
            "date",
            "model_or_engine",
            "action_type",
        ]

        if "cube_y_dim" not in st.session_state:
            st.session_state.cube_y_dim = "feature_name"
        if "cube_x_dim" not in st.session_state:
            st.session_state.cube_x_dim = "memory_layer"
        if "cube_z_dim" not in st.session_state:
            st.session_state.cube_z_dim = "month_label"

        ctrl1, ctrl2, ctrl3, ctrl4, ctrl5 = st.columns([1.2, 1.2, 1.2, 1.2, 1.0])
        with ctrl1:
            y_dim = st.selectbox(
                "Y-Axis (Vertical)",
                axis_options,
                index=axis_options.index(st.session_state.cube_y_dim),
                format_func=lambda d: DIMENSION_LABELS.get(d, d),
            )
            st.session_state.cube_y_dim = y_dim
        with ctrl2:
            x_dim = st.selectbox(
                "X-Axis (Horizontal)",
                axis_options,
                index=axis_options.index(st.session_state.cube_x_dim),
                format_func=lambda d: DIMENSION_LABELS.get(d, d),
            )
            st.session_state.cube_x_dim = x_dim
        with ctrl3:
            z_dim = st.selectbox(
                "Z-Axis (Depth)",
                axis_options,
                index=axis_options.index(st.session_state.cube_z_dim),
                format_func=lambda d: DIMENSION_LABELS.get(d, d),
            )
            st.session_state.cube_z_dim = z_dim
        with ctrl4:
            measure_label = st.selectbox("Measure", list(MEASURE_CONFIG.keys()), index=0, key="cube_measure")
        with ctrl5:
            st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
            if st.button("Pivot / Rotate ↻", use_container_width=True):
                # Rotate axes cyclically: Y -> X -> Z -> Y
                old_y, old_x, old_z = (
                    st.session_state.cube_y_dim,
                    st.session_state.cube_x_dim,
                    st.session_state.cube_z_dim,
                )
                st.session_state.cube_y_dim = old_x
                st.session_state.cube_x_dim = old_z
                st.session_state.cube_z_dim = old_y
                st.rerun()

        if len({y_dim, x_dim, z_dim}) < 3:
            st.warning("Pick 3 distinct dimensions for Y, X, and Z axes to render the 3D cube.")
        else:
            light_col_l, light_col_r = st.columns([4, 1])
            with light_col_r:
                light_mode = st.toggle("Classic Light Cube", value=False)

            _render_isometric_olap_cube(
                cube.df,
                y_dim=y_dim,
                x_dim=x_dim,
                z_dim=z_dim,
                measure_label=measure_label,
                light_mode=light_mode,
            )

            st.divider()
            p_head_l, p_head_r = st.columns([3, 1])
            with p_head_l:
                st.subheader(
                    f"Pivot Table: {DIMENSION_LABELS.get(y_dim, y_dim)} × {DIMENSION_LABELS.get(x_dim, x_dim)}"
                )
            with p_head_r:
                if st.button("Swap Rows ↔ Columns", use_container_width=True):
                    st.session_state.cube_y_dim, st.session_state.cube_x_dim = x_dim, y_dim
                    st.rerun()

            pivot_df = cube.pivot(y_dim, x_dim, measure_label=measure_label, include_totals=True)
            if not pivot_df.empty:
                st.dataframe(pivot_df, use_container_width=True)
                chart_df = pivot_df.drop(index="Total", errors="ignore").drop(columns="Total", errors="ignore")
                if not chart_df.empty:
                    st.bar_chart(chart_df)

    # =========================================================================
    # TAB 2: ROLL-UP (ZOOM OUT) & DRILL-DOWN (ZOOM IN)
    # =========================================================================
    with tab_rollup:
        col_ru, col_dd = st.columns(2)

        with col_ru:
            st.subheader("A. Roll-up (Zoom Out / Summarize)")
            st.caption("Combine detailed access events into higher-level summaries along a dimension hierarchy.")

            hierarchy_choice = st.radio(
                "Choose Hierarchy",
                ["Time Hierarchy", "Feature Hierarchy", "Memory Hierarchy"],
                horizontal=True,
                key="ru_hier",
            )
            if hierarchy_choice == "Time Hierarchy":
                levels = TIME_HIERARCHY
            elif hierarchy_choice == "Feature Hierarchy":
                levels = FEATURE_HIERARCHY
            else:
                levels = MEMORY_HIERARCHY

            ru_level = st.select_slider(
                "Granularity (Left = Summarized / Rolled-up, Right = Detailed)",
                options=levels,
                value=levels[0],
                format_func=lambda d: DIMENSION_LABELS.get(d, d),
            )
            ru_measure = st.selectbox("Measure", list(MEASURE_CONFIG.keys()), index=0, key="ru_measure")

            ru_df = cube.rollup([ru_level], measure_label=ru_measure)
            if not ru_df.empty:
                st.dataframe(ru_df, use_container_width=True, hide_index=True)
                st.bar_chart(ru_df.set_index(ru_level)[ru_measure])

        with col_dd:
            st.subheader("B. Drill-down (Zoom In / More Details)")
            st.caption("Select a summarized parent value to zoom down into its detailed child breakdown.")

            dd_paths = {
                "Year → Quarter": ("year", "quarter"),
                "Quarter → Month": ("quarter", "month_label"),
                "Month → Day": ("month_label", "date"),
                "Day → Hour": ("date", "hour_label"),
                "Feature Category → Feature": ("feature_category", "feature_name"),
                "Feature → Action Type": ("feature_name", "action_type"),
                "Memory Tier → Memory Layer": ("memory_tier", "memory_layer"),
            }
            dd_path_label = st.selectbox("Drill-down Path", list(dd_paths.keys()))
            parent_dim, child_dim = dd_paths[dd_path_label]

            parent_vals = cube.distinct_values(parent_dim)
            if parent_vals:
                parent_val = st.selectbox(
                    f"Select {DIMENSION_LABELS.get(parent_dim, parent_dim)}",
                    parent_vals,
                )
                dd_measure = st.selectbox("Measure", list(MEASURE_CONFIG.keys()), index=0, key="dd_measure")
                dd_df = cube.drilldown(parent_dim, parent_val, child_dim, measure_label=dd_measure)
                if not dd_df.empty:
                    st.dataframe(dd_df, use_container_width=True, hide_index=True)
                    st.bar_chart(dd_df.set_index(child_dim)[dd_measure])
                else:
                    st.info("No child records found for this selection.")

    # =========================================================================
    # TAB 3: SLICE & DICE SUB-CUBE BUILDER
    # =========================================================================
    with tab_slice_dice:
        st.subheader("C. Slice (One Fixed Value) & D. Dice (Multi-Dimension Sub-Cube)")
        st.caption(
            "**Slice** fixes a single dimension to one value. **Dice** applies multiple filters across "
            "Features, Memory Layers, Models, and Time simultaneously to carve out a focused sub-cube."
        )

        mode = st.radio("Operation Mode", ["Slice (Single Dimension Lock)", "Dice (Multi-Dimension Filter)"], horizontal=True)

        if mode.startswith("Slice"):
            s_dim_opts = ["feature_category", "feature_name", "memory_layer", "year", "quarter", "month_label", "model_or_engine"]
            s1, s2 = st.columns(2)
            with s1:
                slice_dim = st.selectbox(
                    "Dimension to Slice",
                    s_dim_opts,
                    format_func=lambda d: DIMENSION_LABELS.get(d, d),
                )
            with s2:
                slice_vals = cube.distinct_values(slice_dim)
                slice_val = st.selectbox("Fixed Value", slice_vals)

            sub_cube = cube.slice(slice_dim, slice_val)
            st.success(
                f"Sliced `{DIMENSION_LABELS.get(slice_dim, slice_dim)} = {slice_val}` → "
                f"**{len(sub_cube.df):,}** matching access facts."
            )
        else:
            d1, d2, d3, d4 = st.columns(4)
            with d1:
                sel_cats = st.multiselect("Feature Categories", cube.distinct_values("feature_category"))
            with d2:
                sel_feats = st.multiselect("Features", cube.distinct_values("feature_name"))
            with d3:
                sel_mem = st.multiselect("Memory Layers", cube.distinct_values("memory_layer"))
            with d4:
                sel_months = st.multiselect("Months", cube.distinct_values("month_label"))

            sub_cube = cube.dice(
                {
                    "feature_category": sel_cats,
                    "feature_name": sel_feats,
                    "memory_layer": sel_mem,
                    "month_label": sel_months,
                }
            )
            st.success(f"Diced sub-cube contains **{len(sub_cube.df):,}** access facts.")

        if not sub_cube.is_empty:
            show_cols = [
                "raw_timestamp",
                "feature_category",
                "feature_name",
                "memory_layer",
                "action_type",
                "model_or_engine",
                "memory_kb",
                "duration_sec",
                "status",
                "details",
            ]
            st.dataframe(sub_cube.df[show_cols], use_container_width=True, hide_index=True)

            csv_bytes = sub_cube.df[show_cols].to_csv(index=False).encode("utf-8")
            st.download_button(
                "Export Sub-Cube as CSV",
                data=csv_bytes,
                file_name="chandu_olap_subcube.csv",
                mime="text/csv",
            )

    # =========================================================================
    # TAB 4: ARCHITECTURE, MEMORY FOOTPRINT & STAR SCHEMA SQL EXPLORER
    # =========================================================================
    with tab_warehouse:
        st.subheader("OLAP Architecture Pipeline")
        etl_info = st.session_state.get("olap_last_etl", {})
        src = etl_info.get("source_counts", {})

        st.markdown(
            f"""
            <div style="display:grid; grid-template-columns:repeat(5, 1fr); gap:10px; margin:10px 0 18px 0;">
              <div style="background:#1a1a1a; border:1px solid #2a2a2a; border-radius:12px; padding:12px;">
                <div style="font-size:10px; color:#60a5fa; font-weight:700; text-transform:uppercase;">1. Data Sources</div>
                <div style="font-size:13px; font-weight:600; margin-top:4px;">4 Operational Logs</div>
                <div style="font-size:11px; color:#9aa0a6; margin-top:4px;">
                  UI Access ({src.get('feature_access', 0)})<br/>
                  Interactions ({src.get('interactions', 0)})<br/>
                  Tools ({src.get('tool_log', 0)}) • Files ({src.get('ai_file_log', 0)})
                </div>
              </div>
              <div style="background:#1a1a1a; border:1px solid #2a2a2a; border-radius:12px; padding:12px;">
                <div style="font-size:10px; color:#f3c63f; font-weight:700; text-transform:uppercase;">2. ETL Process</div>
                <div style="font-size:13px; font-weight:600; margin-top:4px;">Extract → Transform → Load</div>
                <div style="font-size:11px; color:#9aa0a6; margin-top:4px;">
                  Extracted: {etl_info.get('extracted_total', 0)}<br/>
                  Newly Loaded: {etl_info.get('newly_loaded', 0)}<br/>
                  Idempotent SHA-1 Keys
                </div>
              </div>
              <div style="background:#1a1a1a; border:1px solid #2a2a2a; border-radius:12px; padding:12px;">
                <div style="font-size:10px; color:#5eb88a; font-weight:700; text-transform:uppercase;">3. Data Warehouse</div>
                <div style="font-size:13px; font-weight:600; margin-top:4px;">SQLite Star Schema</div>
                <div style="font-size:11px; color:#9aa0a6; margin-top:4px;">
                  Facts: {wh_summary['fact_feature_access']}<br/>
                  Time: {wh_summary['dim_time']} • Feat: {wh_summary['dim_feature']}<br/>
                  Mem: {wh_summary['dim_memory']} • Act: {wh_summary['dim_action']}
                </div>
              </div>
              <div style="background:#1a1a1a; border:1px solid #2a2a2a; border-radius:12px; padding:12px;">
                <div style="font-size:10px; color:#f26a21; font-weight:700; text-transform:uppercase;">4. OLAP Cube Engine</div>
                <div style="font-size:13px; font-weight:600; margin-top:4px;">5 Core Operations</div>
                <div style="font-size:11px; color:#9aa0a6; margin-top:4px;">
                  Roll-up • Drill-down<br/>
                  Slice • Dice • Pivot
                </div>
              </div>
              <div style="background:#1a1a1a; border:1px solid #2a2a2a; border-radius:12px; padding:12px;">
                <div style="font-size:10px; color:#a78bfa; font-weight:700; text-transform:uppercase;">5. Output & BI</div>
                <div style="font-size:13px; font-weight:600; margin-top:4px;">3D Cube & Dashboards</div>
                <div style="font-size:11px; color:#9aa0a6; margin-top:4px;">
                  Isometric 3D View<br/>
                  Pivot Matrix & SQL
                </div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.subheader("Live Memory & Storage Footprint by Data Layer")
        disk_rows = get_disk_memory_footprint()
        st.dataframe(disk_rows, use_container_width=True, hide_index=True)

        st.divider()
        w_left, w_right = st.columns([1.1, 1.4])

        with w_left:
            st.subheader("Star Schema Table Inspector")
            tbl = st.selectbox(
                "Warehouse Table",
                ["fact_feature_access", "dim_feature", "dim_memory", "dim_time", "dim_action"],
            )
            st.dataframe(query_warehouse_table(tbl, limit=100), use_container_width=True, hide_index=True)

        with w_right:
            st.subheader("Analytical SQL Explorer")
            preset_name = st.selectbox("Preset OLAP Query", list(PRESET_WAREHOUSE_QUERIES.keys()))
            sql_text = st.text_area("Read-only SQL (SELECT)", value=PRESET_WAREHOUSE_QUERIES[preset_name], height=180)
            if st.button("Run Analytical Query", type="primary"):
                try:
                    res_df = run_analytical_sql(sql_text)
                    st.dataframe(res_df, use_container_width=True, hide_index=True)
                except Exception as exc:
                    st.error(f"Query error: {exc}")
