"""
CK LABS (Chandu AI Lab) — AWSMD Architectural White Editorial Design System
===========================================================================
Exact crisp white editorial studio palette:
  - Canvas:       #f8f9fb (soft architectural alabaster)
  - Surfaces:     #ffffff (pure white elevated cards with 1px #e5e7eb hairlines)
  - Primary Ink:  #0f172a (deep slate-black)
  - Secondary:    #475569 (editorial slate)
  - Accent Blue:  #2563eb (electric royal cobalt)
  - Primary CTA:  #0b1528 (midnight navy solid pill)
  - Typography:   Plus Jakarta Sans + Space Grotesk + JetBrains Mono
"""

from __future__ import annotations

import streamlit as st


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

        :root {
            --bg:             #f8f9fb;
            --bg-elevated:    #ffffff;
            --surface:        #ffffff;
            --surface2:       #f1f4f9;
            --surface3:       #e5eaf2;
            --border:         #e5e7eb;
            --border-strong:  #d1d5db;

            --navy:           #0b1528;
            --accent:         #2563eb;
            --accent-hover:   #1d4ed8;
            --blue:           #2563eb;
            --teal:           #0d9488;
            --green:          #16a34a;
            --red:            #dc2626;
            --amber:          #d97706;
            --purple:         #7c3aed;

            --text:           #0f172a;
            --text-2:         #475569;
            --text-3:         #64748b;

            --radius-sm:      10px;
            --radius-md:      14px;
            --radius-lg:      18px;
            --radius-xl:      24px;
            --radius-pill:    999px;

            --font:           'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            --font-display:   'Space Grotesk', 'Plus Jakarta Sans', sans-serif;
            --font-mono:      'JetBrains Mono', monospace;
        }

        html, body, [class*="css"] {
            font-family: var(--font) !important;
            color: var(--text) !important;
        }

        .stApp {
            background: var(--bg) !important;
        }

        #MainMenu, footer, header { visibility: hidden; }
        .stDeployButton { display: none !important; }

        .block-container {
            padding-top: 1.15rem !important;
            padding-bottom: 3rem !important;
            max-width: 1380px !important;
        }

        /* ── Editorial Typography ─────────────────────────────────────── */
        h1 {
            font-family: var(--font-display) !important;
            font-size: 2.15rem !important;
            font-weight: 700 !important;
            letter-spacing: -0.04em !important;
            color: var(--text) !important;
            border: none !important;
            padding-bottom: 0 !important;
        }

        h2, h3, h4 {
            font-family: var(--font-display) !important;
            font-weight: 700 !important;
            letter-spacing: -0.025em !important;
            color: var(--text) !important;
        }

        p, li, label, .stMarkdown {
            color: var(--text-2);
        }

        code, pre {
            font-family: var(--font-mono) !important;
        }

        /* ── Clean Light Architectural Sidebar ────────────────────────── */
        section[data-testid="stSidebar"] {
            background: #ffffff !important;
            border-right: 1px solid var(--border) !important;
        }

        section[data-testid="stSidebar"] .stButton > button {
            background: transparent !important;
            border: 1px solid transparent !important;
            color: #334155 !important;
            border-radius: 10px !important;
            padding: 0.42rem 0.85rem !important;
            font-size: 0.84rem !important;
            font-weight: 500 !important;
            justify-content: flex-start !important;
            text-align: left !important;
            transition: all 0.16s ease !important;
            box-shadow: none !important;
        }

        section[data-testid="stSidebar"] .stButton > button:hover {
            background: #f1f5f9 !important;
            color: #0f172a !important;
            transform: translateX(2px);
        }

        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: #0b1528 !important;
            border: 1px solid #0b1528 !important;
            color: #ffffff !important;
            font-weight: 600 !important;
            box-shadow: 0 4px 12px rgba(11, 21, 40, 0.16) !important;
        }

        /* ── Crisp AWSMD Buttons ──────────────────────────────────────── */
        .stButton > button, .stDownloadButton > button {
            background: #ffffff !important;
            color: #0f172a !important;
            border: 1px solid #d1d5db !important;
            border-radius: 10px !important;
            padding: 0.50rem 1.15rem !important;
            font-family: var(--font) !important;
            font-size: 0.85rem !important;
            font-weight: 600 !important;
            letter-spacing: -0.01em !important;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04) !important;
            transition: all 0.16s ease !important;
        }

        .stButton > button:hover, .stDownloadButton > button:hover {
            transform: translateY(-1px);
            border-color: #2563eb !important;
            color: #2563eb !important;
            background: #f8faff !important;
            box-shadow: 0 6px 18px rgba(37, 99, 235, 0.10) !important;
        }

        .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
            background: #0b1528 !important;
            color: #ffffff !important;
            border: 1px solid #0b1528 !important;
            font-weight: 600 !important;
            box-shadow: 0 4px 14px rgba(11, 21, 40, 0.18) !important;
        }

        .stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {
            background: #2563eb !important;
            border-color: #2563eb !important;
            color: #ffffff !important;
            box-shadow: 0 8px 22px rgba(37, 99, 235, 0.28) !important;
        }

        /* ── Editorial Pill Tabs ──────────────────────────────────────── */
        .stTabs [data-baseweb="tab-list"] {
            gap: 6px !important;
            background: #ffffff !important;
            border: 1px solid var(--border) !important;
            border-radius: 12px !important;
            padding: 4px !important;
            width: fit-content !important;
        }

        .stTabs [data-baseweb="tab"] {
            border-radius: 9px !important;
            padding: 7px 16px !important;
            font-size: 0.84rem !important;
            font-weight: 600 !important;
            color: #475569 !important;
            border: none !important;
            background: transparent !important;
        }

        .stTabs [aria-selected="true"] {
            background: #0b1528 !important;
            color: #ffffff !important;
        }

        .stTabs [data-baseweb="tab-highlight"] {
            display: none !important;
        }

        /* ── Clean Light Inputs, Selectboxes & Expanders ──────────────── */
        .stTextInput > div > div,
        .stTextArea > div > div,
        .stNumberInput > div > div,
        .stSelectbox > div > div,
        .stMultiSelect > div > div {
            background: #ffffff !important;
            border: 1px solid #d1d5db !important;
            border-radius: 10px !important;
            color: #0f172a !important;
        }

        .stTextInput > div > div:focus-within,
        .stTextArea > div > div:focus-within,
        .stSelectbox > div > div:focus-within {
            border-color: #2563eb !important;
            box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.12) !important;
        }

        details[data-testid="stExpander"] {
            background: #ffffff !important;
            border: 1px solid var(--border) !important;
            border-radius: 14px !important;
            overflow: hidden !important;
        }

        /* ── Metrics, DataFrames & Chat ───────────────────────────────── */
        [data-testid="stMetric"] {
            background: #ffffff !important;
            border: 1px solid var(--border) !important;
            border-radius: 14px !important;
            padding: 0.85rem 1rem !important;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid var(--border) !important;
            border-radius: 14px !important;
            overflow: hidden !important;
        }

        [data-testid="stChatMessage"] {
            background: #ffffff !important;
            border: 1px solid var(--border) !important;
            border-radius: 16px !important;
            padding: 1rem 1.25rem !important;
            margin-bottom: 0.75rem !important;
        }

        /* ── Cobalt Progress Bar ──────────────────────────────────────── */
        .stProgress > div > div {
            background: linear-gradient(90deg, #0b1528, #2563eb, #60a5fa) !important;
            border-radius: var(--radius-pill) !important;
        }

        .stProgress > div {
            background: #e2e8f0 !important;
            border-radius: var(--radius-pill) !important;
        }

        hr {
            border-color: var(--border) !important;
        }

        /* ── AWSMD Motion & Per-Module Keyframes (60fps GPU) ──────────── */
        @keyframes ckFadeUp {
            from { opacity: 0; transform: translateY(14px); }
            to   { opacity: 1; transform: translateY(0); }
        }
        @keyframes ckFloatSlow {
            0%, 100% { transform: translateY(0px); }
            50%      { transform: translateY(-7px); }
        }
        @keyframes ckSpinSlow {
            from { transform: rotate(0deg); }
            to   { transform: rotate(360deg); }
        }
        @keyframes ckPulseRing {
            0%   { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0.45); }
            70%  { box-shadow: 0 0 0 9px rgba(37, 99, 235, 0); }
            100% { box-shadow: 0 0 0 0 rgba(37, 99, 235, 0); }
        }
        @keyframes ckTapeHead {
            0%, 100% { transform: translateX(0px); }
            50%      { transform: translateX(12px); }
        }
        @keyframes ckEqualizer {
            0%, 100% { transform: scaleY(0.35); }
            50%      { transform: scaleY(1.0); }
        }
        @keyframes ckPlayhead {
            0%   { transform: translateX(0px); }
            100% { transform: translateX(16px); }
        }
        @keyframes ckParallelBar {
            0%, 100% { width: 32%; }
            50%      { width: 92%; }
        }
        @keyframes ckScanBeam {
            0%, 100% { transform: translateY(0px); opacity: 0.4; }
            50%      { transform: translateY(12px); opacity: 1; }
        }
        @keyframes ckBounceDot {
            0%, 100% { transform: translate(0px, 0px); }
            25%      { transform: translate(9px, 0px); }
            50%      { transform: translate(9px, 9px); }
            75%      { transform: translate(0px, 9px); }
        }
        @keyframes ckLineSweep {
            0%   { transform: scaleX(0); transform-origin: left; }
            100% { transform: scaleX(1); transform-origin: left; }
        }

        /* ── AWSMD White Module Cards ─────────────────────────────────── */
        .awsmd-white-card {
            background: #ffffff;
            border: 1px solid #e5e7eb;
            border-radius: 16px;
            padding: 1.15rem 1.25rem;
            box-shadow: 0 2px 10px rgba(15, 23, 42, 0.03);
            transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.22s ease, border-color 0.22s ease;
            animation: ckFadeUp 0.45s cubic-bezier(0.22, 1, 0.36, 1) both;
            position: relative;
            overflow: hidden;
        }
        .awsmd-white-card::after {
            content: "";
            position: absolute;
            top: 0; left: 0; right: 0; height: 2px;
            background: linear-gradient(90deg, #2563eb, #60a5fa, transparent);
            transform: scaleX(0);
            transform-origin: left;
            transition: transform 0.28s ease;
        }
        .awsmd-white-card:hover {
            transform: translateY(-4px);
            border-color: #93c5fd;
            box-shadow: 0 14px 32px rgba(37, 99, 235, 0.10);
        }
        .awsmd-white-card:hover::after {
            transform: scaleX(1);
        }
        .awsmd-white-card:hover .mod-arrow {
            transform: translateX(4px);
            color: #2563eb;
        }
        .mod-arrow {
            transition: transform 0.2s ease, color 0.2s ease;
            color: #94a3b8;
            font-weight: 700;
        }
        .ck-page-header {
            animation: ckFadeUp 0.42s cubic-bezier(0.22, 1, 0.36, 1) both;
        }
        .ck-live-dot {
            display: inline-block; width: 7px; height: 7px; border-radius: 50%;
            background: #2563eb; animation: ckPulseRing 2.1s infinite;
        }
        .ck-hero-float {
            animation: ckFloatSlow 5.5s ease-in-out infinite;
        }
        .ck-spin-slow {
            transform-box: fill-box; transform-origin: center;
            animation: ckSpinSlow 14s linear infinite;
        }
        .mod-anim-box {
            width: 34px; height: 34px; border-radius: 10px;
            background: #f1f5ff; border: 1px solid #dbeafe;
            display: inline-flex; align-items: center; justify-content: center;
            flex-shrink: 0; position: relative; overflow: hidden;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(badge: str, title: str, subtitle: str = "") -> None:
    """Crisp AWSMD White Editorial page header."""
    sub_html = (
        f'<div style="font-size:0.92rem; color:#475569; margin-top:6px; max-width:780px; line-height:1.55;">{subtitle}</div>'
        if subtitle
        else ""
    )
    st.markdown(
        '<div class="ck-page-header" style="background:#ffffff; border:1px solid #e5e7eb; border-radius:20px; padding:1.4rem 1.75rem; '
        'margin-bottom:1.35rem; box-shadow:0 2px 12px rgba(15,23,42,0.03); position:relative; overflow:hidden;">'
        '<div style="position:absolute; top:0; left:0; right:0; height:3px; background:linear-gradient(90deg,#0b1528,#2563eb,#60a5fa); animation:ckLineSweep 0.65s ease both;"></div>'
        f'<div style="display:inline-flex; align-items:center; gap:8px; font-family:\'JetBrains Mono\',monospace; '
        f'font-size:0.70rem; font-weight:700; letter-spacing:1.2px; text-transform:uppercase; color:#2563eb; margin-bottom:0.45rem;">'
        f'<span class="ck-live-dot"></span> {badge}</div>'
        f'<div style="font-family:\'Space Grotesk\',\'Plus Jakarta Sans\',sans-serif; font-size:1.95rem; font-weight:700; '
        f'color:#0f172a; letter-spacing:-0.035em; line-height:1.15;">{title}</div>'
        f'{sub_html}</div>',
        unsafe_allow_html=True,
    )


def stat_card(label: str, value: str, color: str = "#2563eb") -> None:
    """Clean elevated white KPI card matching AWSMD editorial geometry."""
    st.markdown(
        '<div class="awsmd-white-card" style="padding:1.05rem 1.25rem;">'
        f'<div style="font-size:0.68rem; font-weight:700; color:#64748b; text-transform:uppercase; letter-spacing:1px; margin-bottom:0.4rem;">{label}</div>'
        f'<div style="font-family:\'Space Grotesk\',sans-serif; font-size:1.85rem; font-weight:700; color:{color}; letter-spacing:-0.03em; line-height:1.05;">{value}</div>'
        '</div>',
        unsafe_allow_html=True,
    )


def tag(text: str, color: str = "#2563eb") -> None:
    st.markdown(
        f'<span style="display:inline-block; background:{color}14; color:{color}; border:1px solid {color}38; '
        f'font-size:0.72rem; font-weight:700; padding:3px 10px; border-radius:999px; letter-spacing:0.3px;">{text}</span>',
        unsafe_allow_html=True,
    )
