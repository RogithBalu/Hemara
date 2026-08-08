"""Service layer between the FastAPI routes and the existing agent/graph
code. Routes in hemara/api/app.py call ONLY the functions in this module --
they never call hemara.graph / hemara.db / hemara.compliance directly, so
"the graph is the single source of truth for a turn" holds for both the CLI
(hemara/cli.py) and the API without duplicating the human-in-the-loop
interrupt/resume handling in two places.

MVP simplification (see README "Remaining limitations"): a real product
would have an explicit onboarding/consent screen before the first message.
This API auto-provisions a default profile and records consent on a user's
very first call so the endpoints are usable immediately from a frontend;
it is the same simplification hemara/cli.py's --demo mode already makes
("auto-accepting for demonstration purposes"), just applied to the API too.
"""
from __future__ import annotations

import uuid
from typing import Any

from langgraph.types import Command

from hemara import db
from hemara.compliance import consent
from hemara.graph import build_graph, new_initial_state
from hemara.llm import llm
from hemara.logging_setup import get_logger

logger = get_logger("api.service")

_graph_app = None

_DEFAULT_PROFILE = dict(
    monthly_income=50000,
    age=30,
    dependents=0,
    risk_appetite="moderate",
    health_conditions="[]",
    existing_cover_lakh=0,
    emergency_fund=0,
)


def get_graph_app():
    global _graph_app
    if _graph_app is None:
        db.init_db()
        _graph_app = build_graph()
        logger.info("API graph app compiled")
    return _graph_app


def ensure_user(user_id: str) -> None:
    """Auto-provisions a default profile + consent for a new user_id so the
    API is usable without a separate onboarding call. See module docstring."""
    if db.get_user(user_id) is None:
        db.upsert_user(user_id, display_name=user_id, **_DEFAULT_PROFILE)
        logger.info("Auto-provisioned default profile for new API user=%s", user_id)
    if not consent.is_consented(user_id):
        consent.accept(user_id)


def handle_turn(user_id: str, message: str | None, session_id: str | None, decision: str | None) -> dict[str, Any]:
    """Runs one turn of the graph, or resumes a paused (interrupted) one.

    Returns a dict shaped like ChatResponse: session_id,
    requires_confirmation, intent, message, compliance_text, card.
    """
    ensure_user(user_id)
    app = get_graph_app()

    if session_id and decision:
        config = {"configurable": {"thread_id": session_id}}
        result = app.invoke(Command(resume=decision), config=config)
    else:
        session_id = session_id or str(uuid.uuid4())
        config = {"configurable": {"thread_id": session_id}}
        state = new_initial_state(user_id, session_id, message or "")
        result = app.invoke(state, config=config)

    if result.get("__interrupt__"):
        payload = result["__interrupt__"][0].value
        return {
            "session_id": session_id,
            "requires_confirmation": True,
            "intent": payload.get("intent"),
            "message": payload.get("message"),
            "compliance_text": payload.get("compliance_text"),
            "card": None,
        }

    card = result.get("card", {}) or {}
    return {
        "session_id": session_id,
        "requires_confirmation": False,
        "intent": card.get("intent"),
        "message": None,
        "compliance_text": None,
        "card": card,
    }


def get_plan(user_id: str) -> dict[str, Any] | None:
    return db.get_latest_plan(user_id)


def get_transactions(user_id: str) -> list[dict[str, Any]]:
    return db.get_transactions(user_id)


def health_check() -> dict[str, Any]:
    db_ok = True
    try:
        db.init_db()
    except Exception:  # noqa: BLE001 - health check must never raise
        logger.exception("Health check: database not reachable")
        db_ok = False
    return {"status": "ok" if db_ok else "degraded", "llm_available": llm.available(), "db_ok": db_ok}
