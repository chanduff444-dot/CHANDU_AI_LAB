"""
Chandu AI Lab — Compiler & Automata Workbench Page
==================================================
Companion to Turing Machine Lab covering the full Chomsky Hierarchy & Compiler Front-End:
  Tab 1: Regex -> ε-NFA (Thompson) -> DFA (Subset) -> Minimized DFA + Live Simulation
  Tab 2: Pushdown Automaton (PDA) with Animated Visual LIFO Stack Tower
  Tab 3: Context-Free Grammar (CFG) Hierarchical Parse Tree + FIRST & FOLLOW Sets
"""

from __future__ import annotations

import math
from typing import Any, Dict, List, Set

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from core.automata_engine import (
    CFG_PRESETS,
    EPS,
    build_pda_presets,
    compute_first_follow,
    minimize_dfa,
    nfa_to_dfa,
    parse_cfg_text,
    parse_cfg_tree,
    regex_to_nfa,
    run_pda,
    simulate_dfa,
)
from core.olap_warehouse import log_feature_access


def _render_fa_svg(automaton: Dict[str, Any], highlight_states: Set[str] | None = None) -> None:
    """Render an ε-NFA, DFA, or Minimized DFA as a clean dark-mode SVG directed graph."""
    states = list(automaton["states"])
    n = max(1, len(states))
    W, H = 760, 340
    cx, cy = W / 2, H / 2
    rx, ry = min(295, 110 + n * 24), min(122, 85 + n * 5)

    coords = {}
    for i, s in enumerate(states):
        ang = -math.pi + (2 * math.pi * i) / n
        coords[s] = (cx + rx * math.cos(ang), cy + ry * math.sin(ang))

    # Merge parallel edges between (u, v)
    edge_map: Dict[tuple[str, str], List[str]] = {}
    trans = automaton["transitions"]
    if automaton["kind"] == "ε-NFA":
        for u, sym_dict in trans.items():
            for sym, targets in sym_dict.items():
                for v in targets:
                    edge_map.setdefault((u, v), []).append(sym)
    else:
        for u, sym_dict in trans.items():
            for sym, v in sym_dict.items():
                edge_map.setdefault((u, v), []).append(sym)

    hl = highlight_states or set()
    e_svg = []
    for (u, v), syms in edge_map.items():
        if u not in coords or v not in coords:
            continue
        x1, y1 = coords[u]
        x2, y2 = coords[v]
        lbl = ",".join(sorted(set(syms)))
        active = u in hl and v in hl
        col = "#f3c63f" if active else "#475569"
        sw = "2.5" if active else "1.4"
        mk = "url(#faGold)" if active else "url(#faGray)"

        if u == v:
            dx, dy = x1 - cx, y1 - cy
            dlen = math.hypot(dx, dy) or 1.0
            ux, uy = dx / dlen, dy / dlen
            lx, ly = x1 + ux * 42, y1 + uy * 42
            e_svg.append(
                f'<path d="M {x1 - uy*11:.1f},{y1 + ux*11:.1f} Q {lx:.1f},{ly:.1f} {x1 + uy*11:.1f},{y1 - ux*11:.1f}" '
                f'fill="none" stroke="{col}" stroke-width="{sw}" marker-end="{mk}" />'
                f'<text x="{lx:.1f}" y="{ly:.1f}" fill="{"#fde047" if active else "#94a3b8"}" font-size="10" font-weight="700" text-anchor="middle">{lbl}</text>'
            )
        else:
            dx, dy = x2 - x1, y2 - y1
            dist = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / dist, dx / dist
            curve = 20 if (v, u) in edge_map else 6
            mx, my = (x1 + x2) / 2 + nx * curve, (y1 + y2) / 2 + ny * curve
            sx, sy = x1 + (dx / dist) * 22, y1 + (dy / dist) * 22
            ex, ey = x2 - (dx / dist) * 24, y2 - (dy / dist) * 24
            e_svg.append(
                f'<path d="M {sx:.1f},{sy:.1f} Q {mx:.1f},{my:.1f} {ex:.1f},{ey:.1f}" '
                f'fill="none" stroke="{col}" stroke-width="{sw}" marker-end="{mk}" />'
                f'<text x="{mx:.1f}" y="{my - 4:.1f}" fill="{"#fde047" if active else "#cbd5e1"}" font-size="10" font-weight="700" text-anchor="middle">{lbl}</text>'
            )

    n_svg = []
    for s in states:
        x, y = coords[s]
        is_acc = s in automaton["accept"]
        is_start = s == automaton["start"]
        is_hl = s in hl
        fill = "#14532d" if is_acc else ("#1e3a8a" if is_start else "#1e293b")
        stroke = "#f3c63f" if is_hl else ("#4ade80" if is_acc else ("#60a5fa" if is_start else "#64748b"))
        dbl = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="17" fill="none" stroke="{stroke}" stroke-width="1.5" />' if is_acc else ""
        start_arr = (
            f'<line x1="{x - 42:.1f}" y1="{y:.1f}" x2="{x - 24:.1f}" y2="{y:.1f}" stroke="#60a5fa" stroke-width="2.2" marker-end="url(#faBlue)" />'
            if is_start
            else ""
        )
        n_svg.append(
            f"{start_arr}"
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="21" fill="{fill}" stroke="{stroke}" stroke-width="{2.8 if is_hl else 1.8}" />'
            f"{dbl}"
            f'<text x="{x:.1f}" y="{y + 4:.1f}" fill="#f8fafc" font-size="10.5" font-weight="700" text-anchor="middle">{s}</text>'
        )

    html = f"""
    <div style="background:#101624; border:1px solid #243047; border-radius:14px; padding:8px;">
      <svg viewBox="0 0 {W} {H}" style="width:100%; height:auto;">
        <defs>
          <marker id="faGray" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#475569"/></marker>
          <marker id="faGold" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#f3c63f"/></marker>
          <marker id="faBlue" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#60a5fa"/></marker>
        </defs>
        {''.join(e_svg)}{''.join(n_svg)}
      </svg>
    </div>
    """
    components.html(html, height=345, scrolling=False)


def _render_parse_tree_svg(tree: Dict[str, Any]) -> None:
    """Render a hierarchical CFG Parse Tree as a clean SVG diagram."""
    nodes: List[Dict[str, Any]] = []
    edges: List[tuple[int, int]] = []
    leaf_x = 0

    def _layout(node: Dict[str, Any], depth: int) -> int:
        nonlocal leaf_x
        nid = len(nodes)
        nodes.append({"id": nid, "label": node["label"], "depth": depth, "x": 0.0, "is_leaf": not node.get("children")})
        children = node.get("children") or []
        if not children:
            nodes[nid]["x"] = float(leaf_x)
            leaf_x += 1
        else:
            child_ids = []
            for ch in children:
                cid = _layout(ch, depth + 1)
                edges.append((nid, cid))
                child_ids.append(cid)
            nodes[nid]["x"] = sum(nodes[c]["x"] for c in child_ids) / len(child_ids)
        return nid

    _layout(tree, 0)
    max_d = max((n["depth"] for n in nodes), default=0)
    total_leaves = max(1, leaf_x)
    W = max(640, total_leaves * 84 + 60)
    H = max(280, (max_d + 1) * 72 + 40)

    def _px(nx: float) -> float:
        return 45 + nx * ((W - 90) / max(1, total_leaves - 1)) if total_leaves > 1 else W / 2

    def _py(d: int) -> float:
        return 36 + d * 68

    e_svg = [
        f'<line x1="{_px(nodes[u]["x"]):.1f}" y1="{_py(nodes[u]["depth"]) + 16:.1f}" '
        f'x2="{_px(nodes[v]["x"]):.1f}" y2="{_py(nodes[v]["depth"]) - 16:.1f}" stroke="#475569" stroke-width="1.8" />'
        for u, v in edges
    ]
    n_svg = []
    for nd in nodes:
        x, y = _px(nd["x"]), _py(nd["depth"])
        is_leaf = nd["is_leaf"]
        fill = "#14532d" if (is_leaf and nd["label"] != EPS) else ("#1e293b" if nd["label"] == EPS else "#1e3a8a")
        stroke = "#4ade80" if (is_leaf and nd["label"] != EPS) else ("#64748b" if nd["label"] == EPS else "#f3c63f")
        n_svg.append(
            f'<rect x="{x - 24:.1f}" y="{y - 16:.1f}" width="48" height="32" rx="9" fill="{fill}" stroke="{stroke}" stroke-width="2" />'
            f'<text x="{x:.1f}" y="{y + 5:.1f}" fill="#f8fafc" font-size="12" font-weight="700" text-anchor="middle">{nd["label"]}</text>'
        )

    components.html(
        f'<div style="background:#101624; border:1px solid #243047; border-radius:14px; padding:10px; overflow:auto;">'
        f'<svg viewBox="0 0 {W} {H}" style="width:100%; min-width:560px; height:auto;">{"".join(e_svg)}{"".join(n_svg)}</svg></div>',
        height=min(480, H + 26),
        scrolling=True,
    )


def show_automata_workbench_page(page_header, stat_card):
    page_header(
        "Automata",
        "Compiler & Automata Workbench",
        "Regex → ε-NFA → DFA → Minimized DFA, Pushdown Automata (Animated Stack), and CFG Parse Trees + FIRST/FOLLOW Sets",
    )

    tab_re, tab_pda, tab_cfg = st.tabs([
        "Regex → NFA → DFA → Min-DFA",
        "Pushdown Automaton (Animated Stack)",
        "CFG Parse Tree & FIRST/FOLLOW",
    ])

    # =========================================================================
    # TAB 1: REGEX -> e-NFA -> DFA -> MINIMIZED DFA
    # =========================================================================
    with tab_re:
        r1, r2, r3 = st.columns([1.4, 1.4, 1.2])
        re_presets = {
            "Ends with 'abb'": ("(a|b)*abb", "aabb"),
            "Binary ending in '00'": ("(0|1)*00", "10100"),
            "a followed by b or c*": ("a(b|c)*", "abcbc"),
            "Optional + Plus": ("a+b?c", "aaac"),
        }
        pick_re = r1.selectbox("Regex Preset", list(re_presets.keys()), index=0)
        def_rx, def_w = re_presets[pick_re]
        regex_in = r2.text_input("Regular Expression", value=def_rx, key=f"rx_{pick_re}")
        test_str = r3.text_input("Test String (w)", value=def_w, key=f"rxw_{pick_re}")

        try:
            nfa = regex_to_nfa(regex_in)
            dfa = nfa_to_dfa(nfa)
            mdfa = minimize_dfa(dfa)
            sim = simulate_dfa(mdfa, test_str)

            k1, k2, k3, k4 = st.columns(4)
            with k1:
                stat_card("ε-NFA States", str(len(nfa["states"])), color="#1a73e8")
            with k2:
                stat_card("DFA States", str(len(dfa["states"])), color="#7c4dff")
            with k3:
                stat_card("Minimized DFA", str(len(mdfa["states"])), color="#00897b")
            with k4:
                stat_card("Match Verdict", "ACCEPT" if sim["accepted"] else "REJECT", color="#00897b" if sim["accepted"] else "#d93025")

            st.markdown("")
            view_choice = st.radio("Inspect Automaton Stage", ["Minimized DFA", "Subset-Constructed DFA", "Thompson ε-NFA"], horizontal=True)
            chosen_fa = mdfa if view_choice == "Minimized DFA" else (dfa if view_choice == "Subset-Constructed DFA" else nfa)
            hl_set = set(sim["visited_states"]) if view_choice == "Minimized DFA" else None

            _render_fa_svg(chosen_fa, highlight_states=hl_set)

            tc1, tc2 = st.columns([1.2, 1.0])
            with tc1:
                st.subheader(f"{chosen_fa['kind']} Transition Table")
                rows = []
                for s in chosen_fa["states"]:
                    row = {"State": f"{'→ ' if s == chosen_fa['start'] else ''}{'* ' if s in chosen_fa['accept'] else ''}{s}"}
                    if "subset_labels" in chosen_fa:
                        row["NFA Subset"] = chosen_fa["subset_labels"].get(s, "")
                    if "merged_labels" in chosen_fa:
                        row["Merged DFA"] = chosen_fa["merged_labels"].get(s, "")
                    cols = chosen_fa["alphabet"] + ([EPS] if chosen_fa["kind"] == "ε-NFA" else [])
                    for sym in cols:
                        val = chosen_fa["transitions"].get(s, {}).get(sym)
                        row[sym] = ",".join(sorted(val)) if isinstance(val, set) else (val or "—")
                    rows.append(row)
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

            with tc2:
                st.subheader("Minimized DFA Simulation Trace")
                st.dataframe(pd.DataFrame(sim["trace"]), use_container_width=True, hide_index=True)

        except Exception as exc:
            st.error(f"Regex parse error: {exc}")

    # =========================================================================
    # TAB 2: PUSHDOWN AUTOMATON (PDA) WITH ANIMATED STACK
    # =========================================================================
    with tab_pda:
        pda_presets = build_pda_presets()
        p1, p2 = st.columns([1.8, 1.2])
        pda_name = p1.selectbox("Select PDA Preset", list(pda_presets.keys()), index=0)
        pda = pda_presets[pda_name]
        pda_in = p2.text_input("Input String", value=pda.default_input, key=f"pda_in_{pda_name}")
        st.caption(pda.description)

        pda_res = run_pda(pda, pda_in)
        hist = pda_res["history"]

        pk1, pk2, pk3 = st.columns(3)
        with pk1:
            stat_card("PDA Verdict", pda_res["status"], color="#00897b" if pda_res["accepted"] else "#d93025")
        with pk2:
            stat_card("Path Steps", str(pda_res["steps"]), color="#1a73e8")
        with pk3:
            stat_card("Explored Configs", str(pda_res["explored_configs"]), color="#f29900")

        max_p = max(0, len(hist) - 1)
        p_step = st.slider("Step Through Stack Execution", 0, max_p, max_p, key=f"pda_sl_{pda_name}_{pda_in}") if max_p > 0 else 0
        snap = hist[p_step]

        st_l, st_r = st.columns([1.0, 1.5])
        with st_l:
            st.markdown("#### Live LIFO Stack Tower")
            stack_blocks = []
            for idx, sym in enumerate(snap["stack"]):
                is_top = idx == 0
                bg = "rgba(243, 198, 63, 0.24)" if is_top else "#182235"
                bd = "#f3c63f" if is_top else "#334155"
                tag = " ← TOP" if is_top else ""
                stack_blocks.append(
                    f'<div style="background:{bg}; border:2px solid {bd}; border-radius:8px; padding:8px 14px; margin-bottom:6px; '
                    f'font-family:monospace; font-size:16px; font-weight:700; color:#f8fafc; text-align:center;">{sym}<span style="font-size:10px; color:#f3c63f;">{tag}</span></div>'
                )
            st.markdown(
                f'<div style="background:#101624; border:1px solid #243047; border-radius:14px; padding:14px;">'
                f'<div style="font-size:12px; color:#94a3b8; margin-bottom:8px;">State: <b style="color:#60a5fa;">{snap["state"]}</b> &nbsp;|&nbsp; Remaining: <code style="color:#fde047;">{snap["remaining"] or "ε"}</code></div>'
                f'{"".join(stack_blocks) or "<div style=color:#64748b;text-align:center;>Empty Stack</div>"}'
                f'<div style="font-size:11px; color:#94a3b8; margin-top:8px;">Rule: {snap["rule"]}</div></div>',
                unsafe_allow_html=True,
            )
        with st_r:
            st.markdown("#### PDA Computation History")
            pda_df = pd.DataFrame([
                {
                    "Step": f"C{h['step']}",
                    "State": h["state"],
                    "Consumed": h["consumed"] or "ε",
                    "Remaining": h["remaining"] or "ε",
                    "Stack (Top→Bot)": "".join(h["stack"]),
                    "Rule": h["rule"],
                }
                for h in hist
            ])
            st.dataframe(pda_df, use_container_width=True, hide_index=True)

    # =========================================================================
    # TAB 3: CFG PARSE TREE & FIRST/FOLLOW SETS
    # =========================================================================
    with tab_cfg:
        cfg_pick = st.selectbox("Select CFG Grammar Preset", list(CFG_PRESETS.keys()), index=0)
        cfg_def = CFG_PRESETS[cfg_pick]

        g1, g2 = st.columns([1.4, 1.0])
        with g1:
            g_text = st.text_area("Context-Free Grammar (BNF Rules)", value=cfg_def["grammar"], height=130, key=f"cfg_g_{cfg_pick}")
        with g2:
            start_sym = st.text_input("Start Symbol", value=cfg_def["start"], key=f"cfg_s_{cfg_pick}")
            tok_str = st.text_input("Space-Separated Input Tokens", value=cfg_def["input"], key=f"cfg_i_{cfg_pick}")

        prods, nts, terms = parse_cfg_text(g_text)
        if not prods or start_sym not in prods:
            st.warning("Provide valid grammar rules containing the Start Symbol.")
            return

        first_sets, follow_sets = compute_first_follow(prods, start_sym)
        tokens = [t for t in tok_str.split() if t]
        parsed = parse_cfg_tree(prods, start_sym, tokens)

        if parsed:
            tree, derivation = parsed
            st.success(f"**Valid Derivation Found!** ({len(derivation)} production steps)")
            st.markdown("#### Hierarchical Parse Tree")
            _render_parse_tree_svg(tree)
        else:
            st.error("Input token sequence could not be derived from this grammar.")
            derivation = []

        ff_col, der_col = st.columns([1.2, 1.0])
        with ff_col:
            st.subheader("Compiler FIRST & FOLLOW Sets")
            ff_df = pd.DataFrame([
                {
                    "Non-Terminal": nt,
                    "FIRST(X)": "{ " + ", ".join(sorted(first_sets.get(nt, set()))) + " }",
                    "FOLLOW(X)": "{ " + ", ".join(sorted(follow_sets.get(nt, set()))) + " }",
                }
                for nt in nts
            ])
            st.dataframe(ff_df, use_container_width=True, hide_index=True)

        with der_col:
            st.subheader("Leftmost Derivation Steps")
            if derivation:
                st.code("\n".join(f"{i + 1}. {step}" for i, step in enumerate(derivation)), language="text")
            else:
                st.caption("No derivation available.")
