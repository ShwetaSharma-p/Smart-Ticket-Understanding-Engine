"""Plotly chart builders for the dashboard and analytics pages."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


COLORWAY = ["#22d3ee", "#f97316", "#a78bfa", "#34d399", "#f43f5e", "#facc15", "#60a5fa"]
STATUS_COLORS = {"Open": "#f97316", "In Progress": "#22d3ee", "Resolved": "#34d399"}
PRIORITY_COLORS = {"High": "#f43f5e", "Medium": "#facc15", "Low": "#34d399"}
SENTIMENT_COLORS = {"Positive": "#34d399", "Neutral": "#60a5fa", "Negative": "#f43f5e"}


def _empty_figure(title: str = "No data available") -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=title, x=0.5, y=0.5, showarrow=False, font={"size": 16})
    fig.update_layout(height=320, template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)")
    return fig


def style_figure(fig: go.Figure, height: int = 340) -> go.Figure:
    """Apply app-wide chart styling."""

    fig.update_layout(
        template="plotly_dark",
        colorway=COLORWAY,
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(8, 20, 34, 0.65)",
        margin=dict(l=24, r=24, t=54, b=34),
        font=dict(family="Inter, Segoe UI, sans-serif", color="#e5f7ff"),
        legend=dict(orientation="h", yanchor="bottom", y=-0.22, xanchor="center", x=0.5),
    )
    fig.update_xaxes(gridcolor="rgba(148, 163, 184, 0.18)", zerolinecolor="rgba(148, 163, 184, 0.18)")
    fig.update_yaxes(gridcolor="rgba(148, 163, 184, 0.18)", zerolinecolor="rgba(148, 163, 184, 0.18)")
    return fig


def status_pie(dataframe: pd.DataFrame) -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    counts = dataframe["status"].value_counts().reset_index()
    counts.columns = ["status", "tickets"]
    fig = px.pie(counts, names="status", values="tickets", title="Open vs Resolved", hole=0.48, color="status", color_discrete_map=STATUS_COLORS)
    return style_figure(fig)


def sentiment_pie(dataframe: pd.DataFrame) -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    counts = dataframe["sentiment"].value_counts().reset_index()
    counts.columns = ["sentiment", "tickets"]
    fig = px.pie(
        counts,
        names="sentiment",
        values="tickets",
        title="Sentiment Distribution",
        hole=0.45,
        color="sentiment",
        color_discrete_map=SENTIMENT_COLORS,
    )
    return style_figure(fig)


def department_bar(dataframe: pd.DataFrame, title: str = "Department Workload") -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    counts = dataframe["department"].value_counts().head(12).sort_values().reset_index()
    counts.columns = ["department", "tickets"]
    fig = px.bar(counts, x="tickets", y="department", orientation="h", title=title, text="tickets")
    return style_figure(fig, height=390)


def incident_bar(dataframe: pd.DataFrame, title: str = "Incident Category Statistics") -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    counts = dataframe["incident_type"].value_counts().reset_index()
    counts.columns = ["incident_type", "tickets"]
    fig = px.bar(counts, x="incident_type", y="tickets", title=title, color="tickets", color_continuous_scale="Tealrose")
    fig.update_layout(coloraxis_showscale=False)
    return style_figure(fig, height=390)


def priority_bar(dataframe: pd.DataFrame) -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    order = ["High", "Medium", "Low"]
    counts = dataframe["priority"].value_counts().reindex(order, fill_value=0).reset_index()
    counts.columns = ["priority", "tickets"]
    fig = px.bar(counts, x="priority", y="tickets", title="Priority Mix", color="priority", color_discrete_map=PRIORITY_COLORS, text="tickets")
    return style_figure(fig)


def ticket_growth(dataframe: pd.DataFrame, freq: str = "W") -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    working = dataframe.copy()
    working["created_at"] = pd.to_datetime(working["created_at"], errors="coerce")
    working = working.dropna(subset=["created_at"])
    if working.empty:
        return _empty_figure()
    trend = working.set_index("created_at").resample(freq).size().reset_index(name="tickets")
    fig = px.area(trend, x="created_at", y="tickets", title="Ticket Growth Over Time", markers=True)
    return style_figure(fig, height=360)


def high_priority_trend(dataframe: pd.DataFrame) -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    working = dataframe.copy()
    working["created_at"] = pd.to_datetime(working["created_at"], errors="coerce")
    working = working[(working["priority"] == "High") & working["created_at"].notna()]
    if working.empty:
        return _empty_figure("No high priority tickets")
    trend = working.set_index("created_at").resample("W").size().reset_index(name="high_priority")
    fig = px.line(trend, x="created_at", y="high_priority", title="High Priority Trend", markers=True)
    fig.update_traces(line_color="#f43f5e", line_width=3)
    return style_figure(fig, height=340)


def sentiment_trend(dataframe: pd.DataFrame) -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    working = dataframe.copy()
    working["created_at"] = pd.to_datetime(working["created_at"], errors="coerce")
    working = working.dropna(subset=["created_at"])
    if working.empty:
        return _empty_figure()
    grouped = working.groupby([pd.Grouper(key="created_at", freq="W"), "sentiment"]).size().reset_index(name="tickets")
    fig = px.line(
        grouped,
        x="created_at",
        y="tickets",
        color="sentiment",
        title="Sentiment Trends",
        markers=True,
        color_discrete_map=SENTIMENT_COLORS,
    )
    return style_figure(fig, height=360)


def resolution_statistics(dataframe: pd.DataFrame) -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    counts = dataframe["status"].value_counts().reset_index()
    counts.columns = ["status", "tickets"]
    fig = px.bar(counts, x="status", y="tickets", title="Resolution Statistics", color="status", color_discrete_map=STATUS_COLORS, text="tickets")
    return style_figure(fig)


def severity_heatmap(dataframe: pd.DataFrame) -> go.Figure:
    if dataframe.empty:
        return _empty_figure()
    matrix = pd.crosstab(dataframe["department"], dataframe["priority"]).reindex(columns=["High", "Medium", "Low"], fill_value=0)
    fig = px.imshow(
        matrix,
        title="Ticket Severity Heatmap",
        color_continuous_scale="YlOrRd",
        labels=dict(x="Priority", y="Department", color="Tickets"),
        aspect="auto",
    )
    fig.update_traces(text=matrix.values, texttemplate="%{text}")
    fig.update_layout(coloraxis_colorbar=dict(title="Tickets"))
    return style_figure(fig, height=430)


def model_accuracy_bar(metrics: dict) -> go.Figure:
    if not metrics:
        return _empty_figure("No model metrics yet")
    rows = []
    for target, details in metrics.get("targets", {}).items():
        rows.append({"target": target.replace("_", " ").title(), "accuracy": details.get("accuracy", 0), "best_model": details.get("best_model", "")})
    dataframe = pd.DataFrame(rows)
    if dataframe.empty:
        return _empty_figure("No model metrics yet")
    fig = px.bar(
        dataframe,
        x="target",
        y="accuracy",
        color="best_model",
        text=dataframe["accuracy"].map(lambda value: f"{value:.1%}"),
        title="Best Model Accuracy by Target",
    )
    fig.update_yaxes(tickformat=".0%", range=[0, 1.05])
    return style_figure(fig)

