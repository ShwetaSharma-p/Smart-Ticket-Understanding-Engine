"""Optional REST API for ticket prediction and retrieval."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from utils import database
from utils.dataset_generator import ensure_dataset
from utils.prediction import ensure_models, predict_ticket


PROJECT_ROOT = Path(__file__).resolve().parent

app = FastAPI(
    title="Smart Ticket AI API",
    version="1.0.0",
    description="Prediction and ticket retrieval endpoints for the Smart Ticketing System.",
)


class TicketPredictionRequest(BaseModel):
    """Request body for real-time ticket prediction."""

    ticket_title: str = Field(..., min_length=3, max_length=180)
    ticket_text: str = Field(..., min_length=10)
    store_ticket: bool = True
    created_by: Optional[int] = None


class StatusUpdateRequest(BaseModel):
    """Request body for ticket status updates."""

    status: str


@app.on_event("startup")
def startup() -> None:
    """Initialize data, database, and model files for API use."""

    dataframe = ensure_dataset(PROJECT_ROOT / "data" / "tickets.csv")
    ensure_models(dataframe)
    conn = database.init_db(seed_dataset=True)
    conn.close()


@app.get("/health")
def health() -> dict[str, str]:
    """Return service health status."""

    return {"status": "ok"}


@app.post("/predict")
def predict(request: TicketPredictionRequest) -> dict:
    """Predict and optionally store a ticket."""

    prediction = predict_ticket(request.ticket_title, request.ticket_text)
    response = prediction.__dict__.copy()
    if request.store_ticket:
        conn = database.init_db(seed_dataset=True)
        ticket_id = database.insert_ticket(
            conn,
            {
                "ticket_title": request.ticket_title,
                "ticket_text": request.ticket_text,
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
                "created_by": request.created_by,
            },
        )
        conn.close()
        response["ticket_id"] = ticket_id
    return response


@app.get("/tickets")
def tickets(limit: int = 100) -> list[dict]:
    """Return recent tickets."""

    conn = database.init_db(seed_dataset=True)
    dataframe = database.get_recent_tickets(conn, limit=max(1, min(limit, 500)))
    conn.close()
    return dataframe.to_dict(orient="records")


@app.patch("/tickets/{ticket_id}/status")
def update_status(ticket_id: str, request: StatusUpdateRequest) -> dict[str, str]:
    """Update a ticket status."""

    conn = database.init_db(seed_dataset=True)
    options = database.get_reference_options(conn, "statuses")
    if request.status not in options:
        conn.close()
        raise HTTPException(status_code=400, detail=f"status must be one of: {', '.join(options)}")
    database.update_ticket_status(conn, ticket_id, request.status)
    conn.close()
    return {"ticket_id": ticket_id, "status": request.status}


@app.get("/analytics/summary")
def analytics_summary() -> dict:
    """Return high-level analytics metrics."""

    conn = database.init_db(seed_dataset=True)
    metrics = database.get_dashboard_metrics(conn)
    dataframe = database.get_all_tickets(conn)
    conn.close()
    if dataframe.empty:
        return {**metrics, "top_incident_types": {}, "department_workload": {}}
    return {
        **metrics,
        "top_incident_types": dataframe["incident_type"].value_counts().head(5).to_dict(),
        "department_workload": dataframe["department"].value_counts().head(5).to_dict(),
    }

