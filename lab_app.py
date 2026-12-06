import time
import uuid
import streamlit as st

from config.models import FLOATING_ASSISTANT_MODEL, MODEL_MAP
from core.analytics import compute_scores, compute_stats, load_logs
from core.guidance_engine import generate_guidance
from core.olap_warehouse import log_feature_access
from core.orchestrator import MasterOrchestrator
from core.project_engine import load_project
from core.skill_map import load_skills
from pages.automata_workbench import show_automata_workbench_page
from pages.brain import show_brain_page
from pages.builder import show_builder_page
from pages.dashboard import show_dashboard_page
from pages.experiments import show_experiments_page
from pages.home import MODULE_GROUPS, show_home_page
from pages.knowledge import show_knowledge_page
from pages.olap_warehouse import show_olap_warehouse_page
from pages.ops_hub import show_ops_hub_page
from pages.turing_lab import show_turing_lab_page
from pages.video_studio import show_video_studio_page
from style import apply_theme, page_header, stat_card

from ai_file_assistant import show_ai_file_assistant_page
from floating_assistant import inject_floating_assistant
from game_lab_page import show_game_lab_page
from github_tool import show_github_tool_page
from neocortex_page import show_neocortex_page
from nn_visualiser import show_nn_visualiser_page
from physics_page import show_physics_page
from preload_chandu import setup_complete, warm_runtime_caches
from setup_wizard import show_setup_wizard_page
from system_dashboard import show_system_dashboard_page
from tool_system import show_tool_system_page

st.set_page_config(
    page_title="Chandu AI Lab",
    page_icon="AI",
    layout="wide",
    initial_sidebar_state="expanded",
)

from splash import show_splash
show_splash()

apply_theme()

st.markdown(
    """
    <style>
    [data-testid="stExpandSidebarButton"]{
        opacity:1 !important;
        visibility:visible !important;
        display:flex !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if "orchestrator" not in st.session_state:
    st.session_state.orchestrator = MasterOrchestrator()

orchestrator: MasterOrchestrator = st.session_state.orchestrator

if "active_page" not in st.session_state:
    st.session_state.active_page = "Home"


def navigate_to(target_page: str) -> None:
    st.session_state.active_page = target_page
    st.rerun()


@st.cache_resource(show_spinner=False)
def _warm_prepared_system():
    return warm_runtime_caches()


if setup_complete():
    _warm_prepared_system()


# ── MINIMALIST GROUPED OS SIDEBAR ───────────────────────────────────────────
page_name = st.session_state.active_page

with st.sidebar:
    st.markdown(
        """
        <div style="
            display:flex; align-items:center; gap:11px;
            padding:0.2rem 0 1rem 0;
            border-bottom:1px solid rgba(255,255,255,0.08);
            margin-bottom:0.9rem;
        ">
            <div style="
                width:38px; height:38px;
                background:linear-gradient(135deg, #a78bfa 0%, #60a5fa 55%, #f3c63f 100%);
                border-radius:12px;
                display:flex; align-items:center; justify-content:center;
                font-family:'Space Grotesk', sans-serif;
                font-size:0.95rem; font-weight:800; color:#0b0c10;
                flex-shrink:0;
                box-shadow:0 4px 16px rgba(167,139,250,0.3);
            ">CK</div>
            <div>
                <div style="
                    font-family:'Space Grotesk', sans-serif;
                    font-size:1.02rem; font-weight:700; color:#f8fafc;
                    letter-spacing:-0.02em; line-height:1.15;
                ">Chandu AI Lab</div>
                <div style="font-size:0.68rem; color:#8b93ab; letter-spacing:0.4px;">
                    Personal AI Operating System
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Home Launchpad Button
    if st.button(
        "✦  Studio Home",
        key="nav_Home",
        type="primary" if page_name == "Home" else "secondary",
        use_container_width=True,
    ):
        navigate_to("Home")

    # Grouped OS Navigation (01 -> 05)
    for grp in MODULE_GROUPS:
        st.markdown(
            f"<div style='font-family:JetBrains Mono,monospace; font-size:0.65rem; font-weight:700; "
            f"letter-spacing:1px; color:{grp['accent']}; text-transform:uppercase; margin:0.85rem 0 0.3rem 0.45rem;'>"
            f"{grp['num']} — {grp['title']}</div>",
            unsafe_allow_html=True,
        )
        for p_key, disp_name, _, _ in grp["items"]:
            if st.button(
                disp_name,
                key=f"nav_{p_key}",
                type="primary" if page_name == p_key else "secondary",
                use_container_width=True,
            ):
                navigate_to(p_key)

    st.markdown("---")

    # Compact Cognitive & Project Status Card
    logs = load_logs()
    if logs:
        stats = compute_stats(logs)
        scores = compute_scores(stats)
        skills = load_skills()
        weakest_txt = ""
        if skills:
            weakest = min(skills.items(), key=lambda x: x[1]["mastery_score"])
            weakest_txt = f"Weakest: {weakest[0]} ({round(weakest[1]['mastery_score'], 2)})"
        st.markdown(
            f"""
            <div style="background:rgba(21,24,34,0.85); border:1px solid rgba(255,255,255,0.08);
                        border-radius:14px; padding:10px 12px; font-size:0.75rem; color:#9ca3b8;">
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                    <span>CSI <b style="color:#f3c63f;">{scores['csi']}</b></span>
                    <span>Depth <b style="color:#a78bfa;">{scores['depth_score']}</b></span>
                </div>
                <div style="font-size:0.70rem; color:#666e85;">{len(logs)} interactions • {weakest_txt}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    project = load_project()
    if project:
        total = len(project["milestones"])
        completed = sum(1 for m in project["milestones"] if m["completed"])
        progress = int((completed / total) * 100) if total else 0
        st.caption(f"Project: `{project['name']}` ({completed}/{total})")
        st.progress(progress)

    guidance = generate_guidance()
    if guidance:
        with st.expander("AI Guidance", expanded=False):
            st.caption(guidance)


# ── OLAP FEATURE ACCESS TRACKING (Once per feature switch, with dwell time) ─
if "olap_session_id" not in st.session_state:
    st.session_state.olap_session_id = f"sess-{uuid.uuid4().hex[:8]}"

_now = time.time()
_prev_page = st.session_state.get("olap_active_page")
if _prev_page != page_name:
    if _prev_page is not None and "olap_page_entered_at" in st.session_state:
        _dwell = max(0.1, _now - st.session_state.olap_page_entered_at)
        log_feature_access(
            feature_name=_prev_page,
            action_type="page_dwell",
            session_id=st.session_state.olap_session_id,
            duration_sec=_dwell,
            model_or_engine="streamlit_ui",
            details=f"Switched from {_prev_page} to {page_name}",
        )
    log_feature_access(
        feature_name=page_name,
        action_type="page_visit",
        session_id=st.session_state.olap_session_id,
        duration_sec=0.5,
        model_or_engine="streamlit_ui",
        details=f"Opened {page_name}",
    )
    st.session_state.olap_active_page = page_name
    st.session_state.olap_page_entered_at = _now

inject_floating_assistant(model=FLOATING_ASSISTANT_MODEL, current_page=page_name)

# ── FLOATING CAPSULE TOP BAR (On sub-pages for 1-click Home return) ─────────
if page_name != "Home":
    tb1, tb2, tb3 = st.columns([0.9, 3.2, 1.0])
    if tb1.button("← Studio Home", key="top_back_home", use_container_width=True):
        navigate_to("Home")
    with tb2:
        st.markdown(
            f"<div style='padding-top:7px; font-size:0.80rem; color:#8b93ab;'>"
            f"CHANDU AI LAB &nbsp;/&nbsp; <b style='color:#f4f6fb;'>{page_name}</b></div>",
            unsafe_allow_html=True,
        )
    if tb3.button("⚡ Ops Hub", key="top_quick_ops", use_container_width=True):
        navigate_to("AI Operations Hub")


# ── PAGE ROUTING ────────────────────────────────────────────────────────────
if page_name == "Home":
    show_home_page(navigate_to, stat_card)
elif page_name == "Brain":
    show_brain_page(page_header, orchestrator)
elif page_name == "System Setup":
    show_setup_wizard_page(page_header)
elif page_name == "Builder":
    show_builder_page(page_header, orchestrator)
elif page_name == "Knowledge":
    show_knowledge_page(page_header)
elif page_name == "Experiments":
    show_experiments_page(page_header)
elif page_name == "Dashboard":
    show_dashboard_page(page_header, stat_card)
elif page_name == "AI Operations Hub":
    show_ops_hub_page(page_header, stat_card)
elif page_name == "OLAP Warehouse":
    show_olap_warehouse_page(page_header, stat_card)
elif page_name == "Video Studio":
    show_video_studio_page(page_header, stat_card)
elif page_name == "Turing Machine Lab":
    show_turing_lab_page(page_header, stat_card)
elif page_name == "Automata Workbench":
    show_automata_workbench_page(page_header, stat_card)
elif page_name == "Neocortex":
    show_neocortex_page(page_header, MODEL_MAP)
elif page_name == "Physics":
    show_physics_page(page_header, MODEL_MAP)
elif page_name == "Game Lab":
    show_game_lab_page(page_header)
elif page_name == "Neural Network Visualiser":
    show_nn_visualiser_page(page_header)
elif page_name == "System Dashboard":
    show_system_dashboard_page(page_header)
elif page_name == "Tool System":
    show_tool_system_page(page_header)
elif page_name == "GitHub":
    show_github_tool_page(page_header)
elif page_name == "AI File Assistant":
    show_ai_file_assistant_page(page_header)
else:
    st.error(f"Unknown page: {page_name}")
