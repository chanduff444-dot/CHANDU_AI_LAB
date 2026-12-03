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

st.markdown("""
<style>
[data-testid="stExpandSidebarButton"]{
    opacity:1 !important;
    visibility:visible !important;
    display:flex !important;
}
</style>
""", unsafe_allow_html=True)

if "orchestrator" not in st.session_state:
    st.session_state.orchestrator = MasterOrchestrator()

orchestrator: MasterOrchestrator = st.session_state.orchestrator


@st.cache_resource(show_spinner=False)
def _warm_prepared_system():
    return warm_runtime_caches()


if setup_complete():
    _warm_prepared_system()


# SIDEBAR
page_name = st.session_state.get("page", "Brain")
with st.sidebar:

    st.markdown("""
    <div style="
        display: flex;
        align-items: center;
        gap: 10px;
        padding: 0.25rem 0 1rem 0;
        border-bottom: 1px solid #2a2a2a;
        margin-bottom: 1.25rem;
    ">
        <div style="
            width: 36px; height: 36px;
            background: linear-gradient(135deg, #1a73e8, #00897b);
            border-radius: 10px;
            display: flex; align-items: center; justify-content: center;
            font-size: 1.1rem;
            flex-shrink: 0;
            box-shadow: 0 2px 8px rgba(26,115,232,0.3);
        ">AI</div>
        <div>
            <div style="
                font-family: 'DM Sans', sans-serif;
                font-size: 1rem;
                font-weight: 700;
                color: #e8eaed;
                letter-spacing: -0.3px;
                line-height: 1.2;
            ">Chandu AI Lab</div>
            <div style="
                font-size: 0.68rem;
                color: #9aa0a6;
                font-weight: 400;
                letter-spacing: 0.3px;
            ">Personal AI Operating System</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    project = load_project()
    if project:
        st.markdown("**Active Project**")
        st.markdown(f"`{project['name']}`")
        st.caption(project["goal"])

        total     = len(project["milestones"])
        completed = sum(1 for m in project["milestones"] if m["completed"])
        progress  = int((completed / total) * 100) if total else 0

        st.progress(progress)
        st.caption(f"{completed}/{total} milestones")
        st.markdown("---")

    logs = load_logs()
    if logs:
        stats  = compute_stats(logs)
        scores = compute_scores(stats)

        col1, col2 = st.columns(2)
        col1.metric("CSI", scores["csi"])
        col2.metric("Depth", scores["depth_score"])

        skills = load_skills()
        if skills:
            weakest = min(skills.items(), key=lambda x: x[1]["mastery_score"])
            st.markdown("**Weakest Skill**")
            st.caption(f"{weakest[0]} - {round(weakest[1]['mastery_score'], 2)}")

        st.caption(f"{len(logs)} interactions logged")

        csi = scores["csi"]
        if csi >= 7:
            st.success("System: Strong")
        elif csi >= 4:
            st.warning("System: Developing")
        else:
            st.error("System: Needs Focus")
    else:
        st.info("No data yet - start chatting!")

    guidance = generate_guidance()
    if guidance:
        st.markdown("---")
        st.markdown("**Suggestion**")
        st.warning(guidance)

    st.markdown("---")

    page = st.selectbox(
        "Navigate",
        [
            "Brain",
            "System Setup",
            "Builder",
            "Knowledge",
            "Experiments",
            "Dashboard",
            "AI Operations Hub",
            "OLAP Warehouse",
            "Video Studio",
            "Turing Machine Lab",
            "Automata Workbench",
            "Neocortex",
            "Physics",
            "Game Lab",
            "Neural Network Visualiser",
            "System Dashboard",
            "Tool System",
            "GitHub",
            "AI File Assistant",
        ],
    )

page_name = page

# --- OLAP Feature Access Tracking (logs once per feature switch, with dwell duration) ---
if "olap_session_id" not in st.session_state:
    st.session_state.olap_session_id = f"sess-{uuid.uuid4().hex[:8]}"

_now = time.time()
_prev_page = st.session_state.get("olap_active_page")
if _prev_page != page_name:
    _dwell = 0.0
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


if page_name == "Brain":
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
