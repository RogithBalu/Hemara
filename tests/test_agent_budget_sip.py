"""Tests for hemara/agents/budget_sip.py -- the Budget & SIP Agent."""
from __future__ import annotations

from hemara import db
from hemara.agents import budget_sip
from hemara.compliance.minimizer import minimize_profile


def test_budget_sip_computes_disposable_income_and_range(seeded_user):
    db.add_transaction(seeded_user, "groceries", 10000)
    user = db.get_user(seeded_user)
    transactions = db.get_transactions(seeded_user)
    profile = minimize_profile(user, transactions)

    state = {"user_id": seeded_user, "profile": profile}
    result = budget_sip.run(state)

    budget = result["budget_result"]
    assert budget["monthly_income"] == 70000
    assert budget["total_monthly_expense"] == 10000
    assert budget["disposable_income"] == 60000
    low, high = budget["suggested_sip_range"]
    assert low == 6000  # 10% of disposable income
    assert high == 12000  # 20% of disposable income
    assert result["draft_texts"]
    assert "you should invest" not in result["draft_texts"][0].lower()


def test_budget_sip_handles_zero_income_gracefully(user_id):
    db.upsert_user(user_id, display_name=user_id, monthly_income=0, age=25)
    state = {"user_id": user_id, "profile": {"income_bracket": "unknown"}}
    result = budget_sip.run(state)
    budget = result["budget_result"]
    assert budget["disposable_income"] == 0
    assert budget["suggested_sip_range"] == [0, 0]


def test_budget_sip_disposable_income_never_negative(user_id):
    db.upsert_user(user_id, display_name=user_id, monthly_income=1000, age=25)
    db.add_transaction(user_id, "rent", 5000)
    state = {"user_id": user_id, "profile": {}}
    result = budget_sip.run(state)
    assert result["budget_result"]["disposable_income"] == 0
