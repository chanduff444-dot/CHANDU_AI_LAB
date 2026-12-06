"""
Chandu AI Lab — AWSMD-Style Editorial Bento Home Launchpad
==========================================================
Zero blank-line HTML blocks (so Streamlit never renders raw HTML as Markdown code).
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Callable, Dict, List

import streamlit as st

from core.analytics import compute_scores, compute_stats, load_logs
from core.olap_warehouse import get_warehouse_summary
from core.ops_hub import get_system_telemetry


@st.cache_data(show_spinner=False)
def _load_logo_b64() -> str:
    p = Path("assets") / "ck_labs_logo.png"
    if not p.exists():
        return ""
    return base64.b64encode(p.read_bytes()).decode("ascii")


MODULE_GROUPS: List[Dict] = [
    {
        "num": "01",
        "title": "Core Intelligence",
        "accent": "#a78bfa",
        "subtitle": "Local LLM reasoning, RAG memory, multi-agent code generation, and offline tutoring.",
        "items": [
            ("Brain", "Hybrid AI Chat", "Auto-routes code, RAG memory & local Ollama with Whisper voice input.", "LLM + RAG"),
            ("Builder", "Multi-Agent Builder", "Architect vs Critic → Judge debate loop generating live HTML apps.", "Debate Mode"),
            ("Knowledge", "Knowledge Base", "Upload PDFs into your local ChromaDB semantic vector store.", "Vector RAG"),
            ("Neocortex", "Neocortex Tutor", "Multilingual concept packets with visuals, Piper/Kokoro TTS & video.", "Multimodal"),
        ],
    },
    {
        "num": "02",
        "title": "Data & Parallel Operations",
        "accent": "#f3c63f",
        "subtitle": "Real-time parallel task orchestration, Star Schema OLAP analytics, and ML experiment tracking.",
        "items": [
            ("AI Operations Hub", "Parallel DAG Hub", "Hardware-adaptive worker pool, multi-model fan-out & Gantt timeline.", "Live Ops"),
            ("OLAP Warehouse", "3D OLAP Cube", "SQLite Star Schema with animated 3D Roll-up, Drill-down, Slice, Dice & Pivot.", "3D Analytics"),
            ("Dashboard", "Cognitive Dashboard", "Live CSI, Depth, Balance, Ownership scores & skill diagnostics.", "Telemetry"),
            ("Experiments", "Experiment Lab", "Log ML runs, compare accuracy/loss curves & export PDF reports.", "MLOps"),
        ],
    },
    {
        "num": "03",
        "title": "CS, Theory & Simulation Labs",
        "accent": "#60a5fa",
        "subtitle": "Research-grade formal computation explorers, reinforcement learning, and neural visualizations.",
        "items": [
            ("Turing Machine Lab", "Turing Explorer", "4-view synchronized DTM, NTM BFS Tree, Multi-Tape TM & cycle detector.", "Formal TM"),
            ("Automata Workbench", "Compiler Workbench", "Regex → ε-NFA → DFA → Min-DFA, PDA Stack & CFG Parse Trees.", "Compilers"),
            ("Game Lab", "RL Game Lab", "Train Q-Learning & Deep Q-Network agents on GridWorld and Snake.", "RL Agents"),
            ("Neural Network Visualiser", "NN Visualiser", "Interactive neural network layer and activation visualizer.", "Deep Learning"),
            ("Physics", "Physics Lab", "Interactive physics problem solver and visual simulations.", "Simulation"),
        ],
    },
    {
        "num": "04",
        "title": "Creative Media Studio",
        "accent": "#34d399",
        "subtitle": "Full 5-phase local Non-Linear Video Editor & AI storyboard generator powered by FFmpeg.",
        "items": [
            ("Video Studio", "Pro NLE Video Studio", "Multi-clip timeline, xfade transitions, Color LUTs, Offline TTS, Karaoke captions, Screen Recorder, PiP & GIF export.", "5-Phase NLE"),
        ],
    },
    {
        "num": "05",
        "title": "System & DevTools",
        "accent": "#fb7185",
        "subtitle": "Local GitHub workflows, workspace file assistant, tool runner, and OS diagnostics.",
        "items": [
            ("GitHub", "GitHub Studio", "Browse repos, run git commands, and manage tokens locally.", "Git"),
            ("AI File Assistant", "File Assistant", "Summarize, analyze, write tests, and audit workspace files.", "Workspace"),
            ("Tool System", "Tool Runner", "Execute AI-driven local file and utility automation tools.", "Automation"),
            ("System Dashboard", "System Monitor", "Real-time CPU, RAM, disk, and process runtime diagnostics.", "Hardware"),
            ("System Setup", "Onboarding Wizard", "Configure local keys, Ollama models, and runtime caches.", "Setup"),
        ],
    },
]


def show_home_page(navigate_to: Callable[[str], None], stat_card) -> None:
    logs = load_logs()
    csi_val = "—"
    if logs:
        scores = compute_scores(compute_stats(logs))
        csi_val = f"{scores['csi']}"

    wh = get_warehouse_summary()
    tel = get_system_telemetry()

    # ── CK LABS AWSMD-STYLE EDITORIAL HERO (with real CK Labs Logo) ─────────
    logo_b64 = _load_logo_b64()
    logo_card = (
        f'<div style="background:#000000; border:1px solid rgba(225,29,56,0.38); border-radius:22px; padding:10px; '
        f'display:flex; align-items:center; justify-content:center; box-shadow:0 12px 40px rgba(225,29,56,0.16);">'
        f'<img src="data:image/png;base64,{logo_b64}" style="width:100%; max-width:255px; border-radius:14px; display:block;" />'
        f'</div>'
        if logo_b64
        else ""
    )

    hero_html = (
        '<div style="background:radial-gradient(640px 340px at 88% 18%, rgba(225,29,56,0.20), transparent 65%),'
        'radial-gradient(500px 280px at 10% 92%, rgba(203,213,225,0.08), transparent 65%),'
        'linear-gradient(145deg, #12141e 0%, #07080c 100%);'
        'border:1px solid rgba(255,255,255,0.10); border-radius:28px; padding:2.2rem 2.4rem;'
        'margin-bottom:1.35rem; position:relative; overflow:hidden; box-shadow:0 24px 64px rgba(0,0,0,0.52);">'
        '<div style="display:flex; align-items:center; justify-content:space-between; flex-wrap:wrap; gap:10px; margin-bottom:1.25rem;">'
        '<span style="display:inline-flex; align-items:center; gap:8px; font-size:0.72rem; font-weight:700; letter-spacing:1.6px; '
        'text-transform:uppercase; color:#fda4af; background:rgba(225,29,56,0.14); border:1px solid rgba(225,29,56,0.40); '
        'padding:5px 14px; border-radius:999px;">● CK LABS &nbsp;•&nbsp; OFFLINE AI &nbsp;|&nbsp; SYSTEMS &nbsp;|&nbsp; RESEARCH &nbsp;|&nbsp; PRODUCTS</span>'
        f'<span style="font-size:0.75rem; color:#9ca3b8; background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.09); '
        f'padding:5px 14px; border-radius:999px;">100% Local &nbsp;·&nbsp; CPU {tel["cpu_pct"]}% &nbsp;·&nbsp; Free RAM {tel["ram_free_gb"]} GB</span>'
        '</div>'
        '<div style="display:grid; grid-template-columns:1.65fr 0.9fr; gap:24px; align-items:center;">'
        '<div>'
        '<div style="font-family:\'Space Grotesk\',\'Plus Jakarta Sans\',sans-serif; font-size:clamp(2.0rem, 3.5vw, 3.1rem); '
        'font-weight:700; letter-spacing:-0.045em; line-height:1.08; color:#f8fafc;">'
        'Build, Simulate &amp; Orchestrate<br/>'
        '<span style="background:linear-gradient(90deg, #f8fafc 0%, #cbd5e1 45%, #ef233c 100%); '
        '-webkit-background-clip:text; -webkit-text-fill-color:transparent;">Intelligence — Completely Local.</span>'
        '</div>'
        '<div style="font-size:0.95rem; color:#9ca3b8; margin-top:0.95rem; max-width:620px; line-height:1.62;">'
        'Chandu AI Lab unites 18 offline workspaces — Hybrid LLMs, Parallel DAG Operations, a 3D OLAP Data Warehouse, '
        '5-Phase NLE Video Studio, and Research-Grade Formal Computation Labs — engineered for long coding sessions.'
        '</div>'
        '<div style="display:grid; grid-template-columns:repeat(4, 1fr); gap:10px; margin-top:1.35rem; max-width:560px;">'
        f'<div style="background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.07); border-radius:12px; padding:9px 11px;"><div style="font-size:0.62rem; color:#8b93ab; letter-spacing:0.8px;">CSI SCORE</div><div style="font-family:\'Space Grotesk\',sans-serif; font-size:1.25rem; font-weight:700; color:#e11d38;">{csi_val}</div></div>'
        f'<div style="background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.07); border-radius:12px; padding:9px 11px;"><div style="font-size:0.62rem; color:#8b93ab; letter-spacing:0.8px;">OLAP FACTS</div><div style="font-family:\'Space Grotesk\',sans-serif; font-size:1.25rem; font-weight:700; color:#f8fafc;">{wh["fact_feature_access"]:,}</div></div>'
        f'<div style="background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.07); border-radius:12px; padding:9px 11px;"><div style="font-size:0.62rem; color:#8b93ab; letter-spacing:0.8px;">MODULES</div><div style="font-family:\'Space Grotesk\',sans-serif; font-size:1.25rem; font-weight:700; color:#cbd5e1;">18</div></div>'
        f'<div style="background:rgba(255,255,255,0.03); border:1px solid rgba(255,255,255,0.07); border-radius:12px; padding:9px 11px;"><div style="font-size:0.62rem; color:#8b93ab; letter-spacing:0.8px;">WORKERS</div><div style="font-family:\'Space Grotesk\',sans-serif; font-size:1.25rem; font-weight:700; color:#34d399;">{tel["recommended_workers"]}x</div></div>'
        '</div>'
        '</div>'
        f'{logo_card}'
        '</div>'
        '</div>'
    )
    st.markdown(hero_html, unsafe_allow_html=True)

    # Instant Hero CTA Pills
    cta1, cta2, cta3, cta4 = st.columns(4)
    if cta1.button("Open Hybrid Brain →", type="primary", use_container_width=True, key="home_cta_brain"):
        navigate_to("Brain")
    if cta2.button("AI Operations Hub", use_container_width=True, key="home_cta_ops"):
        navigate_to("AI Operations Hub")
    if cta3.button("3D OLAP Warehouse", use_container_width=True, key="home_cta_olap"):
        navigate_to("OLAP Warehouse")
    if cta4.button("Turing Machine Lab", use_container_width=True, key="home_cta_tm"):
        navigate_to("Turing Machine Lab")

    st.markdown('<div style="height:0.6rem;"></div>', unsafe_allow_html=True)

    # ── NUMBERED AWSMD BENTO SECTIONS (01 -> 05) ────────────────────────────
    for group in MODULE_GROUPS:
        acc = group["accent"]
        sec_html = (
            '<div style="display:flex; align-items:baseline; gap:12px; margin:1.65rem 0 0.3rem 0;">'
            f'<span style="font-family:\'JetBrains Mono\',monospace; font-size:0.82rem; font-weight:700; color:{acc}; '
            f'background:{acc}1c; border:1px solid {acc}44; padding:2px 10px; border-radius:999px;">{group["num"]}</span>'
            f'<span style="font-family:\'Space Grotesk\',sans-serif; font-size:1.35rem; font-weight:700; letter-spacing:-0.025em; color:#f4f6fb;">{group["title"]}</span>'
            '</div>'
            f'<div style="font-size:0.86rem; color:#8b93ab; margin-bottom:0.9rem;">{group["subtitle"]}</div>'
        )
        st.markdown(sec_html, unsafe_allow_html=True)

        items = group["items"]
        cols_per_row = 1 if len(items) == 1 else (2 if len(items) == 2 else min(4, len(items)))
        for row_start in range(0, len(items), cols_per_row):
            chunk = items[row_start : row_start + cols_per_row]
            cols = st.columns(cols_per_row)
            for ci, (page_key, display_name, desc, pill) in enumerate(chunk):
                with cols[ci]:
                    card_html = (
                        '<div class="awsmd-card" style="min-height:142px; margin-bottom:0.55rem;">'
                        f'<div style="position:absolute; top:-28px; right:-28px; width:110px; height:110px; background:radial-gradient(circle, {acc}2b, transparent 70%); pointer-events:none;"></div>'
                        f'<span style="display:inline-block; font-size:0.66rem; font-weight:700; letter-spacing:0.8px; text-transform:uppercase; color:{acc}; background:{acc}18; border:1px solid {acc}40; padding:2px 9px; border-radius:999px; margin-bottom:0.55rem;">{pill}</span>'
                        f'<div style="font-family:\'Space Grotesk\',sans-serif; font-size:1.05rem; font-weight:700; color:#f8fafc; letter-spacing:-0.02em; margin-bottom:0.35rem;">{display_name}</div>'
                        f'<div style="font-size:0.80rem; color:#9ca3b8; line-height:1.45;">{desc}</div>'
                        '</div>'
                    )
                    st.markdown(card_html, unsafe_allow_html=True)
                    if st.button(f"Launch {display_name} →", key=f"home_open_{page_key}", use_container_width=True):
                        navigate_to(page_key)
