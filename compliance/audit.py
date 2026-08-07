"""Audit Log — see fintech_app_roadmap_v3.md Section 3 / Component Reference.

Every agent node calls `log_event` on entry/exit. This writes to two places
at once, deliberately redundant:

1. `audit_log` table in SQLite (hemara/db.py) — structured, queryable,
   survives independent of the log file's rotation policy.
2. `logs/hemara.log` via the standard logging module (hemara/logging_setup.py)
   — a human-readable running trace, easy to `tail` while the CLI is running.

This directly answers SEBI's 2025 AI-accountability requirement (see
fintech_app_legal_issues.md §6): "the model decided" is never a sufficient
answer to "why did the app say that" — both records exist specifically so
that question is always answerable.
"""
from __future__ import annotations

from typing import Any

from hemara.db import write_audit
from hemara.logging_setup import get_logger

logger = get_logger("audit")


def log_event(
    user_id: str | None,
    node: str,
    event: str,
    *,
    input_summary: str = "",
    output_summary: str = "",
    reasoning_summary: str = "",
) -> None:
    write_audit(
        user_id=user_id,
        node=node,
        event=event,
        input_summary=input_summary,
        output_summary=output_summary,
        reasoning_summary=reasoning_summary,
    )
    logger.info(
        "[%s] %s | user=%s | in=%s | out=%s | why=%s",
        node,
        event,
        user_id,
        _clip(input_summary),
        _clip(output_summary),
        _clip(reasoning_summary),
    )


def _clip(text: str, n: int = 140) -> str:
    text = text or ""
    return text if len(text) <= n else text[: n - 1] + "…"


def dump_trail(user_id: str, limit: int = 50) -> list[dict[str, Any]]:
    from hemara.db import get_audit_trail

    return get_audit_trail(user_id, limit=limit)
