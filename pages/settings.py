"""Admin settings page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils import database
from utils.dataset_generator import ensure_dataset, validate_ticket_dataset
from utils.prediction import train_models
from utils.ui import page_header


def render(conn) -> None:
    """Render settings and maintenance operations."""

    if st.session_state.user.role != "admin":
        st.error("Settings are restricted to administrators.")
        return

    page_header(
        "Settings",
        "Manage theme, database maintenance, dataset import, and exports.",
    )

    st.subheader("Appearance")
    theme = st.radio("Theme", ["dark", "light"], horizontal=True, index=0 if st.session_state.theme == "dark" else 1)
    if theme != st.session_state.theme:
        st.session_state.theme = theme
        st.rerun()

    st.subheader("Database")
    metrics = database.get_dashboard_metrics(conn)
    st.write(f"Current database contains **{metrics['total']}** tickets.")

    export_cols = st.columns([0.8, 0.8, 2])
    with export_cols[0]:
        st.download_button(
            "Export SQLite DB",
            data=database.export_database_bytes(),
            file_name="tickets.db",
            mime="application/octet-stream",
            use_container_width=True,
        )
    with export_cols[1]:
        ticket_csv = database.get_all_tickets(conn).to_csv(index=False).encode("utf-8")
        st.download_button(
            "Export Tickets CSV",
            data=ticket_csv,
            file_name="tickets_export.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with st.expander("Import Dataset Into Database", expanded=False):
        uploaded = st.file_uploader("Upload ticket CSV", type=["csv"], key="settings_dataset_upload")
        replace = st.toggle("Replace existing tickets", value=False)
        if uploaded is not None:
            dataframe = pd.read_csv(uploaded)
            errors = validate_ticket_dataset(dataframe)
            if errors:
                for error in errors:
                    st.error(error)
            elif st.button("Import Dataset", use_container_width=True):
                if replace:
                    inserted = database.replace_tickets_from_dataframe(conn, dataframe)
                else:
                    inserted = database.bulk_insert_tickets(conn, dataframe)
                st.success(f"Imported {inserted} tickets.")
                st.rerun()

    with st.expander("Reset Database", expanded=False):
        st.warning("This recreates schema, users, reference data, and synthetic tickets.")
        st.caption("Model accuracy is stored separately in the models folder. Enable retraining below if you want the Model Training page to refresh too.")
        confirm = st.text_input("Type RESET to confirm")
        reseed = st.toggle("Seed generated tickets after reset", value=True)
        retrain_models = st.toggle("Retrain model artifacts after reset", value=True)
        if st.button("Reset Database", type="primary", disabled=confirm != "RESET"):
            dataframe = ensure_dataset()
            new_conn = database.reset_database(seed=False)
            if reseed:
                database.bulk_insert_tickets(new_conn, dataframe)
            st.session_state.db_conn = new_conn
            st.session_state.pop("latest_training_metrics", None)
            if retrain_models:
                st.session_state.latest_training_metrics = train_models(dataframe)
            st.success("Database reset completed.")
            st.rerun()


from utils.page_bootstrap import run_protected_page, should_auto_run_page

if should_auto_run_page():
    run_protected_page(render, "Settings")
