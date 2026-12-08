"""
Chandu AI Lab — Research-Level Turing Machine Computational-Model Explorer
==========================================================================
An Interactive Visualization Framework for Deterministic (DTM), Nondeterministic (NTM),
and Multi-Tape (k-Tape) Turing Machines featuring 4 synchronized views:
  Layer 1: Tape-Space View (single or k synchronized tapes + animated head + formal notation)
  Layer 2: State-Space Directed Graph (frequency-sized nodes, double-circle accept/reject, active edge)
  Layer 3: Transition-Rule Matrix (exposes active & missing rules)
  Layer 4: Computation History Timeline + Formal Trace Validator + JSON/CSV Export
Plus: Configuration Cycle Graph, NTM BFS Computation Tree, 1-Tape vs 2-Tape Complexity Benchmark,
and a Custom 7-Tuple Machine Designer.
"""

from __future__ import annotations

import json
import math
import re
import uuid
from typing import Any, Dict, List

import pandas as pd
import requests
import streamlit as st
import streamlit.components.v1 as components

from core.olap_warehouse import log_feature_access
from core.runtime_mode import is_showcase_mode
from core.turing_engine import (
    TuringMachine,
    run_deterministic,
    run_nondeterministic,
)
from core.turing_presets import build_presets


# ---------------------------------------------------------------------------
# SVG Renderers (Zero external dependencies, crisp dark-mode visuals)
# ---------------------------------------------------------------------------
def _render_tape_view(tm: TuringMachine, snap: Dict[str, Any]) -> None:
    """Layer 1: Animated Tape-Space View for 1-tape or k-tape configurations."""
    tapes = snap["tapes"]
    heads = snap["heads"]
    state = snap["state"]
    written_pos = snap.get("written_positions", [set() for _ in tapes])
    status = snap.get("status", "RUNNING")

    status_color = {
        "ACCEPT": "#4ade80",
        "REJECT": "#f87171",
        "LOOP": "#fb923c",
        "STEP_LIMIT": "#facc15",
    }.get(status, "#60a5fa")

    tape_blocks = []
    for t_idx, (tape, head) in enumerate(zip(tapes, heads)):
        keys = list(tape.keys()) + [head]
        lo = min(keys) - 2
        hi = max(keys) + 2
        # Keep window centered around head if tape grows wide
        if hi - lo > 18:
            lo = head - 9
            hi = head + 9

        cells_html = []
        wset = written_pos[t_idx] if t_idx < len(written_pos) else set()
        for pos in range(lo, hi + 1):
            sym = tape.get(pos, tm.blank)
            is_head = pos == head
            if is_head:
                bg, border, fg = "rgba(243, 198, 63, 0.25)", "#f3c63f", "#fde047"
            elif sym == tm.blank:
                bg, border, fg = "#121826", "#253149", "#64748b"
            elif sym in ("X", "Y"):
                bg, border, fg = "rgba(167, 139, 250, 0.20)", "#a78bfa", "#ddd6fe"
            elif pos in wset:
                bg, border, fg = "rgba(74, 222, 128, 0.18)", "#4ade80", "#bbf7d0"
            else:
                bg, border, fg = "rgba(59, 130, 246, 0.16)", "#3b82f6", "#e2e8f0"

            head_marker = (
                f"<div style='color:#f3c63f; font-size:13px; font-weight:700; line-height:1; margin-top:4px;'>▲</div>"
                f"<div style='background:#f3c63f; color:#0b0f19; font-size:10px; font-weight:800; padding:1px 6px; border-radius:99px; margin-top:2px;'>{state}</div>"
                if is_head
                else "<div style='height:26px;'></div>"
            )
            cells_html.append(
                f"""
                <div style="display:flex; flex-direction:column; align-items:center; min-width:46px;">
                  <div style="font-size:9px; color:#64748b; margin-bottom:2px;">{pos}</div>
                  <div style="
                      width:44px; height:44px; display:flex; align-items:center; justify-content:center;
                      background:{bg}; border:2px solid {border}; border-radius:9px;
                      font-family:'DM Mono', monospace; font-size:18px; font-weight:700; color:{fg};
                      box-shadow:{'0 0 14px rgba(243,198,63,0.45)' if is_head else 'none'};
                  ">{sym}</div>
                  {head_marker}
                </div>
                """
            )

        tape_lbl = f"TAPE {t_idx + 1}" if len(tapes) > 1 else "TAPE"
        tape_blocks.append(
            f"""
            <div style="margin-bottom:10px;">
              <div style="font-size:10.5px; font-weight:700; color:#94a3b8; letter-spacing:1px; margin-bottom:6px;">
                {tape_lbl} &nbsp;•&nbsp; Head Position: <span style="color:#f3c63f;">{head}</span>
              </div>
              <div style="display:flex; gap:5px; overflow-x:auto; padding:6px 4px;">
                {''.join(cells_html)}
              </div>
            </div>
            """
        )

    rule_txt = snap.get("applied_rule") or "Initial Configuration C₀"
    html = f"""
    <div style="background:#101624; border:1px solid #243047; border-radius:14px; padding:14px 16px; font-family:'DM Sans', sans-serif;">
      <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px; margin-bottom:12px;">
        <div style="font-size:12px; color:#cbd5e1;">
          <span style="color:#f3c63f; font-weight:800;">C{snap['step']}</span> &nbsp;|&nbsp;
          Formal: <code style="background:#1b2438; padding:3px 8px; border-radius:6px; color:#fde047; font-size:12.5px;">{snap['formal']}</code>
        </div>
        <div style="display:flex; gap:8px; align-items:center;">
          <span style="font-size:11px; color:#94a3b8;">{rule_txt}</span>
          <span style="background:{status_color}22; color:{status_color}; border:1px solid {status_color}; font-size:10.5px; font-weight:800; padding:2px 9px; border-radius:99px;">{status}</span>
        </div>
      </div>
      {''.join(tape_blocks)}
      <div style="display:flex; gap:14px; font-size:10.5px; color:#94a3b8; margin-top:4px; flex-wrap:wrap;">
        <span><span style="color:#f3c63f;">■</span> Active Head</span>
        <span><span style="color:#3b82f6;">■</span> Input Symbol</span>
        <span><span style="color:#4ade80;">■</span> Written Symbol</span>
        <span><span style="color:#a78bfa;">■</span> Marker (X/Y)</span>
        <span><span style="color:#64748b;">■</span> Blank ({tm.blank})</span>
      </div>
    </div>
    """
    st.markdown(html, unsafe_allow_html=True)


def _render_state_graph_svg(
    tm: TuringMachine,
    active_state: str,
    applied_rule: str | None,
    state_usage: Dict[str, int],
) -> None:
    """Layer 2: Interactive SVG State-Space Directed Graph with visit-frequency sizing."""
    states = list(dict.fromkeys(tm.states))
    n = max(1, len(states))
    W, H = 560, 340
    cx, cy = W / 2, H / 2
    rx, ry = 195, 118

    coords: Dict[str, tuple[float, float]] = {}
    for i, s in enumerate(states):
        angle = -math.pi + (2 * math.pi * i) / n
        coords[s] = (cx + rx * math.cos(angle), cy + ry * math.sin(angle))

    # Group transitions by (src, dst) so parallel edges merge cleanly into one labeled arrow
    edge_labels: Dict[tuple[str, str], List[str]] = {}
    for k, v in tm.transitions.items():
        if tm.machine_type == "DTM":
            src, r = k
            dst, w, m = v
            edge_labels.setdefault((src, dst), []).append(f"{r}/{w},{m}")
        elif tm.machine_type == "NTM":
            src, r = k
            for dst, w, m in v:
                edge_labels.setdefault((src, dst), []).append(f"{r}/{w},{m}")
        else:
            src, rs = k
            dst, ws, ms = v
            edge_labels.setdefault((src, dst), []).append(f"{','.join(rs)}/{','.join(ws)},{','.join(ms)}")

    svg_edges = []
    for (src, dst), labels in edge_labels.items():
        if src not in coords or dst not in coords:
            continue
        x1, y1 = coords[src]
        x2, y2 = coords[dst]
        lbl_txt = " | ".join(labels[:2]) + (" …" if len(labels) > 2 else "")
        is_active = bool(applied_rule and f"({src}," in applied_rule and f"({dst}," in applied_rule)
        stroke = "#f3c63f" if is_active else "#475569"
        sw = "2.8" if is_active else "1.4"
        marker = "url(#arrGold)" if is_active else "url(#arrGray)"

        if src == dst:
            # Self-loop arc pointing outward from center
            dx, dy = x1 - cx, y1 - cy
            dlen = math.hypot(dx, dy) or 1.0
            ux, uy = dx / dlen, dy / dlen
            lx, ly = x1 + ux * 46, y1 + uy * 46
            svg_edges.append(
                f'<path d="M {x1 - uy*12:.1f},{y1 + ux*12:.1f} Q {lx:.1f},{ly:.1f} {x1 + uy*12:.1f},{y1 - ux*12:.1f}" '
                f'fill="none" stroke="{stroke}" stroke-width="{sw}" marker-end="{marker}" />'
                f'<text x="{lx:.1f}" y="{ly:.1f}" fill="{"#fde047" if is_active else "#94a3b8"}" font-size="9.5" font-weight="600" text-anchor="middle">{lbl_txt[:18]}</text>'
            )
        else:
            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / dist, dx / dist
            # Slight curve so bidirectional edges don't overlap
            curve = 22 if (dst, src) in edge_labels else 8
            mx, my = (x1 + x2) / 2 + nx * curve, (y1 + y2) / 2 + ny * curve
            # Trim endpoints to node radius (~26)
            sx, sy = x1 + (dx / dist) * 26, y1 + (dy / dist) * 26
            ex, ey = x2 - (dx / dist) * 28, y2 - (dy / dist) * 28
            svg_edges.append(
                f'<path d="M {sx:.1f},{sy:.1f} Q {mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}" '
                f'fill="none" stroke="{stroke}" stroke-width="{sw}" marker-end="{marker}" />'
                f'<text x="{mx:.1f}" y="{my - 4:.1f}" fill="{"#fde047" if is_active else "#cbd5e1"}" font-size="9.5" font-weight="600" text-anchor="middle">{lbl_txt[:20]}</text>'
            )

    max_freq = max(state_usage.values(), default=1)
    svg_nodes = []
    for s in states:
        x, y = coords[s]
        freq = state_usage.get(s, 0)
        rad = 21 + min(7, int(round((freq / max(1, max_freq)) * 7)))
        is_act = s == active_state

        if s == tm.accept_state:
            fill, stroke = "#14532d", "#4ade80"
        elif s == tm.reject_state:
            fill, stroke = "#450a0a", "#f87171"
        elif s == tm.start_state:
            fill, stroke = "#1e3a8a", "#60a5fa"
        else:
            fill, stroke = "#1e293b", "#64748b"

        if is_act:
            stroke = "#f3c63f"

        glow = 'filter="url(#goldGlow)"' if is_act else ""
        dbl = (
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad - 4}" fill="none" stroke="{stroke}" stroke-width="1.5" />'
            if s in (tm.accept_state, tm.reject_state)
            else ""
        )
        start_arr = (
            f'<line x1="{x - rad - 24:.1f}" y1="{y:.1f}" x2="{x - rad - 3:.1f}" y2="{y:.1f}" stroke="#60a5fa" stroke-width="2.2" marker-end="url(#arrBlue)" />'
            if s == tm.start_state
            else ""
        )
        svg_nodes.append(
            f"{start_arr}"
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad}" fill="{fill}" stroke="{stroke}" stroke-width="{3 if is_act else 2}" {glow} />'
            f"{dbl}"
            f'<text x="{x:.1f}" y="{y + 4:.1f}" fill="#f8fafc" font-size="10.5" font-weight="700" text-anchor="middle">{s[:9]}</text>'
        )

    svg = f"""
    <div style="background:#101624; border:1px solid #243047; border-radius:14px; padding:8px;">
      <svg viewBox="0 0 {W} {H}" style="width:100%; height:auto; display:block;">
        <defs>
          <marker id="arrGray" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/>
          </marker>
          <marker id="arrGold" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#f3c63f"/>
          </marker>
          <marker id="arrBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#60a5fa"/>
          </marker>
          <filter id="goldGlow" x="-40%" y="-40%" width="180%" height="180%">
            <feDropShadow dx="0" dy="0" stdDeviation="5" flood-color="#f3c63f" flood-opacity="0.8"/>
          </filter>
        </defs>
        {''.join(svg_edges)}
        {''.join(svg_nodes)}
      </svg>
    </div>
    """
    components.html(svg, height=345, scrolling=False)


def _render_config_graph_or_ntm_tree(result: Dict[str, Any]) -> None:
    """Render either the DTM Configuration Cycle Graph or the NTM BFS Computation Tree."""
    if result["machine_type"] == "NTM":
        tree = result["tree"]
        nodes = tree["nodes"]
        edges = tree["edges"]
        acc_set = set(result["accepting_path_ids"])

        by_depth: Dict[int, List[Dict[str, Any]]] = {}
        for nd in nodes:
            by_depth.setdefault(nd["depth"], []).append(nd)

        max_d = max(by_depth.keys(), default=0)
        W = 860
        H = max(320, (max_d + 1) * 76 + 40)
        pos: Dict[int, tuple[float, float]] = {}
        for d, layer in by_depth.items():
            y = 42 + d * 72
            for idx, nd in enumerate(layer):
                x = (W / (len(layer) + 1)) * (idx + 1)
                pos[nd["id"]] = (x, y)

        e_svg = []
        for e in edges:
            x1, y1 = pos[e["from"]]
            x2, y2 = pos[e["to"]]
            on_acc = e["from"] in acc_set and e["to"] in acc_set and result["status"] == "ACCEPT"
            col = "#4ade80" if on_acc else "#475569"
            sw = "2.8" if on_acc else "1.3"
            e_svg.append(
                f'<line x1="{x1:.1f}" y1="{y1 + 16:.1f}" x2="{x2:.1f}" y2="{y2 - 16:.1f}" stroke="{col}" stroke-width="{sw}" />'
                f'<text x="{(x1 + x2)/2:.1f}" y="{(y1 + y2)/2:.1f}" fill="{"#86efac" if on_acc else "#94a3b8"}" font-size="9" text-anchor="middle">{e["label"]}</text>'
            )

        n_svg = []
        for nd in nodes:
            x, y = pos[nd["id"]]
            st_lbl = nd["status"]
            if st_lbl == "ACCEPT":
                fill, stroke = "#14532d", "#4ade80"
            elif st_lbl == "REJECT":
                fill, stroke = "#450a0a", "#f87171"
            elif nd["id"] in acc_set and result["status"] == "ACCEPT":
                fill, stroke = "#1e3a5f", "#4ade80"
            else:
                fill, stroke = "#1e293b", "#64748b"
            n_svg.append(
                f'<rect x="{x - 54:.1f}" y="{y - 16:.1f}" width="108" height="32" rx="8" fill="{fill}" stroke="{stroke}" stroke-width="2" />'
                f'<text x="{x:.1f}" y="{y + 4:.1f}" fill="#f8fafc" font-size="10" font-weight="700" text-anchor="middle">{nd["formal"][:14]}</text>'
            )

        components.html(
            f'<div style="background:#101624; border:1px solid #243047; border-radius:14px; padding:10px; overflow:auto;">'
            f'<svg viewBox="0 0 {W} {H}" style="width:100%; min-width:680px; height:auto;">{"".join(e_svg)}{"".join(n_svg)}</svg></div>',
            height=min(520, H + 25),
            scrolling=True,
        )
        return

    # Deterministic Configuration Graph (exposes repeated-configuration cycles!)
    cg = result["config_graph"]
    nodes = cg["nodes"][:28]
    node_ids = {n["id"] for n in nodes}
    edges = [e for e in cg["edges"] if e["from"] in node_ids and e["to"] in node_ids]

    cols_per_row = 5
    W = 860
    rows = math.ceil(len(nodes) / cols_per_row)
    H = max(210, rows * 88 + 50)
    pos = {}
    for idx, nd in enumerate(nodes):
        r, c = divmod(idx, cols_per_row)
        x = 95 + c * 165
        y = 52 + r * 86
        pos[nd["id"]] = (x, y)

    e_svg = []
    for e in edges:
        x1, y1 = pos[e["from"]]
        x2, y2 = pos[e["to"]]
        if e["is_cycle"]:
            # Prominent red curved cycle edge!
            e_svg.append(
                f'<path d="M {x1:.1f},{y1 - 18:.1f} Q {(x1 + x2)/2:.1f},{min(y1, y2) - 60:.1f} {x2:.1f},{y2 - 18:.1f}" '
                f'fill="none" stroke="#fb923c" stroke-width="3" stroke-dasharray="6,4" marker-end="url(#cgCycle)" />'
                f'<text x="{(x1 + x2)/2:.1f}" y="{min(y1, y2) - 42:.1f}" fill="#fb923c" font-size="11" font-weight="800" text-anchor="middle">INFINITE LOOP CYCLE</text>'
            )
        else:
            e_svg.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#475569" stroke-width="1.8" marker-end="url(#cgArr)" />'
            )

    n_svg = []
    for nd in nodes:
        x, y = pos[nd["id"]]
        st_lbl = nd["status"]
        fill, stroke = {
            "ACCEPT": ("#14532d", "#4ade80"),
            "REJECT": ("#450a0a", "#f87171"),
            "LOOP": ("#431407", "#fb923c"),
        }.get(st_lbl, ("#1e293b", "#60a5fa"))
        n_svg.append(
            f'<rect x="{x - 62:.1f}" y="{y - 18:.1f}" width="124" height="36" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="2" />'
            f'<text x="{x:.1f}" y="{y - 2:.1f}" fill="#f3c63f" font-size="9.5" font-weight="800" text-anchor="middle">C{nd["id"]} ({nd["state"]})</text>'
            f'<text x="{x:.1f}" y="{y + 11:.1f}" fill="#e2e8f0" font-size="9.5" text-anchor="middle">{nd["formal"][:16]}</text>'
        )

    components.html(
        f'<div style="background:#101624; border:1px solid #243047; border-radius:14px; padding:10px;">'
        f'<svg viewBox="0 0 {W} {H}" style="width:100%; height:auto;">'
        f'<defs>'
        f'<marker id="cgArr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/></marker>'
        f'<marker id="cgCycle" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M 0 1 L 10 5 L 0 9 z" fill="#fb923c"/></marker>'
        f'</defs>{"".join(e_svg)}{"".join(n_svg)}</svg></div>',
        height=min(420, H + 24),
        scrolling=True,
    )


def _build_transition_matrix(tm: TuringMachine) -> pd.DataFrame:
    """Layer 3: Build formal Transition-Rule Matrix (States × Read Symbols)."""
    if tm.machine_type in ("DTM", "NTM"):
        cols = tm.tape_alphabet
        rows = []
        for s in tm.states:
            if s in (tm.accept_state, tm.reject_state):
                continue
            row = {"State": s}
            for sym in cols:
                val = tm.transitions.get((s, sym))
                if val is None:
                    row[sym] = "—"
                elif tm.machine_type == "DTM":
                    ns, w, m = val
                    row[sym] = f"{w}, {m}, {ns}"
                else:
                    row[sym] = " | ".join(f"{w},{m},{ns}" for ns, w, m in val)
            rows.append(row)
        return pd.DataFrame(rows)

    # Multi-tape transition table
    rows = []
    for (s, reads), (ns, writes, moves) in tm.transitions.items():
        rows.append({
            "State": s,
            "Read (T1..Tk)": ", ".join(reads),
            "Write (T1..Tk)": ", ".join(writes),
            "Move (T1..Tk)": ", ".join(moves),
            "Next State": ns,
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Main Streamlit Page
# ---------------------------------------------------------------------------
def show_turing_lab_page(page_header, stat_card):
    page_header(
        "TM",
        "Turing Machine Computational Explorer",
        "Interactive Research Framework for Deterministic (DTM), Nondeterministic (NTM), and Multi-Tape Turing Machines",
    )

    presets = build_presets()
    preset_names = list(presets.keys())

    # Top Machine Selector & Input Bar
    c1, c2, c3, c4 = st.columns([2.2, 1.4, 0.9, 0.9])
    with c1:
        selected_name = st.selectbox("Select Formal Machine Preset", preset_names, index=0)
    base_tm = st.session_state.get("tm_custom_override") or presets[selected_name]
    if st.session_state.get("tm_last_preset") != selected_name:
        st.session_state["tm_last_preset"] = selected_name
        st.session_state.pop("tm_custom_override", None)
        base_tm = presets[selected_name]
        st.session_state["tm_input_str"] = base_tm.default_input
        st.session_state["tm_step_idx"] = 0

    with c2:
        input_str = st.text_input("Input Tape String (w ∈ Σ*)", value=st.session_state.get("tm_input_str", base_tm.default_input))
        st.session_state["tm_input_str"] = input_str
    with c3:
        max_steps = st.number_input("Step Cutoff", min_value=10, max_value=1000, value=200, step=20)
    with c4:
        st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
        run_clicked = st.button("Execute Machine", type="primary", use_container_width=True)

    st.caption(f"**{base_tm.machine_type}** ({base_tm.num_tapes}-Tape) — {base_tm.description}")

    # Formal 7-Tuple Display
    st.markdown(
        f"""
        <div style="background:#141b2b; border:1px solid #243047; border-radius:10px; padding:8px 14px; font-size:12px; color:#cbd5e1; margin-bottom:10px;">
          <b>M = (Q, Σ, Γ, δ, q₀, q_accept, q_reject)</b> &nbsp;•&nbsp;
          <b>|Q|</b>={len(base_tm.states)} &nbsp;•&nbsp;
          <b>Σ</b>={{{', '.join(base_tm.input_alphabet)}}} &nbsp;•&nbsp;
          <b>Γ</b>={{{', '.join(base_tm.tape_alphabet)}}} &nbsp;•&nbsp;
          <b>q₀</b>={base_tm.start_state} &nbsp;•&nbsp;
          <span style="color:#4ade80;"><b>q_accept</b>={base_tm.accept_state}</span> &nbsp;•&nbsp;
          <span style="color:#f87171;"><b>q_reject</b>={base_tm.reject_state}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Execute automatically on first load or when Run clicked / input changed
    run_sig = f"{base_tm.name}|{base_tm.machine_type}|{input_str}|{max_steps}|{len(base_tm.transitions)}"
    if run_clicked or st.session_state.get("tm_run_sig") != run_sig:
        if base_tm.machine_type == "NTM":
            res = run_nondeterministic(base_tm, input_str, max_depth=min(22, int(max_steps)), max_nodes=240)
        else:
            res = run_deterministic(base_tm, input_str, max_steps=int(max_steps))
        st.session_state["tm_result"] = res
        st.session_state["tm_run_sig"] = run_sig
        st.session_state["tm_step_idx"] = 0
        log_feature_access(
            feature_name="Turing Machine Lab",
            action_type=f"run_{base_tm.machine_type.lower()}",
            session_id=st.session_state.get("olap_session_id", "default"),
            duration_sec=0.1,
            model_or_engine=f"tm_{base_tm.machine_type.lower()}",
            details=f"{base_tm.name}('{input_str}') -> {res['status']} in {res['steps']} steps",
        )

    res = st.session_state["tm_result"]
    history = res["history"]
    max_idx = max(0, len(history) - 1)

    # Top KPI Summary Cards
    status_color = {"ACCEPT": "#00897b", "REJECT": "#d93025", "LOOP": "#f29900"}.get(res["status"], "#1a73e8")
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        stat_card("Verdict", res["status"], color=status_color)
    with k2:
        stat_card("Steps Executed", str(res["steps"]), color="#1a73e8")
    with k3:
        stat_card("Max Tape Space", f"{res['max_space']} cells", color="#7c4dff")
    with k4:
        valid_txt = "✓ Valid δ" if res["trace_valid"] else f"✕ {len(res['trace_errors'])} err"
        stat_card("Trace Validator", valid_txt, color="#00897b" if res["trace_valid"] else "#d93025")

    if res.get("loop_detected"):
        ci = res["cycle_info"]
        st.warning(f"**Infinite Loop Formally Detected:** Configuration at Step `C{ci['from_step']}` exactly repeats `C{ci['revisits_step']}` — halting execution.")
    elif res.get("rejection_reason"):
        st.error(f"**Rejection Diagnostic:** {res['rejection_reason']}")

    st.markdown("")
    tab_sync, tab_graph, tab_analytics, tab_editor = st.tabs([
        "Synchronized 4-View Explorer",
        "NTM Computation Tree" if base_tm.machine_type == "NTM" else "Configuration Cycle Graph",
        "Complexity & 1-Tape vs 2-Tape Lab",
        "Custom 7-Tuple Machine Editor",
    ])

    # =========================================================================
    # TAB 1: SYNCHRONIZED 4-VIEW EXECUTION
    # =========================================================================
    with tab_sync:
        # Synchronized Step Controls
        cur_step = min(max_idx, int(st.session_state.get("tm_step_idx", 0)))
        sc1, sc2, sc3, sc4, sc5 = st.columns([0.8, 0.8, 3.2, 0.8, 0.8])
        if sc1.button("⏮ Start", use_container_width=True):
            cur_step = 0
        if sc2.button("◀ Prev", use_container_width=True):
            cur_step = max(0, cur_step - 1)
        if sc4.button("Next ▶", use_container_width=True):
            cur_step = min(max_idx, cur_step + 1)
        if sc5.button("End ⏭", use_container_width=True):
            cur_step = max_idx
        with sc3:
            if max_idx > 0:
                cur_step = st.slider("Scrub Configuration Cᵢ (Updates all 4 views simultaneously)", 0, max_idx, cur_step)
        st.session_state["tm_step_idx"] = cur_step

        snap = history[cur_step]

        # Layer 1: Tape & Head
        st.markdown("#### Layer 1: Tape-Space View")
        _render_tape_view(base_tm, snap)

        st.markdown("")
        # Layer 2 & Layer 3 side-by-side
        l2_col, l3_col = st.columns([1.25, 1.0])
        with l2_col:
            st.markdown("#### Layer 2: State-Space Graph")
            _render_state_graph_svg(base_tm, snap["state"], snap.get("applied_rule"), res["state_usage"])
        with l3_col:
            st.markdown("#### Layer 3: Transition-Rule Matrix (δ)")
            t_df = _build_transition_matrix(base_tm)
            st.dataframe(t_df, use_container_width=True, hide_index=True, height=340)

        # Layer 4: Computation History & Export
        st.markdown("#### Layer 4: Computation History Timeline")
        hist_rows = [
            {
                "Step": f"C{h['step']}",
                "State": h["state"],
                "Formal Configuration": h["formal"],
                "Transition Applied": h.get("applied_rule") or "Initial",
                "Space": h["space_used"],
                "Status": h["status"],
            }
            for h in history
        ]
        hist_df = pd.DataFrame(hist_rows)
        st.dataframe(hist_df, use_container_width=True, hide_index=True, height=240)

        ex1, ex2, ex3 = st.columns(3)
        ex1.download_button(
            "Export Computation Trace (JSON)",
            data=json.dumps({"machine": base_tm.to_dict(), "input": input_str, "status": res["status"], "trace": hist_rows}, indent=2).encode("utf-8"),
            file_name=f"tm_trace_{base_tm.machine_type.lower()}.json",
            mime="application/json",
            use_container_width=True,
        )
        ex2.download_button(
            "Export Computation Trace (CSV)",
            data=hist_df.to_csv(index=False).encode("utf-8"),
            file_name=f"tm_trace_{base_tm.machine_type.lower()}.csv",
            mime="text/csv",
            use_container_width=True,
        )
        if ex3.button("Send Trace → Video Studio", type="primary", use_container_width=True):
            timeline = st.session_state.setdefault("nle_timeline", [])
            # Sample up to 6 key configurations (always including C0 and final C_n)
            pick_indices = list(range(len(history))) if len(history) <= 6 else sorted(
                {0, len(history) - 1, *[int(round(i * (len(history) - 1) / 5)) for i in range(1, 5)]}
            )
            for idx in pick_indices:
                h = history[idx]
                timeline.append({
                    "id": uuid.uuid4().hex[:6],
                    "type": "motion_scene",
                    "label": f"TM C{h['step']} ({h['state']})",
                    "tag": f"STEP C{h['step']} • {h['status']}",
                    "title": f"{base_tm.name}: {h['formal']}",
                    "body": f"State: {h['state']} | Rule: {h.get('applied_rule') or 'Initial Configuration'} | Tape Space: {h['space_used']} cells.",
                    "narration": f"Step {h['step']}. Machine is in state {h['state']}. {h.get('applied_rule') or 'Starting configuration.'}",
                    "theme": "Blueprint Tech",
                    "duration": 3.0,
                    "transition": "Crossfade",
                    "transition_dur": 0.5,
                })
            st.success(f"Sent {len(pick_indices)} Turing configuration scenes to **Video Studio → NLE Timeline**!")

    # =========================================================================
    # TAB 2: CONFIGURATION GRAPH (DTM) OR COMPUTATION TREE (NTM)
    # =========================================================================
    with tab_graph:
        if base_tm.machine_type == "NTM":
            st.subheader("Nondeterministic BFS Computation Tree")
            st.caption(
                f"Explored **{res['total_nodes']}** configuration nodes up to depth **{res['depth_reached']}** "
                f"(max branching factor: **{res['max_branching_factor']}**). "
                "Green path highlights the shortest accepting computation branch."
            )
        else:
            st.subheader("Configuration Graph & Formal Cycle Detection")
            st.caption("Each node is a unique configuration Cᵢ. Repeated configurations form a highlighted orange cycle edge proving an infinite loop.")
        _render_config_graph_or_ntm_tree(res)

    # =========================================================================
    # TAB 3: RESEARCH COMPLEXITY & 1-TAPE VS 2-TAPE BENCHMARK
    # =========================================================================
    with tab_analytics:
        a1, a2 = st.columns(2)
        with a1:
            st.subheader("Tape Space Growth Over Time")
            st.line_chart(pd.DataFrame({"Tape Cells Visited": res["space_curve"]}))
        with a2:
            st.subheader("State Visit Frequency")
            st.bar_chart(pd.Series(res["state_usage"], name="Visits"))

        if res["rule_usage"]:
            st.subheader("Transition Rule Usage Frequency")
            rule_df = pd.DataFrame(
                [{"Transition Rule": k, "Executions": v} for k, v in sorted(res["rule_usage"].items(), key=lambda x: -x[1])]
            )
            st.dataframe(rule_df, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("Empirical Experiment: 1-Tape O(n²) vs 2-Tape O(n) Palindrome Complexity")
        st.caption("Runs identical palindromes of increasing length n = 2..14 on both the 1-Tape DTM and 2-Tape TM to expose quadratic vs linear time complexity.")
        if st.button("Run 1-Tape vs 2-Tape Benchmark", type="primary"):
            tm1 = presets["DTM: Palindrome Checker (1-Tape)"]
            tm2 = presets["2-Tape TM: Palindrome Checker (O(n))"]
            bench = []
            for half_len in range(1, 8):
                half = ("ab" * half_len)[:half_len]
                w = half + half[::-1]
                r1 = run_deterministic(tm1, w, max_steps=1000)
                r2 = run_deterministic(tm2, w, max_steps=1000)
                bench.append({
                    "Input Length (n)": len(w),
                    "Input": w,
                    "1-Tape Steps O(n²)": r1["steps"],
                    "2-Tape Steps O(n)": r2["steps"],
                    "Speedup": f"{r1['steps'] / max(1, r2['steps']):.2f}×",
                })
            bdf = pd.DataFrame(bench)
            st.dataframe(bdf, use_container_width=True, hide_index=True)
            st.line_chart(bdf.set_index("Input Length (n)")[["1-Tape Steps O(n²)", "2-Tape Steps O(n)"]])

    # =========================================================================
    # TAB 4: CUSTOM 7-TUPLE MACHINE DESIGNER + OLLAMA GENERATOR
    # =========================================================================
    with tab_editor:
        if is_showcase_mode():
            st.info(
                "Plain-English 7-Tuple TM synthesis via local Ollama is available in the Desktop AI Lab App. "
                "Use the full 7-Tuple JSON Machine Designer below to create, edit, validate, and run any custom Turing Machine live."
            )
        else:
            st.subheader("Generate Formal 7-Tuple TM from Plain English (Local Ollama)")
            g1, g2, g3 = st.columns([2.6, 1.0, 1.0])
            nl_spec = g1.text_input(
                "Describe the Turing Machine",
                placeholder="e.g. A deterministic TM that accepts binary strings with an even number of 1s",
                key="tm_nl_spec",
            )
            nl_model = g2.selectbox("Ollama Model", ["mistral:latest", "llama3:latest", "qwen3:14b"], index=0, key="tm_nl_model")
            with g3:
                st.markdown("<div style='height:28px;'></div>", unsafe_allow_html=True)
                if st.button("Generate TM JSON", use_container_width=True, disabled=(not nl_spec.strip())):
                    prompt = (
                        f"Design a formal single-tape DTM for: {nl_spec.strip()}.\n"
                        "Return ONLY valid JSON with keys: name, description, machine_type ('DTM'), num_tapes (1), "
                        "states (list), input_alphabet (list), tape_alphabet (list including '_'), blank ('_'), "
                        "start_state, accept_state ('q_accept'), reject_state ('q_reject'), default_input, and "
                        "transitions (list of {state, read, next_state, write, move} where move is 'L','R','S')."
                    )
                    with st.spinner(f"Generating formal 7-tuple machine with {nl_model}..."):
                        try:
                            resp = requests.post(
                                "http://localhost:11434/api/chat",
                                json={"model": nl_model, "messages": [{"role": "user", "content": prompt}], "stream": False},
                                timeout=60,
                            )
                            resp.raise_for_status()
                            txt = resp.json().get("message", {}).get("content", "")
                            match = re.search(r"\{.*\}", txt, re.S)
                            if not match:
                                raise ValueError("Ollama did not return a JSON object.")
                            gen_tm = TuringMachine.from_dict(json.loads(match.group(0)))
                            st.session_state["tm_custom_override"] = gen_tm
                            st.session_state["tm_input_str"] = gen_tm.default_input
                            st.session_state["tm_run_sig"] = ""
                            st.success(f"Generated & loaded: {gen_tm.name}")
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Ollama TM generation failed: {exc}")

            st.divider()
        st.subheader("Edit or Define Any Custom 7-Tuple Turing Machine (JSON)")
        raw_json = st.text_area(
            "Formal 7-Tuple JSON Definition",
            value=json.dumps(base_tm.to_dict(), indent=2),
            height=360,
        )
        ec1, ec2 = st.columns(2)
        if ec1.button("Load Custom Machine", type="primary", use_container_width=True):
            try:
                custom_tm = TuringMachine.from_dict(json.loads(raw_json))
                st.session_state["tm_custom_override"] = custom_tm
                st.session_state["tm_run_sig"] = ""
                st.success(f"Loaded custom {custom_tm.machine_type}: {custom_tm.name}")
                st.rerun()
            except Exception as exc:
                st.error(f"Invalid machine JSON: {exc}")
        if ec2.button("Reset to Preset", use_container_width=True):
            st.session_state.pop("tm_custom_override", None)
            st.session_state["tm_run_sig"] = ""
            st.rerun()
