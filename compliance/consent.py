"""Consent Gate — see fintech_app_roadmap_v3.md Section 3.

No financial or health data may be read or written for a user until they
have accepted the current privacy notice / disclaimer. This module is the
single choke point that enforces that; the CLI calls `require_consent`
before it will let a session touch the database or the graph, and the graph
itself re-checks at its first node as defense-in-depth (see
hemara/agents/orchestrator.py).
"""
from __future__ import annotations

from hemara.config import DISCLAIMER_TEXT, POLICY_VERSION, PRIVACY_NOTICE_TEXT
from hemara.db import has_consent, record_consent
from hemara.logging_setup import get_logger

logger = get_logger("compliance.consent")


class ConsentRequiredError(RuntimeError):
    """Raised when graph/agent code is invoked for a user without recorded consent."""


def is_consented(user_id: str) -> bool:
    return has_consent(user_id, POLICY_VERSION)


def accept(user_id: str) -> None:
    record_consent(user_id, POLICY_VERSION)
    logger.info("User %s accepted policy version %s", user_id, POLICY_VERSION)


def require_consent(user_id: str) -> None:
    if not is_consented(user_id):
        raise ConsentRequiredError(
            f"User '{user_id}' has not accepted the current privacy notice "
            f"(policy version {POLICY_VERSION}). Run onboarding first."
        )


def notice_text() -> str:
    return f"{PRIVACY_NOTICE_TEXT}\n\n{DISCLAIMER_TEXT}"
