"""Core utility tests for the Smart Ticketing System."""

from __future__ import annotations

import sqlite3

from utils import database
from utils.auth import hash_password, verify_password
from utils.dataset_generator import generate_synthetic_dataset, validate_ticket_dataset
from utils.preprocessing import preprocess_text
from utils.prompt_classifier import classify_ticket_with_prompt


def test_password_hash_verification() -> None:
    salt, digest = hash_password("admin123")
    assert verify_password("admin123", salt, digest)
    assert not verify_password("wrong", salt, digest)


def test_preprocess_text_removes_noise() -> None:
    processed = preprocess_text("The VPN client, is FAILING after MFA approval!!!")
    assert "vpn" in processed
    assert "failing" in processed or "fail" in processed
    assert "the" not in processed


def test_dataset_schema_is_valid() -> None:
    dataframe = generate_synthetic_dataset(records=660)
    assert len(dataframe) >= 500
    assert validate_ticket_dataset(dataframe) == []
    assert dataframe["incident_type"].nunique() >= 11


def test_database_insert_and_fetch() -> None:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    database.create_tables(conn)
    database.seed_reference_data(conn)
    ticket_id = database.insert_ticket(
        conn,
        {
            "ticket_title": "VPN disconnects after MFA",
            "ticket_text": "Remote users cannot reach internal applications after MFA approval.",
            "incident_type": "VPN",
            "priority": "High",
            "department": "Network Operations",
            "sentiment": "Negative",
            "recommended_action": "Validate MFA, certificate status, and gateway logs.",
            "status": "Open",
        },
    )
    dataframe = database.get_all_tickets(conn)
    assert ticket_id in dataframe["ticket_id"].tolist()
    assert dataframe.iloc[0]["priority"] == "High"
    conn.close()


def test_free_prompt_classifier_returns_strict_json_fields() -> None:
    result = classify_ticket_with_prompt(
        "Unable to connect to VPN",
        "VPN has been down since morning and remote users cannot reach internal applications.",
    )
    assert result.json_response["incident_type"] == "VPN"
    assert result.json_response["department"] == "Network Operations"
    assert result.json_response["priority"] == "High"
    assert set(result.json_response) == {
        "incident_type",
        "priority",
        "department",
        "sentiment",
        "summary",
        "recommended_action",
    }
