"""Tests for hemara/graph.py -- the compiled LangGraph end to end.

Covers: log_expense (no confirmation needed), budget_advice (human-in-the-
loop confirm and reject paths), full_plan (all agents + reconciliation),
and a guardrail hard-block short-circuit.

mfapi_client's live fetch is monkeypatched to always miss so mutual-fund
comparisons deterministically use the bundled offline sample data instead
of depending on network availability.
"""
from __future__ import annotations

import pytest
from langgraph.types import Command

from hemara import db
from hemara.data import mfapi_client
from hemara.graph import new_initial_state


@pytest.fixture(autouse=True)
def force_offline_nav_data(monkeypatch):
    monkeypatch.setattr(mfapi_client, "_fetch_live", lambda scheme_code: None)


def _invoke(graph_app, user_id: str, session_id: str, message: str):
    config = {"configurable": {"thread_id": session_id}}
    state = new_initial_state(user_id, session_id, message)
    return graph_app.invoke(state, config=config)


def test_log_expense_turn_completes_without_confirmation(graph_app, seeded_user):
    result = _invoke(graph_app, seeded_user, "s1", "logged 500 for groceries")
    assert not result.get("__interrupt__")
    card = result["card"]
    assert card["intent"] == "log_expense"
    assert card["confirmed"] is True
    assert db.get_transactions(seeded_user)


def test_general_turn_completes_without_confirmation(graph_app, seeded_user):
    result = _invoke(graph_app, seeded_user, "s1", "hello there")
    assert not result.get("__interrupt__")
    assert result["card"]["intent"] == "general"


def test_budget_advice_requires_human_confirmation(graph_app, seeded_user):
    result = _invoke(graph_app, seeded_user, "s1", "how much should I budget for SIP?")
    assert result.get("__interrupt__")
    payload = result["__interrupt__"][0].value
    assert payload["intent"] == "budget_advice"
    assert "Confirm" in payload["message"]

    # Nothing should be saved as a plan until the human confirms.
    assert db.get_latest_plan(seeded_user) is None


def test_human_confirm_saves_plan(graph_app, seeded_user):
    config = {"configurable": {"thread_id": "s2"}}
    state = new_initial_state(seeded_user, "s2", "how much should I budget for SIP?")
    result = graph_app.invoke(state, config=config)
    assert result.get("__interrupt__")

    resumed = graph_app.invoke(Command(resume="confirm"), config=config)
    assert not resumed.get("__interrupt__")
    card = resumed["card"]
    assert card["confirmed"] is True

    saved = db.get_latest_plan(seeded_user)
    assert saved is not None
    assert saved["confirmed"] is True


def test_human_reject_does_not_confirm_plan(graph_app, seeded_user):
    config = {"configurable": {"thread_id": "s3"}}
    state = new_initial_state(seeded_user, "s3", "how much should I budget for SIP?")
    result = graph_app.invoke(state, config=config)
    assert result.get("__interrupt__")

    resumed = graph_app.invoke(Command(resume="reject"), config=config)
    assert not resumed.get("__interrupt__")
    card = resumed["card"]
    assert card["confirmed"] is False

    saved = db.get_latest_plan(seeded_user)
    assert saved is not None
    assert saved["confirmed"] is False


def test_full_plan_runs_every_specialist_agent_and_reconciles(graph_app, seeded_user):
    config = {"configurable": {"thread_id": "s4"}}
    state = new_initial_state(seeded_user, "s4", "give me a full plan")
    result = graph_app.invoke(state, config=config)
    assert result.get("__interrupt__")

    resumed = graph_app.invoke(Command(resume="confirm"), config=config)
    card = resumed["card"]
    assert card["intent"] == "full_plan"
    assert card["budget_result"] is not None
    assert card["fund_result"] is not None
    assert card["insurance_result"] is not None
    assert card["reconciliation_result"] is not None


def test_guardrail_hard_block_short_circuits_before_confirmation(graph_app, user_id):
    # No monthly_income on file -> guardrail's missing-profile-data hard
    # block should fire and the turn must never reach human confirmation
    # or save a plan.
    db.upsert_user(user_id, display_name=user_id, monthly_income=0, age=30)
    from hemara.compliance import consent

    consent.accept(user_id)

    config = {"configurable": {"thread_id": "s5"}}
    state = new_initial_state(user_id, "s5", "how much should I budget for SIP?")
    result = graph_app.invoke(state, config=config)

    assert not result.get("__interrupt__")
    card = result["card"]
    assert card["blocked"] is True
    assert card["confirmed"] is False
    assert db.get_latest_plan(user_id) is None
