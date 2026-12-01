import os

import streamlit as st

from config.paths import DATASETS_DIR
from ingestion.pdf_ingest import ingest_pdf


def show_knowledge_page(page_header):
    page_header("Knowledge", "Knowledge Base", "Upload PDFs to expand Chandu's memory")

    uploaded_file = st.file_uploader("Drop a PDF here", type=["pdf"])

    if uploaded_file is None:
        return

    os.makedirs(DATASETS_DIR, exist_ok=True)
    save_path = os.path.join(DATASETS_DIR, uploaded_file.name)

    with open(save_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    st.info(f"Saved `{uploaded_file.name}`. Ingesting into memory...")

    with st.spinner("Embedding and storing..."):
        try:
            ingest_pdf(save_path)
            st.success("PDF successfully ingested into Chandu Memory.")
        except Exception as e:
            st.error(f"Ingestion failed: {e}")
