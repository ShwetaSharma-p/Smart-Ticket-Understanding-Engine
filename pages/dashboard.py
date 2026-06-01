"""Home dashboard page."""

from __future__ import annotations

import streamlit as st

from utils import charts, database
from utils.prediction import load_metrics
from utils.ui import metric_card, page_header


def _model_accuracy_rows() -> tuple[str, list[dict]]:
    """Return formatted average accuracy plus target-level rows."""

    metrics = load_metrics() or {}
    rows = []
    for target, details in metrics.get("targets", {}).items():
        rows.append(
            {
                "Prediction Target": target.replace("_", " ").title(),
                "Best Model": details.get("best_model", "Unknown"),
                "Accuracy": f"{details.get('accuracy', 0):.2%}",
            }
        )
    if not rows:
        return "N/A", rows
    values = [float(metrics["targets"][target].get("accuracy", 0)) for target in metrics.get("targets", {})]
    return f"{sum(values) / len(values):.2%}", rows


def render(conn) -> None:
    """Render the executive operations dashboard."""

    page_header(
        "Home Dashboard",
        "Live operational view of ticket volume, workload, sentiment, and recent activity.",
    )

    dataframe = database.get_all_tickets(conn)
    metrics = database.get_dashboard_metrics(conn)
    model_accuracy, model_rows = _model_accuracy_rows()

    kpi_cols = st.columns(3)
    with kpi_cols[0]:
        metric_card("Total Tickets", metrics["total"], "All tickets in SQLite")
    with kpi_cols[1]:
        metric_card("High Priority", metrics["high_priority"], "Requires fast response")
    with kpi_cols[2]:
        metric_card("SLA Risk", metrics["sla_risk"], "Unresolved past SLA due date")

    kpi_cols = st.columns(3)
    with kpi_cols[0]:
        metric_card("Open Tickets", metrics["open"], "Awaiting triage or work")
    with kpi_cols[1]:
        metric_card("Resolved", metrics["resolved"], "Closed workload")
    with kpi_cols[2]:
        metric_card("Model Accuracy", model_accuracy, "Average of active classifiers")

    st.write("")
    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.plotly_chart(charts.status_pie(dataframe), use_container_width=True)
    with chart_right:
        st.plotly_chart(charts.sentiment_pie(dataframe), use_container_width=True)

    chart_left, chart_right = st.columns(2)
    with chart_left:
        st.plotly_chart(charts.department_bar(dataframe), use_container_width=True)
    with chart_right:
        st.plotly_chart(charts.incident_bar(dataframe), use_container_width=True)

    chart_left, chart_right = st.columns([1.15, 0.85])
    with chart_left:
        st.plotly_chart(charts.ticket_growth(dataframe), use_container_width=True)
    with chart_right:
        st.plotly_chart(charts.priority_bar(dataframe), use_container_width=True)

    if model_rows:
        st.subheader("Model Health")
        st.dataframe(model_rows, use_container_width=True, hide_index=True)

    st.subheader("Recent Tickets")
    recent = database.get_recent_tickets(conn, limit=10)
    display_columns = [
        "ticket_id",
        "ticket_title",
        "incident_type",
        "priority",
        "department",
        "sentiment",
        "status",
        "created_at",
    ]
    st.dataframe(
        recent[display_columns],
        use_container_width=True,
        hide_index=True,
        column_config={
            "ticket_id": "Ticket ID",
            "ticket_title": "Title",
            "incident_type": "Incident",
            "created_at": "Created",
        },
    )


from utils.page_bootstrap import run_protected_page, should_auto_run_page

if should_auto_run_page():
    run_protected_page(render, "Home Dashboard")
