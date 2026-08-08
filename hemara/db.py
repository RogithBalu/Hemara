"""SQLite persistence: Users, Transactions, ChatHistory, Consent, AuditLog.

Table set matches the architecture in fintech_app_roadmap_v3.md Section 3 —
Consent and AuditLog are the two tables added in v3 specifically to make the
compliance controls (Consent Gate, Audit Log) real rather than aspirational.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from hemara import config
from hemara.logging_setup import get_logger

logger = get_logger("db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id             TEXT PRIMARY KEY,
    display_name        TEXT NOT NULL,
    monthly_income       REAL,
    age                  INTEGER,
    dependents           INTEGER DEFAULT 0,
    risk_appetite        TEXT DEFAULT 'moderate',
    health_conditions    TEXT DEFAULT '[]',
    existing_cover_lakh  REAL DEFAULT 0,
    emergency_fund       REAL DEFAULT 0,
    created_at           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     TEXT NOT NULL,
    category    TEXT NOT NULL,
    amount      REAL NOT NULL,
    note        TEXT,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS chat_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     TEXT NOT NULL,
    role        TEXT NOT NULL,
    content     TEXT NOT NULL,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS consent (
    user_id       TEXT PRIMARY KEY,
    policy_version TEXT NOT NULL,
    accepted_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id           TEXT,
    node              TEXT NOT NULL,
    event              TEXT NOT NULL,
    input_summary      TEXT,
    output_summary     TEXT,
    reasoning_summary  TEXT,
    created_at         TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plans (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       TEXT NOT NULL,
    intent        TEXT NOT NULL,
    card_json     TEXT NOT NULL,
    confirmed     INTEGER NOT NULL,
    created_at    TEXT NOT NULL
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_conn() -> Iterator[sqlite3.Connection]:
    """Yields a connection inside a transaction. On success the transaction
    is committed; on any exception it is rolled back explicitly (not just
    left uncommitted) and re-raised so callers/logs see the real error
    instead of a silently-lost write.

    Reads config.DB_PATH at call time (not import time) so tests can point
    HEMARA_DB_PATH at an isolated file via hemara.config.DB_PATH.
    """
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        logger.exception("DB transaction failed and was rolled back")
        raise
    finally:
        conn.close()


def init_db() -> None:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_conn() as conn:
        conn.executescript(SCHEMA)
    logger.info("Database ready at %s", config.DB_PATH)


# ---------------------------------------------------------------- Users ----

def upsert_user(user_id: str, **fields: Any) -> None:
    with get_conn() as conn:
        existing = conn.execute("SELECT user_id FROM users WHERE user_id = ?", (user_id,)).fetchone()
        if existing:
            cols = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(f"UPDATE users SET {cols} WHERE user_id = ?", (*fields.values(), user_id))
        else:
            fields.setdefault("display_name", user_id)
            fields.setdefault("health_conditions", "[]")
            cols = ", ".join(fields.keys())
            placeholders = ", ".join(["?"] * len(fields))
            conn.execute(
                f"INSERT INTO users (user_id, {cols}, created_at) VALUES (?, {placeholders}, ?)",
                (user_id, *fields.values(), _now()),
            )
    logger.debug("upsert_user(%s, %s)", user_id, fields)


def get_user(user_id: str) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


# --------------------------------------------------------- Transactions ----

def add_transaction(user_id: str, category: str, amount: float, note: str = "") -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO transactions (user_id, category, amount, note, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, category, amount, note, _now()),
        )
        return cur.lastrowid


def get_transactions(user_id: str, limit_days: int = 30) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM transactions WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


# --------------------------------------------------------------- Consent ----

def record_consent(user_id: str, policy_version: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO consent (user_id, policy_version, accepted_at) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET policy_version = excluded.policy_version, "
            "accepted_at = excluded.accepted_at",
            (user_id, policy_version, _now()),
        )
    logger.info("Consent recorded for user=%s policy_version=%s", user_id, policy_version)


def has_consent(user_id: str, policy_version: str) -> bool:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT policy_version FROM consent WHERE user_id = ?", (user_id,)
        ).fetchone()
        return bool(row) and row["policy_version"] == policy_version


# ------------------------------------------------------------- Audit log ----

def write_audit(
    user_id: str | None,
    node: str,
    event: str,
    input_summary: str = "",
    output_summary: str = "",
    reasoning_summary: str = "",
) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO audit_log (user_id, node, event, input_summary, output_summary, "
            "reasoning_summary, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (user_id, node, event, input_summary, output_summary, reasoning_summary, _now()),
        )


def get_audit_trail(user_id: str, limit: int = 50) -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_log WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]


# ------------------------------------------------------------------ Plans ----

def save_plan(user_id: str, intent: str, card: dict[str, Any], confirmed: bool) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO plans (user_id, intent, card_json, confirmed, created_at) VALUES (?, ?, ?, ?, ?)",
            (user_id, intent, json.dumps(card), int(confirmed), _now()),
        )
        return cur.lastrowid


def get_plans(user_id: str, limit: int = 20) -> list[dict[str, Any]]:
    """Most-recent-first plan history for a user (confirmed and declined)."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM plans WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    plans = []
    for row in rows:
        record = dict(row)
        record["card"] = json.loads(record.pop("card_json"))
        record["confirmed"] = bool(record["confirmed"])
        plans.append(record)
    return plans


def get_latest_plan(user_id: str) -> dict[str, Any] | None:
    plans = get_plans(user_id, limit=1)
    return plans[0] if plans else None
