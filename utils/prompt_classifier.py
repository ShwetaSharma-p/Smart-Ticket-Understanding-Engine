"""Free local JSON prompt classifier for ticket understanding.

This module mirrors the prompt-engineering workflow without requiring a paid
LLM API. It builds a strict JSON instruction prompt, applies a deterministic
taxonomy scorer, and returns the same ticket fields the app needs.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any

from utils.dataset_generator import INCIDENT_CATALOG
from utils.prediction import (
    PredictionResult,
    analyze_sentiment,
    calculate_sla_due,
    recommend_next_action,
    summarize_ticket,
)


SYSTEM_PROMPT = """You are a help desk dispatcher AI.
Read the ticket and return only valid JSON with these keys:
incident_type, priority, department, sentiment, summary, recommended_action.
Use the approved taxonomy and do not add extra keys."""

PRIORITY_KEYWORDS = {
    "High": {
        "urgent",
        "critical",
        "blocked",
        "outage",
        "down",
        "production",
        "executive",
        "customer",
        "breach",
        "cannot work",
        "many users",
        "all users",
    },
    "Medium": {
        "today",
        "slow",
        "several",
        "department",
        "workaround",
        "intermittent",
        "delayed",
        "failing",
    },
    "Low": {
        "request",
        "scheduled",
        "minor",
        "single user",
        "when possible",
        "next week",
        "help",
    },
}

INCIDENT_HINTS = {
    "Network": {"wifi", "wi-fi", "lan", "dns", "internet", "connectivity", "packet", "latency", "switch"},
    "Hardware": {"laptop", "monitor", "keyboard", "dock", "screen", "power", "device", "overheat"},
    "Software": {"software", "application", "app", "crash", "install", "update", "plugin", "browser"},
    "Security": {"phishing", "malware", "suspicious", "credential", "endpoint", "ransomware", "alert"},
    "Email": {"email", "outlook", "mailbox", "calendar", "inbox", "outbox", "distribution"},
    "Printer": {"printer", "printing", "print", "scanner", "toner", "queue", "barcode"},
    "Database": {"database", "sql", "query", "backup", "replication", "stored procedure", "warehouse"},
    "Cloud": {"cloud", "container", "iam", "storage", "serverless", "deployment", "quota"},
    "VPN": {"vpn", "mfa", "remote access", "tunnel", "certificate", "split tunnel"},
    "Server": {"server", "cpu", "disk", "vm", "linux", "windows server", "service failed"},
    "Access Issue": {"access", "login", "sso", "password", "account", "permission", "role", "unlock"},
}


@dataclass
class PromptClassification:
    """Structured result from the free JSON prompt classifier."""

    prediction: PredictionResult
    prompt: str
    json_response: dict[str, Any]


def build_ticket_prompt(title: str, description: str) -> str:
    """Create the strict JSON prompt shown in the app."""

    taxonomy = {
        incident: {"department": metadata["department"]}
        for incident, metadata in sorted(INCIDENT_CATALOG.items())
    }
    return (
        f"{SYSTEM_PROMPT}\n\n"
        f"Approved taxonomy:\n{json.dumps(taxonomy, indent=2)}\n\n"
        f"Ticket title: {title}\n"
        f"Ticket description: {description}\n"
    )


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z][a-z0-9-]*", text.lower()))


def _score_incident(text: str) -> tuple[str, float]:
    normalized = text.lower()
    tokens = _words(text)
    best_incident = "Software"
    best_score = 0

    for incident, metadata in INCIDENT_CATALOG.items():
        hints = set(INCIDENT_HINTS.get(incident, set()))
        hints.update(str(service).lower() for service in metadata.get("services", []))
        score = 0
        for hint in hints:
            if " " in hint or "-" in hint:
                if hint in normalized:
                    score += 2
            elif hint in tokens:
                score += 2
        if score > best_score:
            best_incident = incident
            best_score = score

    confidence = min(0.96, 0.52 + (best_score * 0.08)) if best_score else 0.5
    return best_incident, confidence


def _score_priority(text: str) -> tuple[str, float]:
    normalized = text.lower()
    scores = {
        priority: sum(1 for keyword in keywords if keyword in normalized)
        for priority, keywords in PRIORITY_KEYWORDS.items()
    }
    priority = max(scores, key=scores.get)
    if scores[priority] == 0:
        return "Medium", 0.56
    return priority, min(0.95, 0.58 + (scores[priority] * 0.1))


def classify_ticket_with_prompt(title: str, description: str) -> PromptClassification:
    """Classify a ticket with a free local prompt-to-JSON workflow."""

    combined = f"{title}. {description}"
    incident_type, incident_confidence = _score_incident(combined)
    priority, priority_confidence = _score_priority(combined)
    sentiment = analyze_sentiment(combined)
    department = INCIDENT_CATALOG.get(incident_type, {}).get("department", "Application Support")
    summary = summarize_ticket(title, description)
    recommended_action = recommend_next_action(incident_type, priority, sentiment)

    json_response = {
        "incident_type": incident_type,
        "priority": priority,
        "department": department,
        "sentiment": sentiment,
        "summary": summary,
        "recommended_action": recommended_action,
    }
    prediction = PredictionResult(
        incident_type=incident_type,
        priority=priority,
        department=department,
        sentiment=sentiment,
        recommended_action=recommended_action,
        summary=summary,
        sla_due_at=calculate_sla_due(priority),
        confidence_incident=incident_confidence,
        confidence_priority=priority_confidence,
        confidence_department=0.92 if department else 0.5,
    )
    return PromptClassification(
        prediction=prediction,
        prompt=build_ticket_prompt(title, description),
        json_response=json_response,
    )
