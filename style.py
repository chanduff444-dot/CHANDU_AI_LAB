"""
Chandu AI Lab — AWSMD-Inspired Atmospheric Dark Design System
=============================================================
Built for long coding sessions with agency-grade editorial polish:
  - Deep carbon-obsidian canvas (#0b0c10) with soft ambient radial gradient mist
  - Oversized tight-tracked display typography (Plus Jakarta Sans + Space Grotesk + JetBrains Mono)
  - Generously rounded elevated surfaces (20-26px) & pill-shaped controls (999px)
  - Smooth hover micro-interactions & unified dark styling across all 19 pages
"""

from __future__ import annotations

import streamlit as st


def apply_theme() -> None:
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

        :root {
            --bg:             #07080c;
            --bg-elevated:    #0f1118;
            --surface:        #131620;
            --surface2:       #181c28;
            --surface3:       #222736;
            --border:         rgba(255, 255, 255, 0.08);
            --border-strong:  rgba(255, 255, 255, 0.14);

            --accent:         #e11d38;   /* CK Labs Crimson Orbital Red */
            --accent-blue:    #cbd5e1;   /* Brushed Chrome Silver */
            --accent-gold:    #f3c63f;   /* Highlight Gold */
            --accent-mint:    #34d399;   /* Crisp Emerald */
            --accent-coral:   #fb7185;   /* Alert Coral */

            --blue:           #60a5fa;
            --teal:           #34d399;
            --green:          #34d399;
            --red:            #fb7185;
            --amber:          #f3c63f;
            --purple:         #a78bfa;

            --text:           #f4f6fb;
            --text-2:         #9ca3b8;
            --text-3:         #666e85;

            --radius-sm:      10px;
            --radius-md:      16px;
            --radius-lg:      22px;
            --radius-xl:      28px;
            --radius-pill:    999px;

            --font:           'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
            --font-display:   'Space Grotesk', 'Plus Jakarta Sans', sans-serif;
            --font-mono:      'JetBrains Mono', monospace;
        }

        /* ── Atmospheric Dark Canvas (Eye-Friendly for Long Sessions) ── */
        html, body, [class*="css"] {
            font-family: var(--font) !important;
            color: var(--text) !important;
        }

        .stApp {
            background:
                radial-gradient(880px 480px at 14% -8%, rgba(225, 29, 56, 0.13), transparent 62%),
                radial-gradient(760px 440px at 88% 4%, rgba(203, 213, 225, 0.07), transparent 58%),
                radial-gradient(600px 380px at 52% 96%, rgba(225, 29, 56, 0.05), transparent 62%),
                var(--bg) !important;
        }

        #MainMenu, footer, header { visibility: hidden; }
        .stDeployButton { display: none !important; }

        .block-container {
            padding-top: 1.5rem !important;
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

        h2 {
            font-family: var(--font-display) !important;
            font-size: 1.3rem !important;
            font-weight: 600 !important;
            letter-spacing: -0.025em !important;
            color: var(--text) !important;
        }

        h3, h4 {
            font-family: var(--font-display) !important;
            font-weight: 600 !important;
            letter-spacing: -0.015em !important;
            color: var(--text) !important;
        }

        p, li, label, .stMarkdown {
            color: var(--text-2);
        }

        code, pre {
            font-family: var(--font-mono) !important;
        }

        /* ── Minimalist Glass Sidebar ─────────────────────────────────── */
        section[data-testid="stSidebar"] {
            background: rgba(14, 16, 24, 0.94) !important;
            border-right: 1px solid var(--border) !important;
            backdrop-filter: blur(18px) !important;
        }

        section[data-testid="stSidebar"] .stButton > button {
            background: transparent !important;
            border: 1px solid transparent !important;
            color: var(--text-2) !important;
            border-radius: var(--radius-pill) !important;
            padding: 0.44rem 0.9rem !important;
            font-size: 0.84rem !important;
            font-weight: 500 !important;
            justify-content: flex-start !important;
            text-align: left !important;
            transition: all 0.18s ease !important;
        }

        section[data-testid="stSidebar"] .stButton > button:hover {
            background: rgba(255, 255, 255, 0.06) !important;
            border-color: var(--border) !important;
            color: var(--text) !important;
            transform: translateX(3px);
        }

        section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, rgba(225, 29, 56, 0.26), rgba(159, 18, 57, 0.16)) !important;
            border: 1px solid rgba(225, 29, 56, 0.55) !important;
            color: #ffffff !important;
            font-weight: 700 !important;
            box-shadow: 0 4px 18px rgba(225, 29, 56, 0.18) !important;
        }

        /* ── Pill Buttons (CK Labs Capsule Style) ─────────────────────── */
        .stButton > button, .stDownloadButton > button {
            background: var(--surface2) !important;
            color: var(--text) !important;
            border: 1px solid var(--border-strong) !important;
            border-radius: var(--radius-pill) !important;
            padding: 0.52rem 1.2rem !important;
            font-family: var(--font) !important;
            font-size: 0.86rem !important;
            font-weight: 600 !important;
            letter-spacing: -0.01em !important;
            transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease, background 0.18s ease !important;
        }

        .stButton > button:hover, .stDownloadButton > button:hover {
            transform: translateY(-2px);
            border-color: rgba(225, 29, 56, 0.58) !important;
            background: #202536 !important;
            box-shadow: 0 8px 24px rgba(0, 0, 0, 0.35) !important;
        }

        .stButton > button[kind="primary"], .stDownloadButton > button[kind="primary"] {
            background: linear-gradient(135deg, #e11d38 0%, #be123c 100%) !important;
            color: #ffffff !important;
            border: none !important;
            font-weight: 700 !important;
            box-shadow: 0 6px 22px rgba(225, 29, 56, 0.30) !important;
        }

        .stButton > button[kind="primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {
            filter: brightness(1.10);
            box-shadow: 0 10px 28px rgba(225, 29, 56, 0.45) !important;
        }

        /* ── Capsule Tabs ─────────────────────────────────────────────── */
        .stTabs [data-baseweb="tab-list"] {
            gap: 8px !important;
            background: rgba(19, 22, 32, 0.90) !important;
            border: 1px solid var(--border) !important;
            border-radius: var(--radius-pill) !important;
            padding: 5px !important;
            width: fit-content !important;
        }

        .stTabs [data-baseweb="tab"] {
            border-radius: var(--radius-pill) !important;
            padding: 8px 18px !important;
            font-size: 0.84rem !important;
            font-weight: 600 !important;
            color: var(--text-2) !important;
            border: none !important;
            background: transparent !important;
            transition: all 0.18s ease !important;
        }

        .stTabs [aria-selected="true"] {
            background: linear-gradient(135deg, rgba(225, 29, 56, 0.28), rgba(159, 18, 57, 0.18)) !important;
            color: #ffffff !important;
            box-shadow: 0 2px 12px rgba(225, 29, 56, 0.22) !important;
        }

        .stTabs [data-baseweb="tab-highlight"] {
            display: none !important;
        }

        /* ── Inputs, Textareas, Selectboxes, Expanders ────────────────── */
        .stTextInput > div > div,
        .stTextArea > div > div,
        .stNumberInput > div > div,
        .stSelectbox > div > div,
        .stMultiSelect > div > div {
            background: var(--surface) !important;
            border: 1px solid var(--border-strong) !important;
            border-radius: 14px !important;
            color: var(--text) !important;
        }

        .stTextInput > div > div:focus-within,
        .stTextArea > div > div:focus-within,
        .stSelectbox > div > div:focus-within {
            border-color: var(--accent) !important;
            box-shadow: 0 0 0 3px rgba(167, 139, 250, 0.15) !important;
        }

        details[data-testid="stExpander"] {
            background: rgba(21, 24, 34, 0.78) !important;
            border: 1px solid var(--border) !important;
            border-radius: var(--radius-md) !important;
            overflow: hidden !important;
        }

        /* ── Metrics & DataFrames ─────────────────────────────────────── */
        [data-testid="stMetric"] {
            background: var(--surface) !important;
            border: 1px solid var(--border) !important;
            border-radius: var(--radius-md) !important;
            padding: 0.85rem 1rem !important;
        }

        [data-testid="stDataFrame"] {
            border: 1px solid var(--border) !important;
            border-radius: var(--radius-md) !important;
            overflow: hidden !important;
        }

        /* ── Progress Bar (Chandu Signature Gold) ─────────────────────── */
        .stProgress > div > div {
            background: linear-gradient(90deg, #9f1239, #e11d38, #f8fafc) !important;
            border-radius: var(--radius-pill) !important;
            box-shadow: 0 0 12px rgba(225, 29, 56, 0.42) !important;
        }

        .stProgress > div {
            background: var(--surface3) !important;
            border-radius: var(--radius-pill) !important;
        }

        /* ── Chat Messages ────────────────────────────────────────────── */
        [data-testid="stChatMessage"] {
            background: rgba(21, 24, 34, 0.76) !important;
            border: 1px solid var(--border) !important;
            border-radius: var(--radius-lg) !important;
            padding: 1rem 1.25rem !important;
            margin-bottom: 0.75rem !important;
        }

        hr {
            border-color: var(--border) !important;
        }

        /* ── Custom AWSMD Bento Cards ─────────────────────────────────── */
        .awsmd-card {
            background: linear-gradient(155deg, rgba(26, 30, 44, 0.92), rgba(17, 20, 30, 0.94));
            border: 1px solid rgba(255, 255, 255, 0.08);
            border-radius: 22px;
            padding: 1.35rem 1.4rem;
            transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
            position: relative;
            overflow: hidden;
        }
        .awsmd-card:hover {
            transform: translateY(-3px);
            border-color: rgba(225, 29, 56, 0.48);
            box-shadow: 0 16px 38px rgba(0, 0, 0, 0.46);
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(badge: str, title: str, subtitle: str = "") -> None:
    """Editorial AWSMD-style module header with pill eyebrow badge & display typography."""
    sub_html = (
        f'<div style="font-size:0.92rem; color:#9ca3b8; margin-top:6px; max-width:780px; line-height:1.5;">{subtitle}</div>'
        if subtitle
        else ""
    )
    st.markdown(
        f'<div style="background:linear-gradient(135deg, rgba(20,23,34,0.92) 0%, rgba(11,12,18,0.96) 72%, rgba(45,10,18,0.72) 100%); '
        f'border:1px solid rgba(255,255,255,0.09); border-radius:24px; padding:1.4rem 1.7rem; margin-bottom:1.35rem; position:relative; overflow:hidden;">'
        f'<div style="position:absolute; top:-40px; right:-40px; width:200px; height:200px; background:radial-gradient(circle, rgba(225,29,56,0.22), transparent 70%); pointer-events:none;"></div>'
        f'<div style="display:inline-flex; align-items:center; gap:6px; font-size:0.70rem; font-weight:700; letter-spacing:1.1px; text-transform:uppercase; '
        f'color:#fda4af; background:rgba(225,29,56,0.14); border:1px solid rgba(225,29,56,0.38); padding:4px 12px; border-radius:999px; margin-bottom:0.65rem;">● {badge}</div>'
        f'<div style="font-family:\'Space Grotesk\',\'Plus Jakarta Sans\',sans-serif; font-size:1.85rem; font-weight:700; color:#f8fafc; letter-spacing:-0.035em; line-height:1.15;">{title}</div>'
        f'{sub_html}</div>',
        unsafe_allow_html=True,
    )


def stat_card(label: str, value: str, color: str = "#a78bfa") -> None:
    """Elevated dark-glass KPI card with subtle ambient corner glow."""
    st.markdown(
        f"""
        <div class="awsmd-card" style="padding:1.15rem 1.3rem;">
            <div style="
                position:absolute; top:-22px; right:-22px; width:96px; height:96px;
                background: radial-gradient(circle, {color}38, transparent 70%);
                pointer-events:none;
            "></div>
            <div style="
                font-size:0.68rem; font-weight:700; color:#8b93ab;
                text-transform:uppercase; letter-spacing:1.1px; margin-bottom:0.45rem;
            ">{label}</div>
            <div style="
                font-family:'Space Grotesk', sans-serif;
                font-size:1.85rem; font-weight:700; color:{color};
                letter-spacing:-0.03em; line-height:1.05;
            ">{value}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def tag(text: str, color: str = "#a78bfa") -> None:
    st.markdown(
        f"""
        <span style="
            display:inline-block;
            background:{color}22;
            color:{color};
            border:1px solid {color}55;
            font-size:0.72rem;
            font-weight:700;
            padding:3px 11px;
            border-radius:999px;
            letter-spacing:0.3px;
        ">{text}</span>
        """,
        unsafe_allow_html=True,
    )
