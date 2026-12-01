import streamlit as st

from core.analytics import compute_scores, compute_stats, load_logs
from core.skill_map import generate_skill_diagnostics


def show_dashboard_page(page_header, stat_card):
    page_header("Dashboard", "Intelligence Dashboard", "Your cognitive performance at a glance")

    logs = load_logs()

    if logs:
        stats = compute_stats(logs)
        scores = compute_scores(stats)

        c1, c2, c3, c4 = st.columns(4)
        with c1:
            stat_card("CSI", scores["csi"])
        with c2:
            stat_card("Depth", scores["depth_score"], color="#7c4dff")
        with c3:
            stat_card("Balance", scores["balance_score"], color="#00897b")
        with c4:
            stat_card("Ownership", scores["ownership_score"], color="#f29900")

        st.divider()
        st.subheader("Behavioral Ratios")

        ratio_data = {
            "Code": stats["code_ratio"],
            "Theory": stats["theory_ratio"],
            "Retrieval": stats["retrieval_ratio"],
            "Depth": stats["depth_ratio"],
        }
        st.bar_chart(ratio_data)
    else:
        st.info("No interaction data yet - start using the Brain page.")

    st.divider()

    if st.button("Show Skill Diagnostics"):
        with st.spinner("Generating diagnostics..."):
            try:
                skill_data = generate_skill_diagnostics()
                st.subheader("Skill Diagnostics")
                st.text(skill_data)
            except Exception as e:
                st.error(f"Diagnostics failed: {e}")
