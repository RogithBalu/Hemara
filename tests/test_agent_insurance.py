"""Tests for hemara/agents/insurance.py -- the Insurance Advisor Agent."""
from __future__ import annotations

from hemara.agents import insurance


def test_insurance_computes_gap_and_eligible_plans(seeded_user):
    state = {
        "user_id": seeded_user,
        "profile": {"dependents": 1, "age_bracket": "26-35", "has_health_conditions": False},
    }
    result = insurance.run(state)
    ins = result["insurance_result"]
    assert ins["needed_cover_lakh"] == 10  # 5 base + 5 * 1 dependent
    assert ins["existing_cover_lakh"] == 3  # seeded profile
    assert ins["gap_lakh"] == 7
    assert ins["eligible_plan_count"] >= 0
    assert result["draft_texts"]


def test_insurance_cover_need_capped_at_30_lakh(seeded_user):
    state = {
        "user_id": seeded_user,
        "profile": {"dependents": 10, "age_bracket": "26-35", "has_health_conditions": False},
    }
    result = insurance.run(state)
    assert result["insurance_result"]["needed_cover_lakh"] == 30


def test_insurance_gap_never_negative(user_id):
    from hemara import db

    db.upsert_user(user_id, display_name=user_id, age=30, existing_cover_lakh=100)
    state = {
        "user_id": user_id,
        "profile": {"dependents": 0, "age_bracket": "26-35", "has_health_conditions": False},
    }
    result = insurance.run(state)
    assert result["insurance_result"]["gap_lakh"] == 0


def test_insurance_never_names_one_plan_to_buy(seeded_user):
    state = {
        "user_id": seeded_user,
        "profile": {"dependents": 1, "age_bracket": "26-35", "has_health_conditions": False},
    }
    result = insurance.run(state)
    draft = result["draft_texts"][0].lower()
    assert "buy this plan" not in draft
