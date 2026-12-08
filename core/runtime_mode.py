"""Runtime mode helpers separating Public Web Showcase from Local Desktop/Full mode."""

from __future__ import annotations

import os
from pathlib import Path


SHOWCASE_ALLOWED_PAGES = frozenset({
    "Home",
    "Game Lab Engine",
    "Video Studio",
    "Game Lab",
    "Neural Network Visualiser",
    "Turing Machine Lab",
    "Automata Workbench",
    "Physics",
    "OLAP Warehouse",
    "AI Operations Hub",
    "Experiments",
    "System Dashboard",
})


def is_cloud_environment() -> bool:
    """Return True when executing on Streamlit Community Cloud / hosted container."""
    if Path("/mount/src").exists():
        return True
    for env_key in ("STREAMLIT_SHARING_MODE", "STREAMLIT_CLOUD"):
        val = os.getenv(env_key, "").strip().lower()
        if val in ("1", "true", "yes", "on"):
            return True
    if os.getenv("HOSTNAME", "").strip().lower().startswith("streamlit"):
        return True
    return False


def is_showcase_mode() -> bool:
    """Return True when Streamlit should run in Public Showcase mode.

    On Streamlit Cloud this is locked to True so unsafe shell/local-LLM views
    cannot be enabled remotely. Locally it defaults to True and can be bypassed
    with ``CK_SHOWCASE_MODE=0`` for legacy 20-module Streamlit.
    """
    if is_cloud_environment():
        return True
    val = os.getenv("CK_SHOWCASE_MODE", "1").strip().lower()
    return val not in ("0", "false", "no", "off", "full", "local")
