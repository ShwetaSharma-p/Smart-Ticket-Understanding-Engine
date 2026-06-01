"""Streamlit router for the AI-Powered Smart Ticketing System."""

from __future__ import annotations

import streamlit as st


st.set_page_config(
    page_title="Smart Ticket AI",
    page_icon="ST",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    """Run the explicit Streamlit page router."""

    pages = [
        st.Page("pages/dashboard.py", title="Home Dashboard", url_path="dashboard", default=True),
        st.Page("pages/create_ticket.py", title="Create Ticket", url_path="create_ticket"),
        st.Page("pages/createtickets.py", title="Create Tickets", url_path="createtickets"),
        st.Page("pages/ticket_history.py", title="Ticket History", url_path="ticket_history"),
        st.Page("pages/analytics.py", title="Analytics", url_path="analytics"),
        st.Page("pages/model_training.py", title="Model Training", url_path="model_training"),
        st.Page("pages/modeltraining.py", title="Model Training", url_path="modeltraining"),
        st.Page("pages/modeltraing.py", title="Model Training", url_path="modeltraing"),
        st.Page("pages/settings.py", title="Settings", url_path="settings"),
    ]
    st.navigation(pages, position="hidden").run()


if __name__ == "__main__":
    main()

