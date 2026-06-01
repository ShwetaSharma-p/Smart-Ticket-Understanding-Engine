"""Synthetic enterprise IT ticket dataset generation."""

from __future__ import annotations

import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, List

import pandas as pd


INCIDENT_CATALOG: Dict[str, dict] = {
    "Network": {
        "department": "Network Operations",
        "services": ["office Wi-Fi", "LAN switch", "SD-WAN tunnel", "guest network", "DNS"],
        "symptoms": [
            "users are reporting intermittent connectivity",
            "packet loss is affecting video calls",
            "the network drops every few minutes",
            "latency spikes are slowing business applications",
            "a floor cannot reach internal systems",
        ],
        "actions": [
            "Check circuit health, switch logs, DNS resolution, and escalate to Network Operations if packet loss persists.",
            "Validate VLAN configuration, run path tests, and notify impacted business units with an ETA.",
        ],
    },
    "Hardware": {
        "department": "End User Computing",
        "services": ["laptop", "dock", "monitor", "keyboard", "conference room device"],
        "symptoms": [
            "the device will not power on",
            "the screen flickers during work sessions",
            "the docking station is not detecting peripherals",
            "the workstation overheats and shuts down",
            "a replacement asset is needed for a new hire",
        ],
        "actions": [
            "Run hardware diagnostics, confirm warranty status, and schedule replacement or repair with End User Computing.",
            "Collect device serial number, validate asset ownership, and prepare a loaner if productivity is blocked.",
        ],
    },
    "Software": {
        "department": "Application Support",
        "services": ["ERP client", "CRM portal", "desktop application", "browser extension", "finance tool"],
        "symptoms": [
            "the application crashes after login",
            "the latest update fails to install",
            "users see repeated validation errors",
            "the workflow freezes when submitting a form",
            "a required plugin is missing after patching",
        ],
        "actions": [
            "Reproduce the error, collect logs and version details, then route to Application Support for remediation.",
            "Check release notes, clear cached settings, and roll back or patch the affected application if needed.",
        ],
    },
    "Security": {
        "department": "Security Operations",
        "services": ["phishing email", "endpoint alert", "suspicious login", "malware scan", "DLP alert"],
        "symptoms": [
            "a suspicious message asks for credentials",
            "an endpoint detection alert fired",
            "multiple failed logins were detected",
            "a user opened a risky attachment",
            "unusual data transfer activity was observed",
        ],
        "actions": [
            "Isolate the asset if needed, preserve evidence, reset credentials, and escalate to Security Operations immediately.",
            "Triage the alert, block indicators of compromise, and document containment actions in the incident record.",
        ],
    },
    "Email": {
        "department": "Messaging Team",
        "services": ["mailbox", "Outlook", "shared mailbox", "distribution list", "calendar sync"],
        "symptoms": [
            "messages are stuck in the outbox",
            "the shared mailbox is missing for several users",
            "calendar invitations are not syncing",
            "external email delivery is delayed",
            "the user cannot open Outlook after sign-in",
        ],
        "actions": [
            "Check mailbox health, message trace, client profile, and route to Messaging Team for remediation.",
            "Validate permissions, sync status, and transport rules before updating the requester.",
        ],
    },
    "Printer": {
        "department": "Facilities IT",
        "services": ["secure print queue", "label printer", "floor printer", "scanner", "print server"],
        "symptoms": [
            "jobs remain stuck in the queue",
            "printed pages are missing barcodes",
            "the printer shows an offline status",
            "badge release printing is failing",
            "the scanner cannot send documents to email",
        ],
        "actions": [
            "Restart the print queue, validate driver mapping, and engage Facilities IT for hardware or toner issues.",
            "Check print server status, update drivers, and confirm secure print badge association.",
        ],
    },
    "Database": {
        "department": "Database Administration",
        "services": ["SQL cluster", "reporting database", "backup job", "data warehouse", "stored procedure"],
        "symptoms": [
            "queries are timing out during month-end close",
            "a scheduled backup failed overnight",
            "the reporting database is returning stale data",
            "a stored procedure is causing blocking sessions",
            "replication lag is delaying downstream reports",
        ],
        "actions": [
            "Review database health, blocking sessions, backups, and escalate to Database Administration with logs.",
            "Check query plans, storage capacity, and recent deployment changes before applying remediation.",
        ],
    },
    "Cloud": {
        "department": "Cloud Platform",
        "services": ["container service", "cloud storage", "IAM policy", "serverless function", "virtual network"],
        "symptoms": [
            "a deployment failed in the cloud environment",
            "storage access is denied for the service account",
            "cloud costs spiked unexpectedly",
            "a container workload is restarting repeatedly",
            "a serverless job is not processing events",
        ],
        "actions": [
            "Inspect cloud service health, IAM permissions, deployment logs, and assign to Cloud Platform.",
            "Validate recent infrastructure changes, quota limits, and rollback options before remediation.",
        ],
    },
    "VPN": {
        "department": "Network Operations",
        "services": ["VPN client", "MFA gateway", "split tunnel", "remote access", "certificate profile"],
        "symptoms": [
            "the VPN client disconnects after authentication",
            "MFA approval succeeds but the tunnel never opens",
            "remote users cannot reach internal applications",
            "a certificate warning blocks connection",
            "VPN performance is poor from several regions",
        ],
        "actions": [
            "Validate MFA, certificate status, client logs, and tunnel policy before escalating to Network Operations.",
            "Check gateway load, user group policy, and known regional outages for remote access.",
        ],
    },
    "Server": {
        "department": "Infrastructure Operations",
        "services": ["Windows server", "Linux server", "file server", "virtual machine", "backup agent"],
        "symptoms": [
            "CPU usage is pinned at critical levels",
            "the server is not responding to health checks",
            "disk space is almost exhausted",
            "a production service failed after restart",
            "backup agents are reporting missed snapshots",
        ],
        "actions": [
            "Review monitoring alerts, resource saturation, service logs, and escalate to Infrastructure Operations.",
            "Stabilize the host, clear resource pressure, and open a problem record if recurrence is detected.",
        ],
    },
    "Access Issue": {
        "department": "Identity and Access Management",
        "services": ["SSO", "role assignment", "privileged access", "account unlock", "group membership"],
        "symptoms": [
            "the user cannot access a required application",
            "a role assignment is missing after transfer",
            "the account is locked after password reset",
            "privileged access approval did not apply",
            "SSO redirects back to the login screen",
        ],
        "actions": [
            "Verify identity, entitlement, group membership, and route to Identity and Access Management for approval.",
            "Check account status, SSO claims, and access request history before granting changes.",
        ],
    },
}

PRIORITY_DETAILS = {
    "High": {
        "phrases": [
            "This is blocking a critical business process",
            "Multiple executives and teams are impacted",
            "The outage is preventing production work",
            "Customer-facing operations are at risk",
        ],
        "sla_hours": 4,
    },
    "Medium": {
        "phrases": [
            "Several users are affected but a workaround exists",
            "The issue is slowing work for one department",
            "The team can continue with reduced efficiency",
            "The impact is moderate and needs attention today",
        ],
        "sla_hours": 24,
    },
    "Low": {
        "phrases": [
            "A single user is affected and can keep working",
            "This is a request for scheduled assistance",
            "The issue is minor and not time sensitive",
            "The requester needs help during the next support window",
        ],
        "sla_hours": 72,
    },
}

SENTIMENT_PHRASES = {
    "Negative": [
        "The requester is frustrated because the issue has repeated twice.",
        "The team is unhappy and needs a fast response.",
        "The situation is causing stress during an important deadline.",
    ],
    "Neutral": [
        "The requester provided logs and is waiting for the next update.",
        "The team is documenting the behavior for support review.",
        "The ticket contains clear steps to reproduce the behavior.",
    ],
    "Positive": [
        "The requester appreciates the support team's help so far.",
        "The team is confident the issue can be resolved soon.",
        "The requester shared helpful details and thanked IT in advance.",
    ],
}

STATUSES = ["Open", "In Progress", "Resolved"]
PRIORITIES = ["High", "Medium", "Low"]
SENTIMENTS = ["Negative", "Neutral", "Positive"]

VAGUE_TITLES = [
    "Unable to complete daily work",
    "Support needed for recurring issue",
    "User productivity blocked",
    "Intermittent service problem",
    "Help requested for business tool",
    "Issue reported by department team",
]

AMBIGUOUS_TICKET_TEXT = [
    "The user cannot get into the tool after signing in. They tried restarting and the issue still happens.",
    "Several people are seeing failures while trying to finish a time-sensitive task.",
    "The requester says the service was working yesterday but now fails during the normal workflow.",
    "The issue appears after authentication and the user is unsure whether it is device, network, or account related.",
    "The team shared a screenshot but the message is generic and does not clearly name the failing component.",
]

DISTRACTOR_DETAILS = [
    "The requester also mentioned that Outlook was slow earlier, but that may be unrelated.",
    "A laptop restart was already attempted before opening the ticket.",
    "The user asked whether this could be an access problem, although no permissions changed recently.",
    "A colleague reported a similar symptom in another application last week.",
    "The first report used vague language and did not include exact error codes.",
]

VAGUE_IMPACTS = [
    "The business impact is still being clarified by the requester",
    "The user says work is affected but did not give a clear urgency level",
    "The team asked for support but provided limited information about severity",
    "The requester is unsure how many people are affected",
    "The ticket was opened quickly and needs triage before severity is confirmed",
]


def _utcnow() -> datetime:
    """Return a UTC timestamp without deprecated datetime.utcnow usage."""

    return datetime.now(timezone.utc).replace(tzinfo=None)


def _build_title(incident_type: str, service: str, symptom: str) -> str:
    compact = symptom.split(" ", 4)[-1].rstrip(".")
    return f"Issue with {service}: {compact[:72]}"


def _recommended_action(incident_type: str, priority: str) -> str:
    action = random.choice(INCIDENT_CATALOG[incident_type]["actions"])
    if priority == "High":
        return f"{action} Treat as urgent and provide stakeholder updates every hour."
    if priority == "Medium":
        return f"{action} Confirm workaround and update requester before end of business day."
    return f"{action} Schedule remediation in the next support window and document closure notes."


def generate_synthetic_dataset(records: int = 660, seed: int = 42) -> pd.DataFrame:
    """Generate a balanced synthetic helpdesk dataset."""

    random.seed(seed)
    categories = list(INCIDENT_CATALOG.keys())
    now = _utcnow()
    base_date = now - timedelta(days=180)
    rows: List[dict] = []

    for index in range(records):
        incident_type = categories[index % len(categories)]
        priority = PRIORITIES[(index // len(categories)) % len(PRIORITIES)]
        status = STATUSES[(index // (len(categories) * len(PRIORITIES))) % len(STATUSES)]
        sentiment = SENTIMENTS[(index + len(incident_type)) % len(SENTIMENTS)]
        catalog = INCIDENT_CATALOG[incident_type]
        service = random.choice(catalog["services"])
        symptom = random.choice(catalog["symptoms"])
        impact = random.choice(PRIORITY_DETAILS[priority]["phrases"])
        tone = random.choice(SENTIMENT_PHRASES[sentiment])
        location = random.choice(
            [
                "finance office",
                "warehouse",
                "remote sales team",
                "engineering floor",
                "customer support center",
                "HR onboarding room",
                "regional branch",
            ]
        )
        created_at = base_date + timedelta(
            days=random.randint(0, 180),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        ticket_text = (
            f"{symptom.capitalize()} for the {location}. {impact}. "
            f"Affected service: {service}. {tone} Please investigate, share root cause, "
            f"and confirm the expected resolution time."
        )
        if random.random() < 0.28:
            ticket_text = f"{ticket_text} {random.choice(DISTRACTOR_DETAILS)}"
        is_ambiguous = random.random() < 0.24
        if is_ambiguous:
            ambiguous_impact = random.choice(VAGUE_IMPACTS) if random.random() < 0.55 else impact
            if random.random() < 0.62:
                ticket_text = f"{random.choice(AMBIGUOUS_TICKET_TEXT)} {ambiguous_impact}. {random.choice(DISTRACTOR_DETAILS)}"
            else:
                ticket_text = (
                    f"{random.choice(AMBIGUOUS_TICKET_TEXT)} {ambiguous_impact}. "
                    f"Affected service: {service}. {random.choice(DISTRACTOR_DETAILS)}"
                )
        title = _build_title(incident_type, service, symptom)
        if is_ambiguous or random.random() < 0.24:
            title = random.choice(VAGUE_TITLES)
        rows.append(
            {
                "ticket_id": f"TKT-{now.year}-{index + 1:06d}",
                "ticket_title": title,
                "ticket_text": ticket_text,
                "incident_type": incident_type,
                "priority": priority,
                "department": catalog["department"],
                "sentiment": sentiment,
                "recommended_action": _recommended_action(incident_type, priority),
                "created_at": created_at.isoformat(timespec="seconds"),
                "status": status,
            }
        )

    dataframe = pd.DataFrame(rows)
    return dataframe.sample(frac=1, random_state=seed).reset_index(drop=True)


def ensure_dataset(path: str | Path = "data/tickets.csv", records: int = 660) -> pd.DataFrame:
    """Create the synthetic dataset when it does not already exist."""

    dataset_path = Path(path)
    dataset_path.parent.mkdir(parents=True, exist_ok=True)
    if dataset_path.exists():
        existing = pd.read_csv(dataset_path)
        if len(existing) >= 500:
            return existing

    dataframe = generate_synthetic_dataset(records=records)
    dataframe.to_csv(dataset_path, index=False)
    return dataframe


def validate_ticket_dataset(dataframe: pd.DataFrame) -> list[str]:
    """Validate that a ticket training dataset has the required schema."""

    required_columns = {
        "ticket_id",
        "ticket_title",
        "ticket_text",
        "incident_type",
        "priority",
        "department",
        "sentiment",
        "recommended_action",
        "created_at",
        "status",
    }
    missing = sorted(required_columns.difference(dataframe.columns))
    errors: list[str] = []
    if missing:
        errors.append(f"Missing columns: {', '.join(missing)}")
    if len(dataframe) < 100:
        errors.append("Dataset should contain at least 100 records for reliable training.")
    return errors
