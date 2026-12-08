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
from core.runtime_mode import is_showcase_mode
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
            ("Game Lab Engine", "Game Lab Engine", "Multi-game 3D & 2D engine: 12 3D models + .OBJ import, physics, AI, When-If-Do events & HTML5 export", "3D/2D Engine"),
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

SHOWCASE_MODULE_GROUPS: List[Dict] = [
    {
        "num": "01",
        "title": "Creative & 3D Game Engines",
        "accent": "#2563eb",
        "subtitle": "2 Modules",
        "items": [
            ("Game Lab Engine", "Game Lab Engine", "Multi-game 3D & 2D engine: 12 3D models + .OBJ import, physics, AI, When-If-Do events & HTML5 export", "3D/2D Engine"),
            ("Video Studio", "Video Studio", "Multi-clip NLE timeline, Ken Burns MP4 render, Color LUTs, Karaoke captions & GIF export", "NLE Video"),
        ],
    },
    {
        "num": "02",
        "title": "AI, RL & Computer Science Labs",
        "accent": "#2563eb",
        "subtitle": "5 Modules",
        "items": [
            ("Game Lab", "Game Lab", "Q-Learning & NumPy DQN RL training, episode replay & Human-vs-Agent VS mode", "RL Agents"),
            ("Neural Network Visualiser", "Neural Network Visualiser", "Live DQN weight matrices, layer activations, heatmaps & Q-value probe", "Deep Learning"),
            ("Turing Machine Lab", "Turing Machine Lab", "DTM, NTM (BFS Computation Tree), Multi-Tape, trace validator & O(n²) vs O(n)", "Formal TM"),
            ("Automata Workbench", "Automata Workbench", "Regex → NFA → DFA → Min-DFA, PDA stack, CFG parse tree, FIRST/FOLLOW", "Compilers"),
            ("Physics", "Physics", "Real-time 2D physics sandbox with smart prompt translator & simulation presets", "Simulation"),
        ],
    },
    {
        "num": "03",
        "title": "Data, MLOps & Parallel Systems",
        "accent": "#2563eb",
        "subtitle": "4 Modules",
        "items": [
            ("OLAP Warehouse", "OLAP Warehouse", "SQLite Star Schema, live ETL, 3D OLAP cube, Pivot Matrix & SQL Explorer", "3D Cube"),
            ("AI Operations Hub", "AI Operations Hub", "Hardware-adaptive parallel DAG worker pool, Gantt timeline & SQLite history", "Live Ops"),
            ("Experiments", "Experiments", "Log ML runs, accuracy/loss comparison charts, trend stats & PDF report export", "MLOps"),
            ("System Dashboard", "System Dashboard", "Live CPU, RAM, Disk gauges, process monitor & runtime task log", "Hardware"),
        ],
    },
]

DESKTOP_EXCLUSIVE_MODULES: List[tuple] = [
    ("Hybrid Brain", "Ollama + Chroma", "Auto-routes chat, code synthesis & local Whisper speech input across Mistral, LLaMA 3, DeepSeek & Qwen."),
    ("Multi-Agent Builder", "Architect vs Critic", "3-agent Debate Mode + iterative HTML app builder powered by local Ollama code models."),
    ("Knowledge Vector RAG", "ChromaDB + Embeddings", "Offline PDF ingestion, chunking & semantic retrieval with sentence-transformers."),
    ("Neocortex Tutor", "Ollama + SD + Kokoro", "6-language offline concept packets with Stable Diffusion illustrations & local TTS."),
    ("Cognitive Dashboard", "CSI Telemetry", "Tracks Cognitive Skill Index (CSI), Depth, Balance & Ownership across local sessions."),
    ("AI File Assistant", "Local Code Audit", "Reads local workspace directories for bug fixes, refactoring, tests & security audits."),
    ("GitHub Automation", "PyGithub + Sync", "Local repo watcher, automated commit/push workflows & token management."),
    ("Tool System", "OS Sandbox Runner", "Local Python & system automation runner with direct Windows workspace access."),
    ("System Setup", "GPU + Ollama Setup", "Detects RTX 5070 CUDA, Numba cores, Chroma stores & warms up local model caches."),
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


def _render_module_group_column(col, grp: Dict, col_idx: int, navigate_to: Callable[[str], None]) -> None:
    """Render one AWSMD module domain column with animated icon badges and launch buttons."""
    with col:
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
            delay = round((col_idx * 0.08) + (mi * 0.05), 2)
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


def _render_desktop_exclusive_showcase() -> None:
    """Render the Desktop AI Lab OS 9-module showcase card for Web Showcase visitors."""
    st.markdown('<div style="height:1.35rem;"></div>', unsafe_allow_html=True)
    cards_html = ""
    for title, tag, desc in DESKTOP_EXCLUSIVE_MODULES:
        cards_html += (
            '<div style="background:#f8f9fb; border:1px solid #e5e7eb; border-radius:14px; padding:0.95rem 1.05rem;">'
            '<div style="display:flex; align-items:center; justify-content:space-between; gap:8px; margin-bottom:0.35rem;">'
            f'<span style="font-weight:700; font-size:0.88rem; color:#0f172a;">{title}</span>'
            f'<span style="font-family:\'JetBrains Mono\',monospace; font-size:0.64rem; font-weight:700; color:#2563eb; background:#dbeafe; padding:2px 8px; border-radius:99px; white-space:nowrap;">{tag}</span>'
            '</div>'
            f'<div style="font-size:0.75rem; color:#475569; line-height:1.45;">{desc}</div>'
            '</div>'
        )

    st.markdown(
        '<div style="background:#ffffff; border:1px solid #e5e7eb; border-radius:20px; padding:1.6rem 1.8rem; box-shadow:0 8px 30px rgba(15,23,42,0.04);">'
        '<div style="display:flex; flex-wrap:wrap; align-items:flex-end; justify-content:space-between; gap:1rem; margin-bottom:1.15rem;">'
        '<div>'
        '<div style="font-family:\'JetBrains Mono\',monospace; font-size:0.68rem; font-weight:700; letter-spacing:1.3px; color:#2563eb; text-transform:uppercase; margin-bottom:0.35rem;">'
        'DESKTOP AI LAB OS · RTX GPU + LOCAL OLLAMA SUITE'
        '</div>'
        '<div style="font-family:\'Space Grotesk\',sans-serif; font-size:1.55rem; font-weight:700; color:#0f172a; letter-spacing:-0.03em; line-height:1.15;">'
        'Desktop AI Lab OS — Local GPU &amp; LLM Suite (9 Modules)'
        '</div>'
        '<div style="font-size:0.84rem; color:#64748b; margin-top:0.35rem; max-width:680px;">'
        'Requires local Ollama LLMs, CUDA PyTorch/ChromaDB, or direct OS workspace access — run natively via FastAPI Desktop App.'
        '</div></div>'
        '<a href="https://github.com/chanduff444-dot/CHANDU_AI_LAB" target="_blank" '
        'style="display:inline-flex; align-items:center; gap:6px; background:#0b1528; color:#ffffff; text-decoration:none; '
        'font-size:0.80rem; font-weight:600; padding:0.55rem 1.05rem; border-radius:10px;">'
        'View Desktop Source on GitHub ↗</a>'
        '</div>'
        f'<div style="display:grid; grid-template-columns:repeat(3, minmax(0, 1fr)); gap:0.8rem;">{cards_html}</div>'
        '<div style="margin-top:1.15rem; background:#0b1528; color:#e2e8f0; border-radius:12px; padding:0.85rem 1.1rem; '
        'font-family:\'JetBrains Mono\',monospace; font-size:0.75rem; line-height:1.55;">'
        '<span style="color:#93c5fd;">$</span> git clone https://github.com/chanduff444-dot/CHANDU_AI_LAB.git &amp;&amp; cd CHANDU_AI_LAB<br/>'
        '<span style="color:#93c5fd;">$</span> pip install -r requirements-desktop.txt &amp;&amp; python desktop_app.py  '
        '<span style="color:#94a3b8;"># or launch start_ck_desktop.bat on Windows</span>'
        '</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def show_home_page(navigate_to: Callable[[str], None], stat_card) -> None:
    showcase = is_showcase_mode()
    icon_b64 = _load_icon_b64()
    brand_img = (
        f'<img src="data:image/png;base64,{icon_b64}" style="width:32px; height:32px; border-radius:8px; object-fit:cover;" />'
        if icon_b64
        else '<span style="display:inline-flex; width:30px; height:30px; border-radius:8px; background:#0b1528; color:#fff; align-items:center; justify-content:center; font-weight:800; font-size:12px;">CK</span>'
    )

    # ── TOP HORIZONTAL AWSMD NAVBAR ─────────────────────────────────────────
    nb1, nb2, nb3, nb4, nb5, nb6 = st.columns([2.6, 0.78, 0.85, 0.9, 0.8, 1.25])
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
    if showcase:
        if nb2.button("3D Engine", key="nav_top_3d", use_container_width=True):
            navigate_to("Game Lab Engine")
        if nb3.button("RL Snake", key="nav_top_rl", use_container_width=True):
            navigate_to("Game Lab")
        if nb4.button("OLAP 3D", key="nav_top_olap", use_container_width=True):
            navigate_to("OLAP Warehouse")
        if nb5.button("Turing", key="nav_top_tm", use_container_width=True):
            navigate_to("Turing Machine Lab")
        if nb6.button("Launch 3D Engine ↗", type="primary", key="nav_top_open", use_container_width=True):
            navigate_to("Game Lab Engine")
    else:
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

    active_groups = SHOWCASE_MODULE_GROUPS if showcase else MODULE_GROUPS
    total_modules = sum(len(g["items"]) for g in active_groups)

    # ── 2-COLUMN EDITORIAL HERO (EXACT MOCKUP COMPOSITION) ──────────────────
    h_left, h_right = st.columns([1.18, 1.0], gap="large")
    with h_left:
        eyebrow = "CK LABS — PUBLIC WEB SHOWCASE" if showcase else "CK LABS — CHANDU AI LAB"
        hero_desc = (
            f"Interactive web showcase running {total_modules} real browser-safe compute, 3D game, RL, OLAP, video &amp; CS-theory labs with zero API keys — paired with the full 20-module Local Desktop AI OS."
            if showcase
            else f"An offline-first, local AI lab with {total_modules} integrated modules for intelligence, data operations, computing theory, simulation and creative media."
        )
        st.markdown(
            '<div style="padding-top:0.5rem;">'
            '<div style="display:inline-flex; align-items:center; gap:10px; font-family:\'JetBrains Mono\',monospace; '
            'font-size:0.70rem; font-weight:700; letter-spacing:1.4px; color:#475569; margin-bottom:0.85rem;">'
            f'<span style="display:inline-block; width:24px; height:1.5px; background:#0f172a;"></span> {eyebrow}</div>'
            '<div style="font-family:\'Space Grotesk\',\'Plus Jakarta Sans\',sans-serif; font-size:clamp(2.2rem, 3.6vw, 3.15rem); '
            'font-weight:700; letter-spacing:-0.04em; line-height:1.08; color:#0f172a; margin-bottom:1rem;">'
            'A Modular AI Studio for<br/>Building, <span style="color:#2563eb;">Learning</span> and <span style="color:#2563eb;">Research.</span>'
            '</div>'
            '<div style="font-size:0.98rem; color:#475569; line-height:1.6; max-width:520px; margin-bottom:1.4rem;">'
            f'{hero_desc}'
            '</div></div>',
            unsafe_allow_html=True,
        )
        hb1, hb2, _ = st.columns([1.2, 1.0, 0.45])
        if showcase:
            if hb1.button("Launch 3D Game Engine ↗", type="primary", use_container_width=True, key="hero_open_studio"):
                navigate_to("Game Lab Engine")
        else:
            if hb1.button("Open CK Labs Studio ↗", type="primary", use_container_width=True, key="hero_open_studio"):
                navigate_to("Brain")
        if hb2.button("Video Studio ▷", use_container_width=True, key="hero_explore_video"):
            navigate_to("Video Studio")

    with h_right:
        st.markdown(_architectural_hero_svg(), unsafe_allow_html=True)

    # ── 6-COLUMN FEATURE HIGHLIGHTS STRIP ───────────────────────────────────
    if showcase:
        strip_items = [
            (f"{total_modules} Live Web Labs", "Ready in Browser"),
            ("9 Desktop AI Modules", "RTX GPU + Ollama"),
            ("100% Real Compute", "No Fake Wrappers"),
            ("Zero API Keys", "Instant Interactive Run"),
            ("3D · RL · OLAP · NLE", "Full Simulation Stack"),
            ("Open Source", "Web + FastAPI Desktop"),
        ]
    else:
        strip_items = [
            (f"{total_modules}", "Integrated Modules"),
            ("5", "Module Domains"),
            ("Offline-First", "Local &amp; Private"),
            ("Multi-Model", "Ollama Local LLMs"),
            ("Parallel &amp; Scalable", "Multi-Model Ops DAG"),
            ("Research + Build", "Learn · Experiment · Deploy"),
        ]
    strip_cells = "".join(
        f'<div style="padding:0 14px; {"border-right:1px solid #e5e7eb;" if i < 5 else ""}">'
        f'<div style="font-weight:700; font-size:0.88rem; color:#0f172a;">{title}</div>'
        f'<div style="font-size:0.74rem; color:#64748b;">{sub}</div></div>'
        for i, (title, sub) in enumerate(strip_items)
    )
    st.markdown(
        '<div style="display:grid; grid-template-columns:repeat(6, 1fr); gap:0; margin:1.6rem 0 2.0rem 0; '
        f'padding:1rem 0; border-top:1px solid #e5e7eb; border-bottom:1px solid #e5e7eb; background:#ffffff; border-radius:14px;">{strip_cells}</div>',
        unsafe_allow_html=True,
    )

    # ── INTERACTIVE 5-ACT STORYTELLING & REAL-TIME RENDERING STAGE ──────────
    render_ck_storytelling_stage(_collect_home_live_stats())
    st.markdown('<div style="height:1.1rem;"></div>', unsafe_allow_html=True)

    # ── ASYMMETRIC "EXPLORE THE CK LABS MODULE SUITE" GRID ──────────────────
    left_intro, right_grid = st.columns([0.82, 2.55], gap="large")

    with left_intro:
        badge_lbl = f"LIVE WEB LABS ({total_modules})" if showcase else f"MODULES ({total_modules})"
        suite_title = (
            'Interactive <span style="color:#2563eb;">CK Labs</span> Web Showcase.'
            if showcase
            else 'Explore the <span style="color:#2563eb;">CK Labs</span> Module Suite.'
        )
        suite_desc = (
            f"{total_modules} live interactive labs running real 3D, RL, OLAP, video &amp; automata compute directly in your browser."
            if showcase
            else f"{total_modules} purpose-built modules, organized across intelligence, data operations, CS theory &amp; simulation, creative media and system tools."
        )
        st.markdown(
            '<div style="padding-top:0.2rem;">'
            '<div style="display:inline-flex; align-items:center; gap:8px; font-family:\'JetBrains Mono\',monospace; '
            'font-size:0.68rem; font-weight:700; letter-spacing:1.2px; color:#64748b; margin-bottom:0.75rem;">'
            f'<span style="display:inline-block; width:18px; height:1.5px; background:#0f172a;"></span> {badge_lbl}</div>'
            '<div style="font-family:\'Space Grotesk\',sans-serif; font-size:2.05rem; font-weight:700; '
            'letter-spacing:-0.035em; line-height:1.1; color:#0f172a; margin-bottom:0.85rem;">'
            f'{suite_title}</div>'
            '<div style="font-size:0.86rem; color:#475569; line-height:1.6; margin-bottom:1.25rem;">'
            f'{suite_desc}'
            '</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Open AI Operations Hub ↗", type="primary", use_container_width=True, key="suite_open_ops"):
            navigate_to("AI Operations Hub")

    with right_grid:
        if showcase:
            top3 = st.columns(3, gap="medium")
            for idx, grp in enumerate(SHOWCASE_MODULE_GROUPS):
                _render_module_group_column(top3[idx], grp, idx, navigate_to)
        else:
            top3 = st.columns(3, gap="medium")
            for idx in range(3):
                _render_module_group_column(top3[idx], MODULE_GROUPS[idx], idx, navigate_to)

            st.markdown('<div style="height:0.85rem;"></div>', unsafe_allow_html=True)

            bot_l, bot_r = st.columns([1.0, 2.05], gap="medium")
            _render_module_group_column(bot_l, MODULE_GROUPS[3], 3, navigate_to)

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
                        if st.button("Open →", key=f"home_open_{p_key}", use_container_width=True):
                            navigate_to(p_key)

    if showcase:
        _render_desktop_exclusive_showcase()
