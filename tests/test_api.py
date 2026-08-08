"""Tests for hemara/api/app.py -- every endpoint, via FastAPI's TestClient.

Uses the `api_client` fixture (tests/conftest.py), which resets the
service module's cached graph so each test's graph/checkpointer is bound
to that test's isolated DB. mfapi_client's live fetch is monkeypatched to
always miss so full_plan/fund_advice calls stay deterministic and offline.
"""
from __future__ import annotations

import pytest

from hemara.data import mfapi_client


@pytest.fixture(autouse=True)
def force_offline_nav_data(monkeypatch):
    monkeypatch.setattr(mfapi_client, "_fetch_live", lambda scheme_code: None)


def test_health_endpoint(api_client):
    r = api_client.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["db_ok"] is True
    assert body["llm_available"] is False  # no ANTHROPIC_API_KEY in the test env


def test_chat_log_expense_auto_provisions_user(api_client):
    r = api_client.post("/api/chat", json={"user_id": "new_user", "message": "logged 500 for groceries"})
    assert r.status_code == 200
    body = r.json()
    assert body["requires_confirmation"] is False
    assert body["intent"] == "log_expense"
    assert body["card"]["confirmed"] is True


def test_chat_requires_message_or_resume_pair(api_client):
    r = api_client.post("/api/chat", json={"user_id": "u1"})
    assert r.status_code == 400


def test_chat_budget_advice_then_confirm_via_chat(api_client):
    r = api_client.post("/api/chat", json={"user_id": "u2", "message": "how much should I budget for SIP?"})
    assert r.status_code == 200
    body = r.json()
    assert body["requires_confirmation"] is True
    session_id = body["session_id"]

    r2 = api_client.post("/api/chat", json={"user_id": "u2", "session_id": session_id, "decision": "confirm"})
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2["requires_confirmation"] is False
    assert body2["card"]["confirmed"] is True


def test_chat_budget_advice_reject(api_client):
    r = api_client.post("/api/chat", json={"user_id": "u3", "message": "how much should I budget for SIP?"})
    session_id = r.json()["session_id"]

    r2 = api_client.post("/api/chat", json={"user_id": "u3", "session_id": session_id, "decision": "reject"})
    body2 = r2.json()
    assert body2["card"]["confirmed"] is False


def test_expense_endpoint(api_client):
    r = api_client.post("/api/expense", json={"user_id": "u4", "message": "spent 200 on lunch"})
    assert r.status_code == 200
    body = r.json()
    assert body["intent"] == "log_expense"
    assert body["card"]["confirmed"] is True


def test_plan_endpoint_defaults_to_full_plan_and_confirm_flow(api_client):
    r = api_client.post("/api/plan", json={"user_id": "u5"})
    assert r.status_code == 200
    body = r.json()
    assert body["intent"] == "full_plan"
    assert body["requires_confirmation"] is True
    session_id = body["session_id"]

    r2 = api_client.post("/api/plan", json={"user_id": "u5", "session_id": session_id, "decision": "confirm"})
    assert r2.status_code == 200
    body2 = r2.json()
    assert body2["card"]["confirmed"] is True
    assert body2["card"]["intent"] == "full_plan"


def test_get_plan_after_confirmation(api_client):
    r = api_client.post("/api/chat", json={"user_id": "u6", "message": "how much should I budget for SIP?"})
    session_id = r.json()["session_id"]
    api_client.post("/api/chat", json={"user_id": "u6", "session_id": session_id, "decision": "confirm"})

    r2 = api_client.get("/api/plan/u6")
    assert r2.status_code == 200
    body = r2.json()
    assert body["intent"] == "budget_advice"
    assert body["confirmed"] is True


def test_get_plan_returns_null_when_no_plan_exists(api_client):
    r = api_client.get("/api/plan/nobody_yet")
    assert r.status_code == 200
    assert r.json() is None


def test_get_transactions_endpoint(api_client):
    api_client.post("/api/expense", json={"user_id": "u7", "message": "spent 500 on groceries"})
    r = api_client.get("/api/transactions/u7")
    assert r.status_code == 200
    txs = r.json()
    assert len(txs) == 1
    assert txs[0]["category"] == "groceries"
    assert txs[0]["amount"] == 500


def test_get_transactions_empty_for_new_user(api_client):
    r = api_client.get("/api/transactions/nobody_yet")
    assert r.status_code == 200
    assert r.json() == []
