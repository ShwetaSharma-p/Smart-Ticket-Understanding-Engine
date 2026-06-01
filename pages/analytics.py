"""Advanced analytics page."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from utils import charts, database
from utils.ui import metric_card, page_header


def render(conn) -> None:
    """Render detailed operational analytics."""

    page_header(
        "Analytics",
        "Trends, workload, severity, sentiment, and resolution intelligence for IT operations.",
    )

    dataframe = database.get_all_tickets(conn)
    if dataframe.empty:
        st.info("No tickets available for analytics yet.")
        return

    total = len(dataframe)
    resolved = int((dataframe["status"] == "Resolved").sum())
    high = int((dataframe["priority"] == "High").sum())
    negative = int((dataframe["sentiment"] == "Negative").sum())
    resolution_rate = f"{resolved / total:.1%}" if total else "0.0%"

    cols = st.columns(4)
    with cols[0]:
        metric_card("Resolution Rate", resolution_rate, "Resolved / total")
    with cols[1]:
        metric_card("High Priority", high, "Critical workload")
    with cols[2]:
        metric_card("Negative Sentiment", negative, "Communication risk")
    with cols[3]:
        metric_card("Active Departments", dataframe["department"].nunique(), "Teams receiving work")

    left, right = st.columns([1.1, 0.9])
    with left:
        st.plotly_chart(charts.ticket_growth(dataframe), use_container_width=True)
    with right:
        st.plotly_chart(charts.high_priority_trend(dataframe), use_container_width=True)

    left, right = st.columns(2)
    with left:
        st.plotly_chart(charts.department_bar(dataframe, title="Department Workload"), use_container_width=True)
    with right:
        st.plotly_chart(charts.sentiment_trend(dataframe), use_container_width=True)

    left, right = st.columns([1.15, 0.85])
    with left:
        st.plotly_chart(charts.severity_heatmap(dataframe), use_container_width=True)
    with right:
        st.plotly_chart(charts.resolution_statistics(dataframe), use_container_width=True)

    st.subheader("Most Common Issues")
    common = dataframe.groupby(["incident_type", "priority", "department"]).size().reset_index(name="tickets")
    common = common.sort_values("tickets", ascending=False).head(15)
    st.dataframe(common, use_container_width=True, hide_index=True)

    st.subheader("Resolution Detail")
    working = dataframe.copy()
    working["created_at"] = pd.to_datetime(working["created_at"], errors="coerce")
    working["sla_due_at"] = pd.to_datetime(working["sla_due_at"], errors="coerce")
    working["sla_hours"] = (working["sla_due_at"] - working["created_at"]).dt.total_seconds().div(3600)
    resolution = (
        working.groupby(["priority", "status"])
        .agg(tickets=("ticket_id", "count"), avg_sla_hours=("sla_hours", "mean"))
        .reset_index()
        .sort_values(["priority", "status"])
    )
    st.dataframe(resolution, use_container_width=True, hide_index=True)


from utils.page_bootstrap import run_protected_page, should_auto_run_page

if should_auto_run_page():
    run_protected_page(render, "Analytics")
