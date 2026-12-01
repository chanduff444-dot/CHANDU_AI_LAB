import pandas as pd
import streamlit as st

from chandu_lab.experiment_tracker import (
    analyze_experiments,
    list_experiments,
    log_experiment,
)
from core.pdf_report import build_experiments_pdf


def show_experiments_page(page_header):
    page_header("Experiments", "Experiment Lab", "Track, compare, and analyze your model runs")

    st.subheader("Log New Experiment")

    with st.form("experiment_form"):
        c1, c2 = st.columns(2)
        name = c1.text_input("Project Name")
        model = c2.text_input("Model Name")
        dataset = st.text_input("Dataset Used")
        c3, c4 = st.columns(2)
        accuracy = c3.number_input("Accuracy", step=0.01, format="%.4f")
        loss = c4.number_input("Loss", step=0.01, format="%.4f")
        notes = st.text_area("Notes", height=80)
        submitted = st.form_submit_button("Log Experiment")

    if submitted:
        if not name or not model:
            st.warning("Please fill in at least Project Name and Model Name.")
        else:
            st.success(log_experiment(name, model, dataset, accuracy, loss, notes))

    st.divider()

    experiments = list_experiments()

    if not experiments:
        st.info("No experiments yet - log your first run above.")
        return

    df = pd.DataFrame(experiments)

    st.subheader("Experiment History")
    st.dataframe(df, use_container_width=True)

    st.divider()

    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Accuracy")
        if "accuracy" in df.columns:
            st.line_chart(df["accuracy"])
    with col_b:
        st.subheader("Loss")
        if "loss" in df.columns:
            st.line_chart(df["loss"])

    st.divider()
    st.subheader("Best Performance")

    best_acc = df.loc[df["accuracy"].idxmax()]
    lowest_loss = df.loc[df["loss"].idxmin()]

    r1, r2 = st.columns(2)
    r1.success(f"Best Accuracy: **{best_acc['accuracy']}** - {best_acc['name']}")
    r2.success(f"Lowest Loss: **{lowest_loss['loss']}** - {lowest_loss['name']}")

    st.divider()
    exp_col1, exp_col2 = st.columns([1.2, 1.2])
    analysis_result = st.session_state.get("last_exp_analysis", "")
    with exp_col1:
        if st.button("Analyze Experiments", use_container_width=True):
            with st.spinner("Analyzing..."):
                try:
                    analysis_result = analyze_experiments()
                    st.session_state.last_exp_analysis = analysis_result
                except Exception as e:
                    st.error(f"Analysis failed: {e}")
    with exp_col2:
        pdf_bytes = build_experiments_pdf(experiments, analysis_text=analysis_result)
        st.download_button(
            "Export PDF Report",
            data=pdf_bytes,
            file_name="chandu_experiments_report.pdf",
            mime="application/pdf",
            use_container_width=True,
            type="primary",
        )

    if analysis_result:
        st.markdown("### AI Experiment Analysis")
        st.write(analysis_result)
