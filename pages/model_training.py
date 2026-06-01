"""Admin model training and evaluation page."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from utils import charts
from utils.dataset_generator import ensure_dataset, validate_ticket_dataset
from utils.prediction import load_metrics, train_models
from utils.ui import metric_card, page_header


def _display_target_metrics(target: str, details: dict) -> None:
    labels = details.get("labels", [])
    matrix = details.get("confusion_matrix", [])
    st.markdown(f"#### {target.replace('_', ' ').title()}")
    st.write(f"Best model: **{details.get('best_model', 'Unknown')}**")
    st.write(f"Accuracy: **{details.get('accuracy', 0):.2%}**")

    if labels and matrix:
        fig = px.imshow(
            matrix,
            x=labels,
            y=labels,
            text_auto=True,
            labels=dict(x="Predicted", y="Actual", color="Tickets"),
            title=f"{target.replace('_', ' ').title()} Confusion Matrix",
            color_continuous_scale="Teal",
        )
        fig.update_layout(template="plotly_dark", height=360, paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)

    report = details.get("classification_report", {})
    rows = []
    for label, values in report.items():
        if isinstance(values, dict):
            rows.append({"label": label, **values})
    if rows:
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


def _candidate_score_rows(metrics: dict) -> list[dict]:
    """Return long-form candidate model scores for every prediction target."""

    rows = []
    for target, details in metrics.get("targets", {}).items():
        best_model = details.get("best_model", "")
        for model_name, score in details.get("candidate_scores", {}).items():
            rows.append(
                {
                    "Prediction Target": target.replace("_", " ").title(),
                    "Candidate Model": model_name,
                    "Accuracy": float(score),
                    "Selected": "Yes" if model_name == best_model else "No",
                }
            )
    return rows


def render(conn) -> None:
    """Render admin-only model training tools."""

    if st.session_state.user.role != "admin":
        st.error("Model training is restricted to administrators.")
        return

    page_header(
        "Model Training",
        "Retrain classifiers, upload datasets, and inspect evaluation metrics.",
    )

    metrics = st.session_state.get("latest_training_metrics") or load_metrics()
    if metrics:
        target_items = list(metrics.get("targets", {}).items())
        accuracies = [details.get("accuracy", 0) for _, details in target_items]
        average_accuracy = sum(accuracies) / len(accuracies) if accuracies else 0
        cols = st.columns(4)
        with cols[0]:
            metric_card("Average Accuracy", f"{average_accuracy:.2%}", "Across active classifiers")
        with cols[1]:
            metric_card("Training Records", metrics.get("records", 0), "Rows used in latest run")
        with cols[2]:
            metric_card("Targets", len(target_items), "Incident, priority, department")
        with cols[3]:
            metric_card("Last Trained", metrics.get("trained_at", "N/A")[:10], "Saved in models/")

        st.subheader("Current Model Accuracy")
        summary_rows = [
            {
                "Prediction Target": target.replace("_", " ").title(),
                "Best Model": details.get("best_model", "Unknown"),
                "Accuracy": f"{details.get('accuracy', 0):.2%}",
            }
            for target, details in target_items
        ]
        st.dataframe(summary_rows, use_container_width=True, hide_index=True)

        candidate_rows = _candidate_score_rows(metrics)
        if candidate_rows:
            st.subheader("Candidate Model Comparison")
            candidate_frame = pd.DataFrame(candidate_rows)
            display_frame = candidate_frame.copy()
            display_frame["Accuracy"] = display_frame["Accuracy"].map(lambda value: f"{value:.2%}")
            st.dataframe(display_frame, use_container_width=True, hide_index=True)

            fig = px.bar(
                candidate_frame,
                x="Prediction Target",
                y="Accuracy",
                color="Candidate Model",
                barmode="group",
                text=candidate_frame["Accuracy"].map(lambda value: f"{value:.1%}"),
                title="Accuracy of Every Trained Candidate Model",
            )
            fig.update_yaxes(tickformat=".0%", range=[0, 1.05])
            fig.update_layout(template="plotly_dark", height=390, paper_bgcolor="rgba(0,0,0,0)")
            st.plotly_chart(fig, use_container_width=True)

    st.subheader("Retrain Models")
    left, right = st.columns([0.72, 0.28])
    with left:
        source = st.radio(
            "Training dataset",
            ["Use generated dataset", "Upload CSV"],
            horizontal=True,
        )
    with right:
        st.markdown(
            """
            <div class="glass-card">
                <strong>Where is accuracy?</strong>
                <p class="small-note">Accuracy appears above, in the chart below, and in the Dashboard Model Health section.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    dataframe = None
    if source == "Use generated dataset":
        dataframe = ensure_dataset()
        st.success(f"Loaded generated dataset with {len(dataframe)} records.")
    else:
        uploaded = st.file_uploader("Upload training CSV", type=["csv"])
        if uploaded is not None:
            dataframe = pd.read_csv(uploaded)
            errors = validate_ticket_dataset(dataframe)
            if errors:
                for error in errors:
                    st.error(error)
                dataframe = None
            else:
                st.success(f"Uploaded dataset accepted with {len(dataframe)} records.")

    if dataframe is not None:
        with st.expander("Dataset Preview", expanded=False):
            st.dataframe(dataframe.head(25), use_container_width=True, hide_index=True)

    train_disabled = dataframe is None
    if st.button("Retrain Models", use_container_width=True, disabled=train_disabled):
        with st.spinner("Training Logistic Regression, Random Forest, and Naive Bayes candidates..."):
            metrics = train_models(dataframe)
        st.success("Models retrained and saved to the models directory.")
        st.session_state.latest_training_metrics = metrics

    metrics = st.session_state.get("latest_training_metrics") or load_metrics()
    if metrics:
        st.subheader("Evaluation Summary")
        st.plotly_chart(charts.model_accuracy_bar(metrics), use_container_width=True)
        for target, details in metrics.get("targets", {}).items():
            _display_target_metrics(target, details)
    else:
        st.info("No model metrics available yet. Train models to generate evaluation artifacts.")


from utils.page_bootstrap import run_protected_page, should_auto_run_page

if should_auto_run_page():
    run_protected_page(render, "Model Training")
