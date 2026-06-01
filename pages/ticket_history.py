"""Searchable ticket history with filters, pagination, and exports."""

from __future__ import annotations

from io import BytesIO

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import streamlit as st

from utils import database
from utils.ui import page_header


def _ticket_pdf_bytes(dataframe) -> bytes:
    """Generate a compact PDF export from the filtered ticket table."""

    buffer = BytesIO()
    with PdfPages(buffer) as pdf:
        for start in range(0, max(len(dataframe), 1), 18):
            chunk = dataframe.iloc[start : start + 18]
            fig = plt.figure(figsize=(11, 8.5))
            fig.patch.set_facecolor("white")
            fig.text(0.05, 0.95, "Smart Ticket AI - Ticket Export", fontsize=16, weight="bold")
            if chunk.empty:
                fig.text(0.05, 0.86, "No tickets matched the current filters.", fontsize=11)
            else:
                y = 0.88
                for _, row in chunk.iterrows():
                    line = (
                        f"{row['ticket_id']} | {row['priority']} | {row['incident_type']} | "
                        f"{row['department']} | {row['status']}"
                    )
                    fig.text(0.05, y, line[:140], fontsize=9, weight="bold")
                    fig.text(0.05, y - 0.026, str(row["ticket_title"])[:150], fontsize=8)
                    y -= 0.047
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)
    buffer.seek(0)
    return buffer.read()


def render(conn) -> None:
    """Render searchable ticket history."""

    page_header(
        "Ticket History",
        "Search, filter, sort, update, and export every stored ticket.",
    )

    filter_cols = st.columns([1.2, 0.9, 0.9, 0.9, 0.9])
    with filter_cols[0]:
        search = st.text_input("Search", placeholder="Ticket id, title, or description")
    with filter_cols[1]:
        priority = st.selectbox("Priority", ["All"] + database.get_reference_options(conn, "priorities"))
    with filter_cols[2]:
        incident_type = st.selectbox("Incident Type", ["All"] + database.get_reference_options(conn, "incident_types"))
    with filter_cols[3]:
        department = st.selectbox("Department", ["All"] + database.get_reference_options(conn, "departments"))
    with filter_cols[4]:
        sentiment = st.selectbox("Sentiment", ["All"] + database.get_reference_options(conn, "sentiments"))

    sort_cols = st.columns([0.9, 0.7, 0.7, 0.7])
    with sort_cols[0]:
        status = st.selectbox("Status", ["All"] + database.get_reference_options(conn, "statuses"))
    with sort_cols[1]:
        sort_by = st.selectbox("Sort By", ["created_at", "priority", "incident_type", "department", "sentiment", "status", "ticket_id"])
    with sort_cols[2]:
        ascending = st.toggle("Ascending", value=False)
    with sort_cols[3]:
        page_size = st.selectbox("Rows", [10, 25, 50, 100], index=1)

    all_filtered, total = database.fetch_tickets(
        conn,
        search=search,
        priority=priority,
        incident_type=incident_type,
        department=department,
        sentiment=sentiment,
        status=status,
        sort_by=sort_by,
        ascending=ascending,
        limit=10_000,
        offset=0,
    )
    total_pages = max(1, (total + page_size - 1) // page_size)
    page_number = st.number_input("Page", min_value=1, max_value=total_pages, value=1, step=1)
    offset = (page_number - 1) * page_size

    dataframe, _ = database.fetch_tickets(
        conn,
        search=search,
        priority=priority,
        incident_type=incident_type,
        department=department,
        sentiment=sentiment,
        status=status,
        sort_by=sort_by,
        ascending=ascending,
        limit=page_size,
        offset=offset,
    )

    st.caption(f"Showing {len(dataframe)} of {total} matching tickets.")
    display_columns = [
        "ticket_id",
        "ticket_title",
        "incident_type",
        "priority",
        "department",
        "sentiment",
        "status",
        "created_at",
        "sla_due_at",
    ]
    st.dataframe(dataframe[display_columns], use_container_width=True, hide_index=True)

    export_cols = st.columns([0.75, 0.75, 2])
    with export_cols[0]:
        st.download_button(
            "Export CSV",
            data=all_filtered.to_csv(index=False).encode("utf-8"),
            file_name="filtered_tickets.csv",
            mime="text/csv",
            use_container_width=True,
        )
    with export_cols[1]:
        st.download_button(
            "Export PDF",
            data=_ticket_pdf_bytes(all_filtered),
            file_name="filtered_tickets.pdf",
            mime="application/pdf",
            use_container_width=True,
        )

    st.subheader("Update Ticket Status")
    update_cols = st.columns([1, 1, 0.8])
    ticket_options = all_filtered["ticket_id"].tolist()
    with update_cols[0]:
        selected_ticket = st.selectbox("Ticket", ticket_options, disabled=not ticket_options)
    with update_cols[1]:
        new_status = st.selectbox("New Status", database.get_reference_options(conn, "statuses"))
    with update_cols[2]:
        st.write("")
        st.write("")
        if st.button("Update Status", use_container_width=True, disabled=not ticket_options):
            database.update_ticket_status(conn, selected_ticket, new_status)
            st.success(f"{selected_ticket} updated to {new_status}.")
            st.rerun()


from utils.page_bootstrap import run_protected_page, should_auto_run_page

if should_auto_run_page():
    run_protected_page(render, "Ticket History")
