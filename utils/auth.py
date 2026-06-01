"""Authentication and role helpers."""

from __future__ import annotations

import hashlib
import hmac
import os
from dataclasses import dataclass
from datetime import datetime, timezone


PBKDF2_ITERATIONS = 260_000


def _utcnow() -> datetime:
    """Return a UTC timestamp without deprecated datetime.utcnow usage."""

    return datetime.now(timezone.utc).replace(tzinfo=None)


@dataclass(frozen=True)
class AuthenticatedUser:
    """Authenticated user record stored in Streamlit session state."""

    user_id: int
    username: str
    role: str


def hash_password(password: str, salt: bytes | None = None) -> tuple[str, str]:
    """Hash a password using PBKDF2-HMAC-SHA256."""

    if salt is None:
        salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return salt.hex(), digest.hex()


def verify_password(password: str, salt_hex: str, password_hash: str) -> bool:
    """Verify a candidate password against a stored salted hash."""

    salt = bytes.fromhex(salt_hex)
    _, candidate_hash = hash_password(password, salt)
    return hmac.compare_digest(candidate_hash, password_hash)


def create_user(conn, username: str, password: str, role: str = "agent") -> None:
    """Create or replace a user with a securely hashed password."""

    salt, digest = hash_password(password)
    conn.execute(
        """
        INSERT INTO users (username, password_hash, salt, role, created_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(username) DO UPDATE SET
            password_hash = excluded.password_hash,
            salt = excluded.salt,
            role = excluded.role
        """,
        (username, digest, salt, role, _utcnow().isoformat(timespec="seconds")),
    )
    conn.commit()


def ensure_default_users(conn) -> None:
    """Create default demo users if they do not already exist."""

    existing = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing:
        return
    create_user(conn, "admin", "admin123", "admin")
    create_user(conn, "agent", "agent123", "agent")


def authenticate_user(conn, username: str, password: str) -> AuthenticatedUser | None:
    """Authenticate a user from the SQLite users table."""

    row = conn.execute(
        "SELECT id, username, password_hash, salt, role FROM users WHERE username = ?",
        (username.strip(),),
    ).fetchone()
    if row is None:
        return None
    if not verify_password(password, row["salt"], row["password_hash"]):
        return None
    return AuthenticatedUser(user_id=row["id"], username=row["username"], role=row["role"])


def can_access_model_training(role: str) -> bool:
    """Return True when a role can access admin-only model operations."""

    return role == "admin"
