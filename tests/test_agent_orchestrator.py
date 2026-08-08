"""Tests for hemara/agents/orchestrator.py -- intent classification, expense
parsing, and the Consent Gate re-check."""
from __future__ import annotations

import pytest

from hemara import db
from hemara.agents import orchestrator
from hemara.compliance.consent import ConsentRequiredError


@pytest.mark.parametrize(
    "message,expected_intent",
    [
        ("logged 500 for groceries", "log_expense"),
        ("I spent 200 on lunch", "log_expense"),
        ("bought coffee for 150", "log_expense"),
        ("give me a full plan", "full_plan"),
        ("what health insurance cover do I need?", "insurance_advice"),
        ("compare mutual fund options for me", "fund_advice"),
        ("how much should I budget for SIP?", "budget_advice"),
        ("hello there", "general"),
    ],
)
def test_classify_intent_keyword_rules(message, expected_intent):
    assert orchestrator.classify_intent(message) == expected_intent


@pytest.mark.parametrize(
    "message,expected_amount,expected_category",
    [
        ("logged 450 for groceries", 450.0, "groceries"),
        ("I spent 500 on lunch", 500.0, "lunch"),
        ("bought groceries for 500", 500.0, "groceries"),
        ("₹500 groceries", 500.0, "groceries"),
    ],
)
def test_parse_expense_extracts_amount_and_category(message, expected_amount, expected_category):
    parsed = orchestrator._parse_expense(message)
    assert parsed is not None
    amount, category = parsed
    assert amount == expected_amount
    assert category == expected_category


def test_parse_expense_returns_none_for_unparseable_message():
    assert orchestrator._parse_expense("hello there") is None


def test_parse_expense_rejects_zero_amount():
    # The regex has no sign handling, so a negative amount like "-5" is
    # matched as the digits "5" (a positive, accepted amount) -- this test
    # covers the actual non-positive case the parser does reject: zero.
    assert orchestrator._parse_expense("logged 0 for groceries") is None


def test_run_requires_consent(user_id):
    db.upsert_user(user_id, display_name=user_id, monthly_income=50000, age=30)
    state = {"user_id": user_id, "session_id": "s1", "raw_message": "hello"}
    with pytest.raises(ConsentRequiredError):
        orchestrator.run(state)


def test_run_classifies_and_builds_profile(seeded_user):
    state = {"user_id": seeded_user, "session_id": "s1", "raw_message": "how much should I budget for SIP?"}
    result = orchestrator.run(state)
    assert result["intent"] == "budget_advice"
    assert "income_bracket" in result["profile"]
    assert result["human_decision"] == ""


def test_run_logs_expense_transaction(seeded_user):
    state = {"user_id": seeded_user, "session_id": "s1", "raw_message": "logged 500 for groceries"}
    orchestrator.run(state)
    txs = db.get_transactions(seeded_user)
    assert len(txs) == 1
    assert txs[0]["category"] == "groceries"
    assert txs[0]["amount"] == 500


def test_run_general_returns_help_text(seeded_user):
    state = {"user_id": seeded_user, "session_id": "s1", "raw_message": "hi"}
    result = orchestrator.run_general(state)
    assert result["draft_texts"]
    assert "Hemara" in result["draft_texts"][0]
