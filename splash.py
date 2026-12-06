"""
CK LABS — Video Logo Loading Splash Page
========================================
Plays assets/ck_labs_intro.mp4 on pure aerospace black (#000000) once per session,
with a smooth animated crimson loading bar and instant Skip/Enter control.
"""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

INTRO_VIDEO_PATH = Path("assets") / "ck_labs_intro.mp4"


@st.cache_data(show_spinner=False)
def _load_intro_video_b64() -> str:
    if not INTRO_VIDEO_PATH.exists():
        return ""
    return base64.b64encode(INTRO_VIDEO_PATH.read_bytes()).decode("ascii")


def show_splash() -> None:
    if st.session_state.get("splash_done"):
        return
    st.session_state["splash_done"] = True

    b64 = _load_intro_video_b64()
    if not b64:
        return

    splash_html = (
        '<style>'
        '@keyframes ckFadeOut { 0%, 84% { opacity: 1; visibility: visible; } 100% { opacity: 0; visibility: hidden; pointer-events: none; } }'
        '@keyframes ckBarFill { 0% { width: 0%; } 100% { width: 100%; } }'
        '#ck-splash-overlay {'
        '  position: fixed; inset: 0; z-index: 999999;'
        '  background: #000000;'
        '  display: flex; flex-direction: column; align-items: center; justify-content: center;'
        '  animation: ckFadeOut 5.6s ease forwards;'
        '}'
        '#ck-splash-video {'
        '  width: min(520px, 82vw); max-height: 70vh; border-radius: 18px;'
        '  object-fit: contain; box-shadow: 0 0 80px rgba(225, 29, 56, 0.16);'
        '}'
        '#ck-splash-bar-wrap {'
        '  width: min(320px, 65vw); height: 3px; background: rgba(255,255,255,0.12);'
        '  border-radius: 999px; overflow: hidden; margin-top: 20px;'
        '}'
        '#ck-splash-bar {'
        '  height: 100%; background: linear-gradient(90deg, #9f1239, #e11d38, #f8fafc);'
        '  animation: ckBarFill 5.1s linear forwards;'
        '}'
        '#ck-splash-status {'
        '  margin-top: 12px; font-family: "JetBrains Mono", monospace; font-size: 11px;'
        '  letter-spacing: 2.2px; text-transform: uppercase; color: #94a3b8;'
        '}'
        '</style>'
        '<div id="ck-splash-overlay" onclick="this.style.display=\'none\'">'
        f'<video id="ck-splash-video" autoplay muted playsinline><source src="data:video/mp4;base64,{b64}" type="video/mp4" /></video>'
        '<div id="ck-splash-bar-wrap"><div id="ck-splash-bar"></div></div>'
        '<div id="ck-splash-status">INITIALIZING CK LABS OS &nbsp;•&nbsp; CLICK ANYWHERE TO ENTER</div>'
        '</div>'
    )
    st.markdown(splash_html, unsafe_allow_html=True)
