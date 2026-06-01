"""Reusable Streamlit UI helpers."""

from __future__ import annotations

import html

import streamlit as st


def apply_global_styles(theme: str = "dark") -> None:
    """Apply premium dashboard styling to Streamlit."""

    dark = theme == "dark"
    background = "#07111f" if dark else "#eef7fb"
    surface = "rgba(12, 27, 45, 0.82)" if dark else "rgba(255, 255, 255, 0.9)"
    surface_alt = "rgba(20, 42, 66, 0.9)" if dark else "rgba(240, 249, 255, 0.96)"
    text = "#e5f7ff" if dark else "#0f172a"
    muted = "#94a3b8" if dark else "#475569"
    border = "rgba(34, 211, 238, 0.22)" if dark else "rgba(14, 116, 144, 0.22)"
    shadow = "0 22px 60px rgba(0, 0, 0, 0.34)" if dark else "0 18px 45px rgba(15, 23, 42, 0.12)"

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        :root {{
            --app-bg: {background};
            --app-surface: {surface};
            --app-surface-alt: {surface_alt};
            --app-text: {text};
            --app-muted: {muted};
            --app-border: {border};
            --app-shadow: {shadow};
            --accent: #22d3ee;
            --accent-strong: #06b6d4;
            --danger: #f43f5e;
            --warning: #facc15;
            --success: #34d399;
        }}

        html, body, [class*="css"] {{
            font-family: 'Inter', 'Segoe UI', sans-serif;
            letter-spacing: 0;
        }}

        .stApp {{
            background:
                radial-gradient(circle at 18% 0%, rgba(34, 211, 238, 0.14), transparent 28%),
                linear-gradient(135deg, var(--app-bg), #0b1f31 55%, var(--app-bg));
            color: var(--app-text);
        }}

        section[data-testid="stSidebar"] {{
            background: linear-gradient(180deg, rgba(5, 18, 32, 0.96), rgba(8, 24, 38, 0.96));
            border-right: 1px solid var(--app-border);
            box-shadow: 12px 0 40px rgba(0, 0, 0, 0.22);
        }}

        section[data-testid="stSidebar"] * {{
            color: #e5f7ff;
        }}

        .block-container {{
            padding-top: 1.25rem;
            padding-bottom: 3.5rem;
            max-width: 1640px;
        }}

        h1, h2, h3 {{
            color: var(--app-text);
            letter-spacing: 0;
        }}

        h2, h3 {{
            margin-top: 1.2rem;
            font-weight: 800;
        }}

        .page-title {{
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1rem;
            margin-bottom: 1.35rem;
            padding: 1.35rem 1.45rem;
            border: 1px solid var(--app-border);
            border-radius: 8px;
            background:
                linear-gradient(135deg, rgba(34, 211, 238, 0.12), rgba(52, 211, 153, 0.05)),
                var(--app-surface);
            box-shadow: var(--app-shadow);
        }}

        .page-title h1 {{
            margin: 0;
            font-size: clamp(2.05rem, 2.8vw, 3rem);
            font-weight: 800;
        }}

        .subtitle {{
            color: var(--app-muted);
            font-size: 1.05rem;
            margin-top: 0.35rem;
            max-width: 980px;
        }}

        .glass-card {{
            background: var(--app-surface);
            border: 1px solid var(--app-border);
            border-radius: 8px;
            box-shadow: var(--app-shadow);
            padding: 1.35rem;
            backdrop-filter: blur(18px);
        }}

        .metric-card {{
            position: relative;
            overflow: hidden;
            min-height: 148px;
            background: var(--app-surface);
            border: 1px solid var(--app-border);
            border-radius: 8px;
            padding: 1.35rem 1.25rem;
            box-shadow: var(--app-shadow);
            transition: transform 160ms ease, border-color 160ms ease, box-shadow 160ms ease;
        }}

        .metric-card:hover {{
            transform: translateY(-2px);
            border-color: rgba(103, 232, 249, 0.55);
            box-shadow: 0 26px 68px rgba(0, 0, 0, 0.38);
        }}

        .metric-card:before {{
            content: "";
            position: absolute;
            inset: 0 0 auto 0;
            height: 3px;
            background: linear-gradient(90deg, #22d3ee, #34d399, #f97316);
        }}

        .metric-label {{
            color: var(--app-muted);
            font-size: 0.84rem;
            text-transform: uppercase;
            font-weight: 700;
        }}

        .metric-value {{
            color: var(--app-text);
            font-size: 2.55rem;
            line-height: 1.12;
            font-weight: 800;
            margin-top: 0.52rem;
        }}

        .metric-help {{
            color: var(--app-muted);
            margin-top: 0.5rem;
            font-size: 0.9rem;
        }}

        .badge-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 0.55rem;
            margin: 0.7rem 0;
        }}

        .badge {{
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            border-radius: 999px;
            padding: 0.38rem 0.68rem;
            border: 1px solid var(--app-border);
            background: var(--app-surface-alt);
            color: var(--app-text);
            font-weight: 700;
            font-size: 0.9rem;
        }}

        div[data-testid="stMetric"] {{
            background: var(--app-surface);
            border: 1px solid var(--app-border);
            border-radius: 8px;
            padding: 0.75rem;
        }}

        .stButton > button,
        .stDownloadButton > button,
        button[kind="primary"] {{
            border-radius: 8px;
            border: 1px solid rgba(34, 211, 238, 0.35);
            background: linear-gradient(135deg, #0891b2, #0f766e);
            color: white;
            font-weight: 800;
            min-height: 2.85rem;
            box-shadow: 0 10px 24px rgba(6, 182, 212, 0.18);
        }}

        .stButton > button:hover,
        .stDownloadButton > button:hover {{
            border-color: rgba(103, 232, 249, 0.65);
            transform: translateY(-1px);
        }}

        div[data-testid="stDataFrame"] {{
            border-radius: 8px;
            border: 1px solid var(--app-border);
            overflow: hidden;
        }}

        .streamlit-expanderHeader {{
            font-weight: 700;
        }}

        div[data-baseweb="select"] > div,
        div[data-baseweb="input"] > div,
        textarea {{
            border-radius: 8px !important;
            border-color: var(--app-border) !important;
            min-height: 2.75rem;
            background-color: rgba(15, 35, 55, 0.72) !important;
        }}

        label, .stMarkdown, .stCaptionContainer {{
            font-size: 0.98rem;
        }}

        .small-note {{
            color: var(--app-muted);
            font-size: 0.95rem;
            line-height: 1.45;
        }}

        .login-wrap {{
            min-height: 0;
            display: block;
            padding: 0 0 1rem;
        }}

        .login-spacer {{
            height: clamp(1.25rem, 9vh, 4.5rem);
        }}

        .login-panel {{
            background: var(--app-surface);
            border: 1px solid var(--app-border);
            border-radius: 8px;
            padding: 1.25rem;
            box-shadow: var(--app-shadow);
            margin-bottom: 0.75rem;
        }}

        .login-panel h1 {{
            margin: 0.55rem 0 0.25rem 0;
            font-size: 1.85rem;
        }}

        .login-panel p {{
            color: var(--app-muted);
            margin: 0;
            line-height: 1.55;
        }}

        .brand-mark,
        .sidebar-logo {{
            width: 2.55rem;
            height: 2.55rem;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            border-radius: 8px;
            background: linear-gradient(135deg, #22d3ee, #34d399);
            color: #03111f;
            font-weight: 900;
            box-shadow: 0 12px 32px rgba(34, 211, 238, 0.22);
        }}

        .sidebar-brand {{
            display: flex;
            align-items: center;
            gap: 0.8rem;
            padding: 0.35rem 0 0.9rem 0;
        }}

        .sidebar-brand strong {{
            display: block;
            font-size: 1rem;
        }}

        .sidebar-brand span {{
            color: #94a3b8;
            display: block;
            font-size: 0.78rem;
            margin-top: 0.15rem;
        }}

        div[data-testid="stSidebar"] a {{
            border-radius: 8px;
            padding: 0.35rem 0.45rem;
        }}

        div[role="radiogroup"] label {{
            padding: 0.35rem 0.2rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def page_header(title: str, subtitle: str) -> None:
    """Render a consistent page title."""

    st.markdown(
        f"""
        <div class="page-title">
            <div>
                <h1>{html.escape(title)}</h1>
                <div class="subtitle">{html.escape(subtitle)}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def metric_card(label: str, value: str | int | float, help_text: str = "") -> None:
    """Render a responsive KPI card."""

    st.markdown(
        f"""
        <div class="metric-card">
            <div class="metric-label">{html.escape(str(label))}</div>
            <div class="metric-value">{html.escape(str(value))}</div>
            <div class="metric-help">{html.escape(str(help_text))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def badge(label: str, value: str) -> str:
    """Return a small badge HTML fragment."""

    return f'<span class="badge"><span>{html.escape(label)}</span><strong>{html.escape(value)}</strong></span>'


def card_markdown(markdown: str) -> None:
    """Render arbitrary markdown inside a glass card."""

    st.markdown(f'<div class="glass-card">{markdown}</div>', unsafe_allow_html=True)
