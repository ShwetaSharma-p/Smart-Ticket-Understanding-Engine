"""Create ticket page with real-time AI predictions."""

from __future__ import annotations

import json

import pandas as pd
import streamlit as st

from utils import database
from utils.prompt_classifier import PromptClassification, classify_ticket_with_prompt
from utils.prediction import predict_ticket
from utils.ui import badge, page_header


def _confidence_bar(label: str, value: float) -> None:
    value = max(0.0, min(1.0, float(value or 0)))
    st.caption(f"{label}: {value:.1%}")
    st.progress(value)


def _normalise_batch_columns(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with supported upload column aliases normalized."""

    aliases = {
        "title": "ticket_title",
        "subject": "ticket_title",
        "description": "ticket_text",
        "text": "ticket_text",
        "issue": "ticket_text",
    }
    renamed = dataframe.rename(columns={column: aliases.get(column.strip().lower(), column) for column in dataframe.columns})
    return renamed


def _classify_ticket(title: str, description: str, engine: str) -> tuple[object, dict | None]:
    """Classify a ticket with the selected engine."""

    if engine == "Free JSON prompt classifier":
        prompt_result: PromptClassification = classify_ticket_with_prompt(title, description)
        return prompt_result.prediction, prompt_result.json_response
    return predict_ticket(title, description), None


def _predict_batch(dataframe: pd.DataFrame, engine: str) -> pd.DataFrame:
    """Predict categories for every row in an uploaded ticket CSV."""

    rows = []
    total = len(dataframe)
    progress = st.progress(0)
    for position, (_, row) in enumerate(dataframe.iterrows(), start=1):
        title = str(row.get("ticket_title", "") or "")
        description = str(row.get("ticket_text", "") or "")
        prediction, json_response = _classify_ticket(title, description, engine)
        rows.append(
            {
                **row.to_dict(),
                "classification_engine": engine,
                "predicted_incident_type": prediction.incident_type,
                "predicted_priority": prediction.priority,
                "predicted_department": prediction.department,
                "predicted_sentiment": prediction.sentiment,
                "recommended_action": prediction.recommended_action,
                "summary": prediction.summary,
                "sla_due_at": prediction.sla_due_at,
                "confidence_incident": round(prediction.confidence_incident, 4),
                "confidence_priority": round(prediction.confidence_priority, 4),
                "confidence_department": round(prediction.confidence_department, 4),
                "json_output": json.dumps(json_response) if json_response is not None else "",
            }
        )
        progress.progress(position / total)
    progress.empty()
    return pd.DataFrame(rows)


def render(conn) -> None:
    """Render the ticket intake and prediction workflow."""

    page_header(
        "Create Ticket",
        "Enter a natural language IT issue and let the ML pipeline route it automatically.",
    )

    engine = st.radio(
        "Classification engine",
        ["Free JSON prompt classifier", "Trained ML models"],
        horizontal=True,
        help="The free JSON prompt classifier demonstrates the strict prompt-to-JSON workflow without a paid API.",
    )

    left, right = st.columns([1.1, 0.9])
    with left:
        with st.form("create_ticket_form", clear_on_submit=False):
            title = st.text_input("Ticket title", placeholder="VPN disconnects after MFA approval")
            description = st.text_area(
                "Ticket description",
                height=210,
                placeholder="Describe the impacted users, service, business impact, and any error messages.",
            )
            submitted = st.form_submit_button("Predict and Create Ticket", use_container_width=True)

        if submitted:
            if not title.strip() or not description.strip():
                st.error("Ticket title and description are required.")
            else:
                with st.spinner("Classifying incident, priority, department, sentiment, and next action..."):
                    progress = st.progress(0)
                    progress.progress(20)
                    prediction, json_response = _classify_ticket(title, description, engine)
                    progress.progress(70)
                    ticket_id = database.insert_ticket(
                        conn,
                        {
                            "ticket_title": title,
                            "ticket_text": description,
                            "incident_type": prediction.incident_type,
                            "priority": prediction.priority,
                            "department": prediction.department,
                            "sentiment": prediction.sentiment,
                            "recommended_action": prediction.recommended_action,
                            "summary": prediction.summary,
                            "sla_due_at": prediction.sla_due_at,
                            "status": "Open",
                            "confidence_incident": prediction.confidence_incident,
                            "confidence_priority": prediction.confidence_priority,
                            "confidence_department": prediction.confidence_department,
                            "created_by": st.session_state.user.user_id,
                        },
                    )
                    progress.progress(100)

                st.session_state.last_created_ticket = {
                    "ticket_id": ticket_id,
                    "prediction": prediction,
                    "json_response": json_response,
                    "engine": engine,
                    "title": title,
                    "description": description,
                }
                st.success(f"Ticket {ticket_id} created and routed to {prediction.department}.")
                st.info(f"Email notification simulation: {prediction.department} has been notified for ticket {ticket_id}.")

    with right:
        st.markdown(
            """
            <div class="glass-card">
                <h3 style="margin-top:0;">Intake Quality Tips</h3>
                <p class="small-note">Include affected service, error messages, impact, urgency, user group, and any workaround. Better context improves routing confidence.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        last = st.session_state.get("last_created_ticket")
        if last:
            prediction = last["prediction"]
            st.subheader("Latest Prediction")
            st.markdown(
                '<div class="badge-row">'
                + badge("Incident", prediction.incident_type)
                + badge("Priority", prediction.priority)
                + badge("Department", prediction.department)
                + badge("Sentiment", prediction.sentiment)
                + "</div>",
                unsafe_allow_html=True,
            )
            _confidence_bar("Incident confidence", prediction.confidence_incident)
            _confidence_bar("Priority confidence", prediction.confidence_priority)
            _confidence_bar("Department confidence", prediction.confidence_department)
            if last.get("json_response"):
                st.markdown("#### Strict JSON Output")
                st.json(last["json_response"])
            st.markdown("#### Auto Summary")
            st.write(prediction.summary)
            st.markdown("#### Recommended Action")
            st.write(prediction.recommended_action)
            if prediction.priority == "High":
                st.warning(f"SLA breach warning enabled. Due by {prediction.sla_due_at}.")
            else:
                st.info(f"SLA due by {prediction.sla_due_at}.")
        else:
            st.markdown(
                """
                <div class="glass-card">
                    <h3 style="margin-top:0;">Prediction Output</h3>
                    <p class="small-note">Predicted category, priority, department, sentiment, SLA, and action plan appear here after submission.</p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.subheader("Batch CSV Prediction")
    st.caption("Upload a CSV with ticket_title and ticket_text columns. Aliases like title/description also work.")
    uploaded = st.file_uploader("Upload tickets CSV", type=["csv"], key="batch_prediction_upload")
    if uploaded is not None:
        dataframe = _normalise_batch_columns(pd.read_csv(uploaded))
        required = {"ticket_title", "ticket_text"}
        missing = sorted(required.difference(dataframe.columns))
        if missing:
            st.error(f"Missing columns: {', '.join(missing)}")
        elif dataframe.empty:
            st.error("The uploaded CSV does not contain any tickets.")
        else:
            st.dataframe(dataframe.head(15), use_container_width=True, hide_index=True)
            if st.button("Predict Uploaded Tickets", use_container_width=True):
                with st.spinner("Classifying uploaded tickets..."):
                    predictions = _predict_batch(dataframe, engine)
                st.success(f"Predicted {len(predictions)} tickets.")
                st.dataframe(predictions, use_container_width=True, hide_index=True)
                st.download_button(
                    "Download Prediction Report CSV",
                    data=predictions.to_csv(index=False).encode("utf-8"),
                    file_name="ticket_prediction_report.csv",
                    mime="text/csv",
                    use_container_width=True,
                )


from utils.page_bootstrap import run_protected_page, should_auto_run_page

if should_auto_run_page():
    run_protected_page(render, "Create Ticket")
