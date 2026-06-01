"""Shared Streamlit page bootstrap for native page routes."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Callable

import streamlit as st

from utils import database
from utils.auth import authenticate_user
from utils.dataset_generator import ensure_dataset
from utils.prediction import ensure_models, models_are_available
from utils.ui import apply_global_styles


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = PROJECT_ROOT / "data" / "tickets.csv"
PAGE_AUTORUN_ENV = "SMART_TICKET_SUPPRESS_PAGE_AUTORUN"


def should_auto_run_page() -> bool:
    """Return True when a Streamlit page file should render itself."""

    return os.environ.get(PAGE_AUTORUN_ENV) != "1"


def bootstrap_runtime():
    """Initialize theme, dataset, database connection, and model artifacts."""

    if "theme" not in st.session_state:
        st.session_state.theme = "dark"

    apply_global_styles(st.session_state.theme)
    PROJECT_ROOT.joinpath("data").mkdir(exist_ok=True)
    PROJECT_ROOT.joinpath("database").mkdir(exist_ok=True)
    PROJECT_ROOT.joinpath("models").mkdir(exist_ok=True)

    dataframe = ensure_dataset(DATASET_PATH, records=660)
    if "db_conn" not in st.session_state:
        st.session_state.db_conn = database.init_db(seed_dataset=True)

    if not models_are_available():
        with st.spinner("Preparing ticket intelligence models..."):
            ensure_models(dataframe)

    return st.session_state.db_conn


def render_login(conn) -> None:
    """Render a polished login form for app and native page routes."""

    st.markdown('<div class="login-spacer"></div>', unsafe_allow_html=True)
    st.markdown('<div class="login-wrap">', unsafe_allow_html=True)
    left, middle, right = st.columns([1.25, 1, 1.25])
    with middle:
        st.markdown(
            """
            <div class="login-panel">
                <div class="brand-mark">ST</div>
                <h1>Smart Ticket AI</h1>
                <p>Sign in to classify, route, analyze, and manage enterprise IT tickets.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.form("login_form", clear_on_submit=False):
            username = st.text_input("Username", value="admin")
            password = st.text_input("Password", type="password", value="admin123")
            submitted = st.form_submit_button("Sign In", use_container_width=True)
            if submitted:
                user = authenticate_user(conn, username, password)
                if user is None:
                    st.error("Invalid username or password.")
                else:
                    st.session_state.authenticated = True
                    st.session_state.user = user
                    st.success("Signed in successfully.")
                    st.rerun()
        st.caption("Default admin credentials: admin / admin123")
    st.markdown("</div>", unsafe_allow_html=True)


def render_route_sidebar(active_page: str) -> None:
    """Render consistent navigation when Streamlit opens a file under pages/."""

    user = st.session_state.user
    st.sidebar.markdown(
        """
        <div class="sidebar-brand">
            <div class="sidebar-logo">ST</div>
            <div>
                <strong>Smart Ticket AI</strong>
                <span>Operations Console</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.sidebar.caption(f"Signed in as {user.username} ({user.role})")
    st.sidebar.divider()

    st.sidebar.page_link("pages/dashboard.py", label="Home Dashboard")
    st.sidebar.page_link("pages/create_ticket.py", label="Create Ticket")
    st.sidebar.page_link("pages/ticket_history.py", label="Ticket History")
    st.sidebar.page_link("pages/analytics.py", label="Analytics")
    if user.role == "admin":
        st.sidebar.page_link("pages/model_training.py", label="Model Training")
        st.sidebar.page_link("pages/settings.py", label="Settings")

    st.sidebar.divider()
    st.sidebar.caption(f"Current page: {active_page}")
    if st.sidebar.button("Logout", use_container_width=True):
        for key in ["authenticated", "user", "assistant_answer"]:
            st.session_state.pop(key, None)
        st.rerun()


def run_protected_page(render_fn: Callable, page_title: str) -> None:
    """Run a Streamlit page file as a first-class authenticated route."""

    try:
        st.set_page_config(
            page_title=f"{page_title} | Smart Ticket AI",
            page_icon="ST",
            layout="wide",
            initial_sidebar_state="expanded",
        )
    except Exception:
        pass

    conn = bootstrap_runtime()
    if not st.session_state.get("authenticated"):
        render_login(conn)
        return

    render_route_sidebar(page_title)
    render_fn(conn)
