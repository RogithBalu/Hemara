"""Tests for hemara/agents/guardrail.py -- warnings vs. hard blocks."""
from __future__ import annotations

from hemara import db
from hemara.agents import guardrail


def test_guardrail_passes_clean_budget_result(seeded_user):
    db.upsert_user(seeded_user, emergency_fund=100000)  # well above 3-month target
    state = {
        "user_id": seeded_user,
        "budget_result": {"total_monthly_expense": 1000, "disposable_income": 5000},
    }
    result = guardrail.run(state)
    assert result["guardrail_block"] is False
    assert result["guardrail_passed"] is True


def test_guardrail_warns_on_low_emergency_fund(seeded_user):
    db.upsert_user(seeded_user, emergency_fund=0)
    state = {
        "user_id": seeded_user,
        "budget_result": {"total_monthly_expense": 10000, "disposable_income": 40000},
    }
    result = guardrail.run(state)
    assert result["guardrail_block"] is False
    assert any("emergency_fund_below" in f for f in result["guardrail_flags"])


def test_guardrail_warns_on_prescriptive_language():
    state = {
        "user_id": "u",
        "draft_texts": ["You should invest in this fund."],
    }
    result = guardrail.run(state)
    assert any("prescriptive_language" in f for f in result["guardrail_flags"])


def test_guardrail_warns_on_unsafe_claim_language():
    state = {"user_id": "u", "draft_texts": ["This offers guaranteed returns."]}
    result = guardrail.run(state)
    assert any("unsafe_claim_language" in f for f in result["guardrail_flags"])


def test_guardrail_hard_blocks_missing_income(user_id):
    db.upsert_user(user_id, display_name=user_id, monthly_income=0, age=30)
    state = {
        "user_id": user_id,
        "budget_result": {"total_monthly_expense": 0, "disposable_income": 0},
    }
    result = guardrail.run(state)
    assert result["guardrail_block"] is True
    assert "missing_required_profile_data" in result["guardrail_block_reason"]


def test_guardrail_hard_blocks_missing_age(user_id):
    db.upsert_user(user_id, display_name=user_id, monthly_income=50000, age=0)
    state = {
        "user_id": user_id,
        "insurance_result": {"gap_lakh": 5, "eligible_plan_count": 1, "recommended_premium_annual": 4000},
    }
    result = guardrail.run(state)
    assert result["guardrail_block"] is True
    assert "no valid age on file" in result["guardrail_block_reason"]


def test_guardrail_hard_blocks_negative_disposable_income(seeded_user):
    state = {
        "user_id": seeded_user,
        "budget_result": {"total_monthly_expense": 100, "disposable_income": -50},
    }
    result = guardrail.run(state)
    assert result["guardrail_block"] is True
    assert "negative" in result["guardrail_block_reason"]


def test_guardrail_hard_blocks_premium_with_no_eligible_plans(seeded_user):
    state = {
        "user_id": seeded_user,
        "insurance_result": {"gap_lakh": 5, "eligible_plan_count": 0, "recommended_premium_annual": 4000},
    }
    result = guardrail.run(state)
    assert result["guardrail_block"] is True
    assert "unsuitable_recommendation" in result["guardrail_block_reason"]


def test_guardrail_hard_blocks_risk_category_mismatch(seeded_user):
    state = {
        "user_id": seeded_user,
        "fund_result": {"risk_appetite": "high", "highlighted_category": "Debt", "comparisons": []},
    }
    result = guardrail.run(state)
    assert result["guardrail_block"] is True
    assert "excessive_risk" in result["guardrail_block_reason"]


def test_guardrail_hard_blocks_negative_reconciliation_remainder(seeded_user):
    state = {
        "user_id": seeded_user,
        "reconciliation_result": {"remaining_monthly": -100},
    }
    result = guardrail.run(state)
    assert result["guardrail_block"] is True
