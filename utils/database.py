"""SQLite database access layer for tickets, users, and analytics queries."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

from utils.auth import ensure_default_users
from utils.dataset_generator import INCIDENT_CATALOG, ensure_dataset


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DB_PATH = PROJECT_ROOT / "database" / "tickets.db"

REFERENCE_TABLES = {
    "departments",
    "incident_types",
    "priorities",
    "statuses",
    "sentiments",
}

SLA_HOURS = {"High": 4, "Medium": 24, "Low": 72}


def _utcnow() -> datetime:
    """Return a UTC timestamp without deprecated datetime.utcnow usage."""

    return datetime.now(timezone.utc).replace(tzinfo=None)


def get_connection(db_path: str | Path = DB_PATH) -> sqlite3.Connection:
    """Return a SQLite connection with row dictionaries and FK enforcement."""

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_tables(conn: sqlite3.Connection) -> None:
    """Create the normalized application schema."""

    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'agent')),
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS departments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS incident_types (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            description TEXT
        );

        CREATE TABLE IF NOT EXISTS priorities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            rank INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS statuses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS sentiments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        );

        CREATE TABLE IF NOT EXISTS tickets (
            ticket_id TEXT PRIMARY KEY,
            ticket_title TEXT NOT NULL,
            ticket_text TEXT NOT NULL,
            incident_type_id INTEGER NOT NULL REFERENCES incident_types(id),
            priority_id INTEGER NOT NULL REFERENCES priorities(id),
            department_id INTEGER NOT NULL REFERENCES departments(id),
            sentiment_id INTEGER NOT NULL REFERENCES sentiments(id),
            status_id INTEGER NOT NULL REFERENCES statuses(id),
            recommended_action TEXT NOT NULL,
            summary TEXT,
            sla_due_at TEXT,
            confidence_incident REAL DEFAULT 0,
            confidence_priority REAL DEFAULT 0,
            confidence_department REAL DEFAULT 0,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            created_by INTEGER REFERENCES users(id)
        );

        CREATE INDEX IF NOT EXISTS idx_tickets_created_at ON tickets(created_at);
        CREATE INDEX IF NOT EXISTS idx_tickets_priority ON tickets(priority_id);
        CREATE INDEX IF NOT EXISTS idx_tickets_department ON tickets(department_id);
        CREATE INDEX IF NOT EXISTS idx_tickets_status ON tickets(status_id);
        CREATE INDEX IF NOT EXISTS idx_tickets_incident ON tickets(incident_type_id);
        """
    )
    conn.commit()


def seed_reference_data(conn: sqlite3.Connection) -> None:
    """Populate lookup tables with stable enterprise ticket values."""

    departments = sorted({metadata["department"] for metadata in INCIDENT_CATALOG.values()})
    for department in departments:
        conn.execute(
            "INSERT OR IGNORE INTO departments (name, description) VALUES (?, ?)",
            (department, f"Responsible team for {department.lower()} tickets."),
        )

    for incident_type in sorted(INCIDENT_CATALOG):
        conn.execute(
            "INSERT OR IGNORE INTO incident_types (name, description) VALUES (?, ?)",
            (incident_type, f"{incident_type} support category."),
        )

    for rank, priority in enumerate(["High", "Medium", "Low"], start=1):
        conn.execute(
            "INSERT OR IGNORE INTO priorities (name, rank) VALUES (?, ?)",
            (priority, rank),
        )

    for status in ["Open", "In Progress", "Resolved"]:
        conn.execute("INSERT OR IGNORE INTO statuses (name) VALUES (?)", (status,))

    for sentiment in ["Positive", "Neutral", "Negative"]:
        conn.execute("INSERT OR IGNORE INTO sentiments (name) VALUES (?)", (sentiment,))
    conn.commit()


def init_db(seed_dataset: bool = True) -> sqlite3.Connection:
    """Initialize schema, default users, reference data, and optional seed tickets."""

    conn = get_connection()
    create_tables(conn)
    seed_reference_data(conn)
    ensure_default_users(conn)
    if seed_dataset and ticket_count(conn) == 0:
        dataframe = ensure_dataset(PROJECT_ROOT / "data" / "tickets.csv")
        bulk_insert_tickets(conn, dataframe)
    return conn


def resolve_reference_id(conn: sqlite3.Connection, table: str, name: str, description: str | None = None) -> int:
    """Return a lookup id, inserting the value when necessary."""

    if table not in REFERENCE_TABLES:
        raise ValueError(f"Unsupported reference table: {table}")

    existing = conn.execute(f"SELECT id FROM {table} WHERE name = ?", (name,)).fetchone()
    if existing:
        return int(existing["id"])

    if table == "priorities":
        rank = {"High": 1, "Medium": 2, "Low": 3}.get(name, 99)
        conn.execute("INSERT INTO priorities (name, rank) VALUES (?, ?)", (name, rank))
    elif table in {"departments", "incident_types"}:
        conn.execute(
            f"INSERT INTO {table} (name, description) VALUES (?, ?)",
            (name, description or f"User supplied value: {name}"),
        )
    else:
        conn.execute(f"INSERT INTO {table} (name) VALUES (?)", (name,))
    conn.commit()
    return int(conn.execute(f"SELECT id FROM {table} WHERE name = ?", (name,)).fetchone()["id"])


def calculate_sla_due(priority: str, created_at: str | None = None) -> str:
    """Calculate the SLA due timestamp for a ticket priority."""

    created = datetime.fromisoformat(created_at) if created_at else _utcnow()
    return (created + timedelta(hours=SLA_HOURS.get(priority, 24))).isoformat(timespec="seconds")


def generate_ticket_id() -> str:
    """Generate a unique ticket id suitable for user-created tickets."""

    stamp = _utcnow().strftime("%Y%m%d%H%M%S")
    return f"TKT-{stamp}-{uuid.uuid4().hex[:6].upper()}"


def insert_ticket(conn: sqlite3.Connection, ticket: dict[str, Any]) -> str:
    """Insert or update a ticket and return its id."""

    created_at = ticket.get("created_at") or _utcnow().isoformat(timespec="seconds")
    updated_at = _utcnow().isoformat(timespec="seconds")
    priority = ticket.get("priority", "Medium")
    ticket_id = ticket.get("ticket_id") or generate_ticket_id()

    values = {
        "ticket_id": ticket_id,
        "ticket_title": ticket.get("ticket_title", "").strip(),
        "ticket_text": ticket.get("ticket_text", "").strip(),
        "incident_type_id": resolve_reference_id(conn, "incident_types", ticket.get("incident_type", "Software")),
        "priority_id": resolve_reference_id(conn, "priorities", priority),
        "department_id": resolve_reference_id(conn, "departments", ticket.get("department", "Application Support")),
        "sentiment_id": resolve_reference_id(conn, "sentiments", ticket.get("sentiment", "Neutral")),
        "status_id": resolve_reference_id(conn, "statuses", ticket.get("status", "Open")),
        "recommended_action": ticket.get("recommended_action", "Review ticket and assign to the responsible team."),
        "summary": ticket.get("summary", ""),
        "sla_due_at": ticket.get("sla_due_at") or calculate_sla_due(priority, created_at),
        "confidence_incident": float(ticket.get("confidence_incident", 0) or 0),
        "confidence_priority": float(ticket.get("confidence_priority", 0) or 0),
        "confidence_department": float(ticket.get("confidence_department", 0) or 0),
        "created_at": created_at,
        "updated_at": updated_at,
        "created_by": ticket.get("created_by"),
    }

    conn.execute(
        """
        INSERT INTO tickets (
            ticket_id, ticket_title, ticket_text, incident_type_id, priority_id,
            department_id, sentiment_id, status_id, recommended_action, summary,
            sla_due_at, confidence_incident, confidence_priority, confidence_department,
            created_at, updated_at, created_by
        )
        VALUES (
            :ticket_id, :ticket_title, :ticket_text, :incident_type_id, :priority_id,
            :department_id, :sentiment_id, :status_id, :recommended_action, :summary,
            :sla_due_at, :confidence_incident, :confidence_priority, :confidence_department,
            :created_at, :updated_at, :created_by
        )
        ON CONFLICT(ticket_id) DO UPDATE SET
            ticket_title = excluded.ticket_title,
            ticket_text = excluded.ticket_text,
            incident_type_id = excluded.incident_type_id,
            priority_id = excluded.priority_id,
            department_id = excluded.department_id,
            sentiment_id = excluded.sentiment_id,
            status_id = excluded.status_id,
            recommended_action = excluded.recommended_action,
            summary = excluded.summary,
            sla_due_at = excluded.sla_due_at,
            confidence_incident = excluded.confidence_incident,
            confidence_priority = excluded.confidence_priority,
            confidence_department = excluded.confidence_department,
            updated_at = excluded.updated_at
        """,
        values,
    )
    conn.commit()
    return ticket_id


def bulk_insert_tickets(conn: sqlite3.Connection, dataframe: pd.DataFrame) -> int:
    """Insert many ticket rows from a pandas DataFrame."""

    inserted = 0
    for row in dataframe.to_dict(orient="records"):
        text = str(row.get("ticket_text", ""))
        summary = row.get("summary") or text.split(".")[0][:240]
        insert_ticket(
            conn,
            {
                **row,
                "summary": summary,
                "sla_due_at": row.get("sla_due_at") or calculate_sla_due(row.get("priority", "Medium"), row.get("created_at")),
            },
        )
        inserted += 1
    return inserted


def ticket_count(conn: sqlite3.Connection) -> int:
    """Return the number of stored tickets."""

    return int(conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0])


def _base_ticket_query() -> str:
    return """
        SELECT
            t.ticket_id,
            t.ticket_title,
            t.ticket_text,
            it.name AS incident_type,
            p.name AS priority,
            d.name AS department,
            se.name AS sentiment,
            st.name AS status,
            t.recommended_action,
            t.summary,
            t.sla_due_at,
            t.confidence_incident,
            t.confidence_priority,
            t.confidence_department,
            t.created_at,
            t.updated_at,
            u.username AS created_by
        FROM tickets t
        JOIN incident_types it ON it.id = t.incident_type_id
        JOIN priorities p ON p.id = t.priority_id
        JOIN departments d ON d.id = t.department_id
        JOIN sentiments se ON se.id = t.sentiment_id
        JOIN statuses st ON st.id = t.status_id
        LEFT JOIN users u ON u.id = t.created_by
    """


def get_all_tickets(conn: sqlite3.Connection) -> pd.DataFrame:
    """Return all tickets as an analysis-ready DataFrame."""

    return pd.read_sql_query(f"{_base_ticket_query()} ORDER BY t.created_at DESC", conn)


def fetch_tickets(
    conn: sqlite3.Connection,
    search: str = "",
    priority: str = "All",
    incident_type: str = "All",
    department: str = "All",
    sentiment: str = "All",
    status: str = "All",
    sort_by: str = "created_at",
    ascending: bool = False,
    limit: int = 25,
    offset: int = 0,
) -> tuple[pd.DataFrame, int]:
    """Fetch filtered, sorted, paginated tickets plus total match count."""

    sort_map = {
        "created_at": "t.created_at",
        "priority": "p.rank",
        "incident_type": "it.name",
        "department": "d.name",
        "sentiment": "se.name",
        "status": "st.name",
        "ticket_id": "t.ticket_id",
    }
    order_column = sort_map.get(sort_by, "t.created_at")
    order = "ASC" if ascending else "DESC"

    clauses: list[str] = []
    params: list[Any] = []

    if search:
        clauses.append("(t.ticket_title LIKE ? OR t.ticket_text LIKE ? OR t.ticket_id LIKE ?)")
        pattern = f"%{search.strip()}%"
        params.extend([pattern, pattern, pattern])
    filter_pairs = [
        (priority, "p.name"),
        (incident_type, "it.name"),
        (department, "d.name"),
        (sentiment, "se.name"),
        (status, "st.name"),
    ]
    for value, column in filter_pairs:
        if value and value != "All":
            clauses.append(f"{column} = ?")
            params.append(value)

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    count_query = f"""
        SELECT COUNT(*)
        FROM tickets t
        JOIN incident_types it ON it.id = t.incident_type_id
        JOIN priorities p ON p.id = t.priority_id
        JOIN departments d ON d.id = t.department_id
        JOIN sentiments se ON se.id = t.sentiment_id
        JOIN statuses st ON st.id = t.status_id
        {where}
    """
    total = int(conn.execute(count_query, params).fetchone()[0])
    query = f"{_base_ticket_query()} {where} ORDER BY {order_column} {order} LIMIT ? OFFSET ?"
    dataframe = pd.read_sql_query(query, conn, params=[*params, int(limit), int(offset)])
    return dataframe, total


def get_reference_options(conn: sqlite3.Connection, table: str) -> list[str]:
    """Return sorted values from a lookup table."""

    if table not in REFERENCE_TABLES:
        raise ValueError(f"Unsupported reference table: {table}")
    rows = conn.execute(f"SELECT name FROM {table} ORDER BY name").fetchall()
    return [row["name"] for row in rows]


def update_ticket_status(conn: sqlite3.Connection, ticket_id: str, status: str) -> None:
    """Update ticket status by display name."""

    status_id = resolve_reference_id(conn, "statuses", status)
    conn.execute(
        "UPDATE tickets SET status_id = ?, updated_at = ? WHERE ticket_id = ?",
        (status_id, _utcnow().isoformat(timespec="seconds"), ticket_id),
    )
    conn.commit()


def delete_ticket(conn: sqlite3.Connection, ticket_id: str) -> None:
    """Delete a ticket by id."""

    conn.execute("DELETE FROM tickets WHERE ticket_id = ?", (ticket_id,))
    conn.commit()


def reset_database(seed: bool = True) -> sqlite3.Connection:
    """Drop and recreate all database tables."""

    conn = get_connection()
    conn.executescript(
        """
        DROP TABLE IF EXISTS tickets;
        DROP TABLE IF EXISTS users;
        DROP TABLE IF EXISTS sentiments;
        DROP TABLE IF EXISTS statuses;
        DROP TABLE IF EXISTS priorities;
        DROP TABLE IF EXISTS incident_types;
        DROP TABLE IF EXISTS departments;
        """
    )
    conn.commit()
    create_tables(conn)
    seed_reference_data(conn)
    ensure_default_users(conn)
    if seed:
        dataframe = ensure_dataset(PROJECT_ROOT / "data" / "tickets.csv")
        bulk_insert_tickets(conn, dataframe)
    return conn


def get_recent_tickets(conn: sqlite3.Connection, limit: int = 8) -> pd.DataFrame:
    """Return the newest tickets for dashboard display."""

    return pd.read_sql_query(f"{_base_ticket_query()} ORDER BY t.created_at DESC LIMIT ?", conn, params=[limit])


def get_dashboard_metrics(conn: sqlite3.Connection) -> dict[str, Any]:
    """Return top-level metrics for the home dashboard."""

    dataframe = get_all_tickets(conn)
    if dataframe.empty:
        return {
            "total": 0,
            "high_priority": 0,
            "open": 0,
            "resolved": 0,
            "sla_risk": 0,
        }

    now = pd.Timestamp.now(tz="UTC").tz_localize(None)
    due_dates = pd.to_datetime(dataframe["sla_due_at"], errors="coerce")
    unresolved = dataframe["status"].ne("Resolved")
    return {
        "total": int(len(dataframe)),
        "high_priority": int((dataframe["priority"] == "High").sum()),
        "open": int((dataframe["status"] == "Open").sum()),
        "resolved": int((dataframe["status"] == "Resolved").sum()),
        "sla_risk": int((unresolved & (due_dates < now)).sum()),
    }


def dataframe_from_csv(file_like) -> pd.DataFrame:
    """Read an uploaded CSV into a DataFrame with friendly errors upstream."""

    return pd.read_csv(file_like)


def export_database_bytes(path: str | Path = DB_PATH) -> bytes:
    """Read the SQLite database file for download."""

    database_path = Path(path)
    if not database_path.exists():
        return b""
    return database_path.read_bytes()


def replace_tickets_from_dataframe(conn: sqlite3.Connection, dataframe: pd.DataFrame) -> int:
    """Replace ticket rows using a validated DataFrame."""

    conn.execute("DELETE FROM tickets")
    conn.commit()
    return bulk_insert_tickets(conn, dataframe)


def records_to_csv_bytes(records: Iterable[dict[str, Any]]) -> bytes:
    """Convert a record iterable to CSV bytes."""

    return pd.DataFrame(list(records)).to_csv(index=False).encode("utf-8")
