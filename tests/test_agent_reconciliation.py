"""Tests for hemara/agents/reconciliation.py -- the Reconciliation Agent."""
from __future__ import annotations

from hemara.agents import reconciliation


def test_reconciliation_fits_within_disposable_income(seeded_user):
    state = {
        "user_id": seeded_user,
        "budget_result": {"disposable_income": 50000, "suggested_sip_range": [5000, 10000]},
        "insurance_result": {"recommended_premium_annual": 6000},  # 500/month
    }
    result = reconciliation.run(state)
    rec = result["reconciliation_result"]
    assert rec["status"] == "fits"
    assert rec["sip_monthly"] == 10000
    assert rec["insurance_monthly"] == 500
    assert rec["remaining_monthly"] == 50000 - 10000 - 500


def test_reconciliation_prioritizes_insurance_when_over_budget(seeded_user):
    state = {
        "user_id": seeded_user,
        "budget_result": {"disposable_income": 1000, "suggested_sip_range": [500, 900]},
        "insurance_result": {"recommended_premium_annual": 12000},  # 1000/month
    }
    result = reconciliation.run(state)
    rec = result["reconciliation_result"]
    assert rec["status"] == "reconciled"
    assert rec["insurance_monthly"] == 1000  # capped at disposable income
    assert rec["sip_monthly"] == 0
    assert rec["remaining_monthly"] == 0


def test_reconciliation_skips_when_missing_inputs(seeded_user):
    state = {"user_id": seeded_user, "budget_result": None, "insurance_result": None}
    result = reconciliation.run(state)
    assert "reconciliation_result" not in result
    assert "Skipped" in result["reasoning_trace"][0]["summary"]
