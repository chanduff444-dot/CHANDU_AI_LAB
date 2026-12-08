"""
CK LABS (Chandu AI Lab) — AWSMD White Editorial Studio Home
===========================================================
Faithfully implements the crisp white architectural studio layout:
  - Top horizontal navbar (CK Labs | APPLIED AI · RESEARCH · SYSTEMS + quick links + Open Studio)
  - 2-column editorial hero with oversized cobalt-accent headline & sculptural architectural SVG
  - 6-column feature highlights strip with hairline dividers
  - Asymmetric "Explore the CK Labs Module Suite" grid (01 -> 05) with 1-click module launch
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any, Callable, Dict, List

import streamlit as st

from core.analytics import compute_scores, compute_stats, load_logs
from core.olap_warehouse import get_warehouse_summary
from core.ops_hub import get_system_telemetry
from core.storytelling_stage import render_ck_storytelling_stage


MODULE_GROUPS: List[Dict] = [
    {
        "num": "01",
        "title": "Core Intelligence",
        "accent": "#2563eb",
        "subtitle": "4 Modules",
        "items": [
            ("Brain", "Brain", "Hybrid local chat, auto-routing, Creator Mode, voice (Whisper)", "LLM + RAG"),
            ("Builder", "Builder", "AI app generator, multi-agent debate, auto-improve, live preview", "Debate Mode"),
            ("Knowledge", "Knowledge", "PDF upload, chunk, embed & RAG (ChromaDB)", "Vector RAG"),
            ("Neocortex", "Neocortex", "Offline concept learning (6 languages), TTS, visuals, HTML & video", "Multimodal"),
        ],
    },
    {
        "num": "02",
        "title": "Data & Parallel Operations",
        "accent": "#2563eb",
        "subtitle": "4 Modules",
        "items": [
            ("AI Operations Hub", "AI Operations Hub", "Parallel worker pool, DAG, multi-model fan-out, Gantt, SQLite history", "Live Ops"),
            ("OLAP Warehouse", "OLAP Warehouse", "Star schema, ETL, 3D OLAP cube, Pivot & SQL Explorer", "3D Cube"),
            ("Dashboard", "Dashboard", "Cognitive Skill Index (CSI), skill scores and diagnostics", "Telemetry"),
            ("Experiments", "Experiments", "Log ML runs, comparison charts, AI analysis, PDF report export", "MLOps"),
        ],
    },
    {
        "num": "03",
        "title": "CS, Theory & Simulation Labs",
        "accent": "#2563eb",
        "subtitle": "5 Modules",
        "items": [
            ("Turing Machine Lab", "Turing Machine Lab", "DTM, NTM (BFS), Multi-Tape, 4 views, trace validator & O(n²) vs O(n)", "Formal TM"),
            ("Automata Workbench", "Automata Workbench", "Regex → NFA → DFA → Min-DFA, PDA stack, CFG parse tree, FIRST/FOLLOW", "Compilers"),
            ("Game Lab", "Game Lab", "Q-Learning & DQN, GridWorld & Snake, episode replay, VS mode", "RL Agents"),
            ("Neural Network Visualiser", "Neural Network Visualiser", "Interactive NN architecture & layer activations", "Deep Learning"),
            ("Physics", "Physics", "Physics problem solver and interactive HTML simulations", "Simulation"),
        ],
    },
    {
        "num": "04",
        "title": "Creative Media",
        "accent": "#2563eb",
        "subtitle": "2 Modules",
        "items": [
            ("Video Studio", "Video Studio", "5-Phase local NLE: transitions, Color LUTs, TTS, auto-ducking, Karaoke, Code/Chart clips, Screen Recorder, PiP, Projects & GIF", "5-Phase NLE"),
            ("Game Lab Engine", "Game Lab Engine", "Visual 2D/2.5D scene editor, 22 components, physics, AI, When-If-Do events, WebAudio & standalone HTML5 export", "Game Engine"),
        ],
    },
    {
        "num": "05",
        "title": "System & DevTools",
        "accent": "#2563eb",
        "subtitle": "5 Modules",
        "items": [
            ("GitHub", "GitHub", "Browse repos, create repos, local Git, auto sync, token updater", "Git"),
            ("AI File Assistant", "AI File Assistant", "Summarize, analyze, write tests and security-check files", "Workspace"),
            ("Tool System", "Tool System", "AI-driven local tool & file creation runner", "Automation"),
            ("System Dashboard", "System Dashboard", "Live CPU/RAM monitor and runtime diagnostics", "Hardware"),
            ("System Setup", "System Setup", "First-run onboarding wizard & local cache warmup", "Setup"),
        ],
    },
]


@st.cache_data(show_spinner=False)
def _load_icon_b64() -> str:
    p = Path("assets") / "ck_labs_icon.png"
    if not p.exists():
        return ""
    return base64.b64encode(p.read_bytes()).decode("ascii")


def _module_anim_badge(page_key: str) -> str:
    """Return a unique, 60fps pure-CSS animated mini-visual tailored to each module."""
    if page_key == "Brain":
        inner = '<span style="width:11px;height:11px;border-radius:50%;background:#2563eb;animation:ckPulseRing 1.8s infinite;"></span>'
    elif page_key == "Builder":
        inner = (
            '<div style="display:flex;flex-direction:column;gap:3px;width:20px;">'
            '<span style="height:4px;border-radius:2px;background:#0b1528;animation:ckParallelBar 1.8s ease-in-out infinite;"></span>'
            '<span style="height:4px;border-radius:2px;background:#2563eb;animation:ckParallelBar 1.8s ease-in-out 0.6s infinite;"></span>'
            '</div>'
        )
    elif page_key == "Knowledge":
        inner = (
            '<div style="display:flex;flex-direction:column;gap:2px;animation:ckFloatSlow 2.6s ease-in-out infinite;">'
            '<span style="width:16px;height:3px;background:#2563eb;border-radius:2px;"></span>'
            '<span style="width:16px;height:3px;background:#60a5fa;border-radius:2px;"></span>'
            '<span style="width:16px;height:3px;background:#0b1528;border-radius:2px;"></span>'
            '</div>'
        )
    elif page_key == "Neocortex":
        inner = '<div style="width:18px;height:18px;border:2px solid #93c5fd;border-top-color:#2563eb;border-radius:50%;animation:ckSpinSlow 3s linear infinite;"></div>'
    elif page_key == "AI Operations Hub":
        inner = (
            '<div style="display:flex;flex-direction:column;gap:2.5px;width:22px;">'
            '<span style="height:3px;border-radius:2px;background:#2563eb;animation:ckParallelBar 1.4s ease-in-out infinite;"></span>'
            '<span style="height:3px;border-radius:2px;background:#0b1528;animation:ckParallelBar 1.9s ease-in-out 0.3s infinite;"></span>'
            '<span style="height:3px;border-radius:2px;background:#16a34a;animation:ckParallelBar 1.6s ease-in-out 0.6s infinite;"></span>'
            '</div>'
        )
    elif page_key == "OLAP Warehouse":
        inner = '<div style="width:15px;height:15px;border:2px solid #2563eb;border-radius:3px;animation:ckSpinSlow 6s linear infinite;background:rgba(37,99,235,0.12);"></div>'
    elif page_key in ("Dashboard", "Experiments"):
        inner = (
            '<div style="display:flex;align-items:flex-end;gap:2.5px;height:16px;">'
            '<span style="width:4px;height:14px;background:#0b1528;border-radius:2px;transform-origin:bottom;animation:ckEqualizer 1.3s ease-in-out infinite;"></span>'
            '<span style="width:4px;height:16px;background:#2563eb;border-radius:2px;transform-origin:bottom;animation:ckEqualizer 1.3s ease-in-out 0.25s infinite;"></span>'
            '<span style="width:4px;height:12px;background:#60a5fa;border-radius:2px;transform-origin:bottom;animation:ckEqualizer 1.3s ease-in-out 0.5s infinite;"></span>'
            '</div>'
        )
    elif page_key == "Turing Machine Lab":
        inner = (
            '<div style="display:flex;flex-direction:column;align-items:flex-start;gap:2px;width:22px;">'
            '<div style="display:flex;gap:2px;"><span style="width:5px;height:6px;border:1px solid #94a3b8;border-radius:1px;"></span>'
            '<span style="width:5px;height:6px;border:1px solid #2563eb;border-radius:1px;background:#dbeafe;"></span>'
            '<span style="width:5px;height:6px;border:1px solid #94a3b8;border-radius:1px;"></span></div>'
            '<span style="width:6px;height:4px;background:#2563eb;border-radius:1px;animation:ckTapeHead 1.8s ease-in-out infinite;"></span>'
            '</div>'
        )
    elif page_key == "Automata Workbench":
        inner = (
            '<div style="display:flex;align-items:center;gap:4px;">'
            '<span style="width:7px;height:7px;border-radius:50%;border:2px solid #0b1528;"></span>'
            '<span style="width:7px;height:7px;border-radius:50%;background:#2563eb;animation:ckPulseRing 1.9s infinite;"></span>'
            '</div>'
        )
    elif page_key == "Game Lab":
        inner = '<div style="width:18px;height:18px;position:relative;border:1px solid #cbd5e1;border-radius:3px;"><span style="position:absolute;top:2px;left:2px;width:6px;height:6px;background:#2563eb;border-radius:1.5px;animation:ckBounceDot 2.2s steps(4) infinite;"></span></div>'
    elif page_key == "Game Lab Engine":
        inner = (
            '<div style="width:20px;height:16px;position:relative;border:1.5px solid #0b1528;border-radius:3px;background:#f8f9fb;overflow:hidden;">'
            '<span style="position:absolute;bottom:2px;left:3px;width:5px;height:5px;border-radius:1.5px;background:#2563eb;animation:ckFloatSlow 1.4s ease-in-out infinite;"></span>'
            '<span style="position:absolute;top:3px;right:3px;width:4px;height:4px;border-radius:50%;background:#fb8c6c;animation:ckPulseRing 1.6s infinite;"></span>'
            '</div>'
        )
    elif page_key == "Video Studio":
        inner = (
            '<div style="width:22px;height:14px;border:1.5px solid #0b1528;border-radius:3px;position:relative;overflow:hidden;">'
            '<span style="position:absolute;top:0;bottom:0;left:2px;width:2.5px;background:#dc2626;animation:ckPlayhead 1.8s linear infinite;"></span>'
            '</div>'
        )
    elif page_key == "AI File Assistant":
        inner = (
            '<div style="width:16px;height:18px;border:1.5px solid #0b1528;border-radius:3px;position:relative;overflow:hidden;">'
            '<span style="position:absolute;left:1px;right:1px;top:2px;height:2px;background:#2563eb;animation:ckScanBeam 1.7s ease-in-out infinite;"></span>'
            '</div>'
        )
    elif page_key in ("Physics", "Neural Network Visualiser"):
        inner = '<div style="width:16px;height:16px;border:1.5px dashed #2563eb;border-radius:50%;animation:ckSpinSlow 5s linear infinite;display:flex;align-items:center;justify-content:center;"><span style="width:5px;height:5px;border-radius:50%;background:#0b1528;"></span></div>'
    else:
        inner = '<span style="width:9px;height:9px;border-radius:50%;background:#0b1528;animation:ckPulseRing 2.2s infinite;"></span>'
    return f'<div class="mod-anim-box">{inner}</div>'


def _architectural_hero_svg() -> str:
    """Crisp AWSMD sculptural architectural hero illustration (coral orb + white arch + cobalt monolith)."""
    return (
        '<svg viewBox="0 0 560 320" xmlns="http://www.w3.org/2000/svg" style="width:100%; height:auto; display:block; border-radius:20px;">'
        '<defs>'
        '<linearGradient id="skyBg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#f8f9fb"/><stop offset="100%" stop-color="#eef2f9"/>'
        '</linearGradient>'
        '<linearGradient id="coralSun" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#ffb49a"/><stop offset="100%" stop-color="#fb8c6c"/>'
        '</linearGradient>'
        '<linearGradient id="cobaltWall" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#2563eb"/><stop offset="100%" stop-color="#1438a6"/>'
        '</linearGradient>'
        '<linearGradient id="concreteLight" x1="0" y1="0" x2="0" y2="1">'
        '<stop offset="0%" stop-color="#f1f5f9"/><stop offset="100%" stop-color="#cbd5e1"/>'
        '</linearGradient>'
        '<linearGradient id="concreteShadow" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#94a3b8"/><stop offset="100%" stop-color="#475569"/>'
        '</linearGradient>'
        '</defs>'
        '<rect width="560" height="320" rx="20" fill="url(#skyBg)"/>'
        # Warm coral sun orb (gentle float animation)
        '<circle class="ck-hero-float" cx="235" cy="96" r="66" fill="url(#coralSun)"/>'
        # Concrete arch pavilion
        '<path d="M 190 290 L 190 120 Q 290 25 395 105 L 395 290 Z" fill="url(#concreteLight)"/>'
        '<path d="M 248 260 L 248 158 Q 295 102 342 158 L 342 260 Z" fill="#1e293b"/>'
        '<path d="M 262 250 L 262 162 Q 298 118 334 162 L 334 250 Z" fill="#e2e8f0"/>'
        # Deep royal cobalt architectural monolith
        '<polygon points="348,290 422,126 538,52 538,290" fill="url(#cobaltWall)"/>'
        '<polygon points="422,126 538,52 548,60 434,134" fill="#3b82f6"/>'
        # Foreground architectural bridge & shadow
        '<polygon points="28,290 28,225 215,152 380,232 380,290" fill="url(#concreteLight)"/>'
        '<polygon points="215,152 380,232 380,290 215,240" fill="url(#concreteShadow)"/>'
        '<path d="M 92 290 L 92 252 Q 160 198 225 252 L 225 290 Z" fill="#334155"/>'
        # Minimalist sunlit steps
        '<polygon points="278,290 368,236 452,236 392,290" fill="#cbd5e1"/>'
        '<line x1="298" y1="278" x2="404" y2="278" stroke="#94a3b8" stroke-width="2"/>'
        '<line x1="316" y1="266" x2="420" y2="266" stroke="#94a3b8" stroke-width="2"/>'
        '<line x1="334" y1="254" x2="436" y2="254" stroke="#94a3b8" stroke-width="2"/>'
        '<line x1="352" y1="242" x2="448" y2="242" stroke="#94a3b8" stroke-width="2"/>'
        # Subtle geometric accent ring (slow orbital spin)
        '<circle class="ck-spin-slow" cx="468" cy="112" r="22" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2" stroke-dasharray="10 6"/>'
        '</svg>'
    )


def _collect_home_live_stats() -> Dict[str, Any]:
    """Gather live telemetry from Analytics, OLAP Warehouse, and Ops Hub with safe fallbacks."""
    csi = 0.0
    interactions = 0
    olap_facts = 0
    workers = 4
    cpu_pct = 0.0
    ram_free_gb = 0.0

    try:
        logs = load_logs()
        stats = compute_stats(logs)
        scores = compute_scores(stats)
        csi = float(scores.get("csi", 0.0) or 0.0)
        interactions = int(stats.get("total", 0) or 0)
    except Exception:
        pass

    try:
        wh = get_warehouse_summary()
        olap_facts = int(wh.get("fact_feature_access", 0) or 0)
    except Exception:
        pass

    try:
        tel = get_system_telemetry()
        workers = int(tel.get("recommended_workers", 4) or 4)
        cpu_pct = float(tel.get("cpu_pct", 0.0) or 0.0)
        ram_free_gb = float(tel.get("ram_free_gb", 0.0) or 0.0)
    except Exception:
        pass

    return {
        "csi": csi,
        "interactions": interactions,
        "olap_facts": olap_facts,
        "workers": workers,
        "cpu_pct": cpu_pct,
        "ram_free_gb": ram_free_gb,
    }


def show_home_page(navigate_to: Callable[[str], None], stat_card) -> None:
    icon_b64 = _load_icon_b64()
    brand_img = (
        f'<img src="data:image/png;base64,{icon_b64}" style="width:32px; height:32px; border-radius:8px; object-fit:cover;" />'
        if icon_b64
        else '<span style="display:inline-flex; width:30px; height:30px; border-radius:8px; background:#0b1528; color:#fff; align-items:center; justify-content:center; font-weight:800; font-size:12px;">CK</span>'
    )

    # ── TOP HORIZONTAL AWSMD NAVBAR ─────────────────────────────────────────
    nb1, nb2, nb3, nb4, nb5, nb6 = st.columns([2.6, 0.75, 0.85, 0.9, 0.8, 1.15])
    with nb1:
        st.markdown(
            '<div style="display:flex; align-items:center; gap:10px; padding-top:3px;">'
            f'{brand_img}'
            '<div><div style="font-family:\'Space Grotesk\',sans-serif; font-size:0.98rem; font-weight:700; color:#0f172a; line-height:1.1;">CK Labs</div>'
            '<div style="font-size:0.68rem; color:#64748b;">Chandu AI Lab</div></div>'
            '<span style="width:1px; height:22px; background:#e5e7eb; margin:0 6px;"></span>'
            '<span style="font-family:\'JetBrains Mono\',monospace; font-size:0.64rem; letter-spacing:1px; color:#64748b;">APPLIED AI · RESEARCH · SYSTEMS</span>'
            '</div>',
            unsafe_allow_html=True,
        )
    if nb2.button("Brain", key="nav_top_brain", use_container_width=True):
        navigate_to("Brain")
    if nb3.button("Ops Hub", key="nav_top_ops", use_container_width=True):
        navigate_to("AI Operations Hub")
    if nb4.button("OLAP 3D", key="nav_top_olap", use_container_width=True):
        navigate_to("OLAP Warehouse")
    if nb5.button("Turing", key="nav_top_tm", use_container_width=True):
        navigate_to("Turing Machine Lab")
    if nb6.button("Open Studio ↗", type="primary", key="nav_top_open", use_container_width=True):
        navigate_to("Brain")

    st.markdown('<hr style="margin:0.55rem 0 1.35rem 0; border-color:#e5e7eb;" />', unsafe_allow_html=True)

    total_modules = sum(len(g["items"]) for g in MODULE_GROUPS)

    # ── 2-COLUMN EDITORIAL HERO (EXACT MOCKUP COMPOSITION) ──────────────────
    h_left, h_right = st.columns([1.18, 1.0], gap="large")
    with h_left:
        st.markdown(
            '<div style="padding-top:0.5rem;">'
            '<div style="display:inline-flex; align-items:center; gap:10px; font-family:\'JetBrains Mono\',monospace; '
            'font-size:0.70rem; font-weight:700; letter-spacing:1.4px; color:#475569; margin-bottom:0.85rem;">'
            '<span style="display:inline-block; width:24px; height:1.5px; background:#0f172a;"></span> CK LABS — CHANDU AI LAB</div>'
            '<div style="font-family:\'Space Grotesk\',\'Plus Jakarta Sans\',sans-serif; font-size:clamp(2.2rem, 3.6vw, 3.15rem); '
            'font-weight:700; letter-spacing:-0.04em; line-height:1.08; color:#0f172a; margin-bottom:1rem;">'
            'A Modular AI Studio for<br/>Building, <span style="color:#2563eb;">Learning</span> and <span style="color:#2563eb;">Research.</span>'
            '</div>'
            '<div style="font-size:0.98rem; color:#475569; line-height:1.6; max-width:520px; margin-bottom:1.4rem;">'
            f'An offline-first, local AI lab with {total_modules} integrated modules for intelligence, data operations, '
            'computing theory, simulation and creative media.'
            '</div></div>',
            unsafe_allow_html=True,
        )
        hb1, hb2, _ = st.columns([1.15, 1.0, 0.5])
        if hb1.button("Open CK Labs Studio ↗", type="primary", use_container_width=True, key="hero_open_studio"):
            navigate_to("Brain")
        if hb2.button("Video Studio ▷", use_container_width=True, key="hero_explore_video"):
            navigate_to("Video Studio")

    with h_right:
        st.markdown(_architectural_hero_svg(), unsafe_allow_html=True)

    # ── 6-COLUMN FEATURE HIGHLIGHTS STRIP ───────────────────────────────────
    strip_html = (
        '<div style="display:grid; grid-template-columns:repeat(6, 1fr); gap:0; margin:1.6rem 0 2.0rem 0; '
        'padding:1rem 0; border-top:1px solid #e5e7eb; border-bottom:1px solid #e5e7eb; background:#ffffff; border-radius:14px;">'
        f'<div style="padding:0 14px; border-right:1px solid #e5e7eb;"><div style="font-weight:700; font-size:0.88rem; color:#0f172a;">{total_modules}</div><div style="font-size:0.74rem; color:#64748b;">Integrated Modules</div></div>'
        '<div style="padding:0 14px; border-right:1px solid #e5e7eb;"><div style="font-weight:700; font-size:0.88rem; color:#0f172a;">5</div><div style="font-size:0.74rem; color:#64748b;">Module Domains</div></div>'
        '<div style="padding:0 14px; border-right:1px solid #e5e7eb;"><div style="font-weight:700; font-size:0.88rem; color:#0f172a;">Offline-First</div><div style="font-size:0.74rem; color:#64748b;">Local &amp; Private</div></div>'
        '<div style="padding:0 14px; border-right:1px solid #e5e7eb;"><div style="font-weight:700; font-size:0.88rem; color:#0f172a;">Multi-Model</div><div style="font-size:0.74rem; color:#64748b;">Ollama Local LLMs</div></div>'
        '<div style="padding:0 14px; border-right:1px solid #e5e7eb;"><div style="font-weight:700; font-size:0.88rem; color:#0f172a;">Parallel &amp; Scalable</div><div style="font-size:0.74rem; color:#64748b;">Multi-Model Ops DAG</div></div>'
        '<div style="padding:0 14px;"><div style="font-weight:700; font-size:0.88rem; color:#0f172a;">Research + Build</div><div style="font-size:0.74rem; color:#64748b;">Learn · Experiment · Deploy</div></div>'
        '</div>'
    )
    st.markdown(strip_html, unsafe_allow_html=True)

    # ── INTERACTIVE 5-ACT STORYTELLING & REAL-TIME RENDERING STAGE ──────────
    render_ck_storytelling_stage(_collect_home_live_stats())
    st.markdown('<div style="height:1.1rem;"></div>', unsafe_allow_html=True)

    # ── ASYMMETRIC "EXPLORE THE CK LABS MODULE SUITE" GRID ──────────────────
    left_intro, right_grid = st.columns([0.82, 2.55], gap="large")

    with left_intro:
        st.markdown(
            '<div style="padding-top:0.2rem;">'
            '<div style="display:inline-flex; align-items:center; gap:8px; font-family:\'JetBrains Mono\',monospace; '
            'font-size:0.68rem; font-weight:700; letter-spacing:1.2px; color:#64748b; margin-bottom:0.75rem;">'
            f'<span style="display:inline-block; width:18px; height:1.5px; background:#0f172a;"></span> MODULES ({total_modules})</div>'
            '<div style="font-family:\'Space Grotesk\',sans-serif; font-size:2.05rem; font-weight:700; '
            'letter-spacing:-0.035em; line-height:1.1; color:#0f172a; margin-bottom:0.85rem;">'
            'Explore the <span style="color:#2563eb;">CK Labs</span> Module Suite.</div>'
            '<div style="font-size:0.86rem; color:#475569; line-height:1.6; margin-bottom:1.25rem;">'
            f'{total_modules} purpose-built modules, organized across intelligence, data operations, CS theory &amp; simulation, '
            'creative media and system tools.'
            '</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Open AI Operations Hub ↗", type="primary", use_container_width=True, key="suite_open_ops"):
            navigate_to("AI Operations Hub")

    with right_grid:
        # Top row: 01 Core Intelligence | 02 Data & Parallel Ops | 03 CS, Theory & Sim Labs
        top3 = st.columns(3, gap="medium")
        for idx in range(3):
            grp = MODULE_GROUPS[idx]
            with top3[idx]:
                st.markdown(
                    '<div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:0.65rem;">'
                    '<div style="display:flex; align-items:center; gap:8px;">'
                    f'<span style="background:#0b1528; color:#ffffff; font-family:\'JetBrains Mono\',monospace; font-size:0.72rem; font-weight:700; padding:3px 8px; border-radius:6px;">{grp["num"]}</span>'
                    f'<span style="font-family:\'Space Grotesk\',sans-serif; font-size:0.96rem; font-weight:700; color:#0f172a;">{grp["title"]}</span>'
                    '</div>'
                    f'<span style="font-size:0.72rem; color:#64748b;">{grp["subtitle"]}</span>'
                    '</div>',
                    unsafe_allow_html=True,
                )
                for mi, (p_key, disp_name, desc, _) in enumerate(grp["items"]):
                    delay = round((idx * 0.08) + (mi * 0.05), 2)
                    st.markdown(
                        f'<div class="awsmd-white-card" style="padding:0.85rem 1rem; margin-bottom:0.35rem; animation-delay:{delay}s;">'
                        '<div style="display:flex; align-items:flex-start; gap:11px;">'
                        f'{_module_anim_badge(p_key)}'
                        '<div style="flex:1; min-width:0;">'
                        f'<div style="display:flex; justify-content:space-between; align-items:center;"><span style="font-weight:700; font-size:0.90rem; color:#0f172a;">{disp_name}</span><span class="mod-arrow">→</span></div>'
                        f'<div style="font-size:0.75rem; color:#64748b; line-height:1.4; margin-top:2px;">{desc}</div>'
                        '</div></div></div>',
                        unsafe_allow_html=True,
                    )
                    if st.button(f"Open {disp_name} →", key=f"home_open_{p_key}", use_container_width=True):
                        navigate_to(p_key)

        st.markdown('<div style="height:0.85rem;"></div>', unsafe_allow_html=True)

        # Bottom row: 04 Creative Media (1 col) | 05 System & DevTools (2 cols)
        bot_l, bot_r = st.columns([1.0, 2.05], gap="medium")
        with bot_l:
            g4 = MODULE_GROUPS[3]
            st.markdown(
                '<div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:0.65rem;">'
                '<div style="display:flex; align-items:center; gap:8px;">'
                f'<span style="background:#0b1528; color:#ffffff; font-family:\'JetBrains Mono\',monospace; font-size:0.72rem; font-weight:700; padding:3px 8px; border-radius:6px;">{g4["num"]}</span>'
                f'<span style="font-family:\'Space Grotesk\',sans-serif; font-size:0.96rem; font-weight:700; color:#0f172a;">{g4["title"]}</span>'
                '</div>'
                f'<span style="font-size:0.72rem; color:#64748b;">{g4["subtitle"]}</span>'
                '</div>',
                unsafe_allow_html=True,
            )
            for ci, (p_key, disp_name, desc, _) in enumerate(g4["items"]):
                delay = round(0.25 + ci * 0.06, 2)
                st.markdown(
                    f'<div class="awsmd-white-card" style="padding:0.95rem 1.05rem; margin-bottom:0.4rem; animation-delay:{delay}s;">'
                    '<div style="display:flex; align-items:flex-start; gap:11px;">'
                    f'{_module_anim_badge(p_key)}'
                    '<div style="flex:1; min-width:0;">'
                    f'<div style="display:flex; justify-content:space-between; align-items:center;"><span style="font-weight:700; font-size:0.92rem; color:#0f172a;">{disp_name}</span><span class="mod-arrow">→</span></div>'
                    f'<div style="font-size:0.76rem; color:#64748b; line-height:1.45; margin-top:3px;">{desc}</div>'
                    '</div></div></div>',
                    unsafe_allow_html=True,
                )
                if st.button(f"Open {disp_name} →", key=f"home_open_{p_key}", use_container_width=True):
                    navigate_to(p_key)

        with bot_r:
            g5 = MODULE_GROUPS[4]
            st.markdown(
                '<div style="display:flex; align-items:center; justify-content:space-between; margin-bottom:0.65rem;">'
                '<div style="display:flex; align-items:center; gap:8px;">'
                f'<span style="background:#0b1528; color:#ffffff; font-family:\'JetBrains Mono\',monospace; font-size:0.72rem; font-weight:700; padding:3px 8px; border-radius:6px;">{g5["num"]}</span>'
                f'<span style="font-family:\'Space Grotesk\',sans-serif; font-size:0.96rem; font-weight:700; color:#0f172a;">{g5["title"]}</span>'
                '</div>'
                f'<span style="font-size:0.72rem; color:#64748b;">{g5["subtitle"]}</span>'
                '</div>',
                unsafe_allow_html=True,
            )
            dev_cols = st.columns(3, gap="small")
            for di, (p_key, disp_name, desc, _) in enumerate(g5["items"]):
                with dev_cols[di % 3]:
                    delay = round(0.25 + di * 0.06, 2)
                    st.markdown(
                        f'<div class="awsmd-white-card" style="padding:0.85rem 0.95rem; margin-bottom:0.35rem; min-height:96px; animation-delay:{delay}s;">'
                        '<div style="display:flex; align-items:flex-start; gap:10px;">'
                        f'{_module_anim_badge(p_key)}'
                        '<div style="flex:1; min-width:0;">'
                        f'<div style="display:flex; justify-content:space-between; align-items:center;"><span style="font-weight:700; font-size:0.85rem; color:#0f172a;">{disp_name}</span><span class="mod-arrow">→</span></div>'
                        f'<div style="font-size:0.72rem; color:#64748b; line-height:1.38; margin-top:2px;">{desc}</div>'
                        '</div></div></div>',
                        unsafe_allow_html=True,
                    )
                    if st.button(f"Open →", key=f"home_open_{p_key}", use_container_width=True):
                        navigate_to(p_key)
