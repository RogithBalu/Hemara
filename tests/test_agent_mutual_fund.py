"""Tests for hemara/agents/mutual_fund.py -- the Mutual Fund Analyst Agent.

`mfapi_client._fetch_live` is monkeypatched to always miss so every test
deterministically exercises the bundled offline sample cache instead of
depending on network availability/flakiness.
"""
from __future__ import annotations

import pytest

from hemara.agents import mutual_fund
from hemara.data import mfapi_client


@pytest.fixture(autouse=True)
def force_offline_nav_data(monkeypatch):
    monkeypatch.setattr(mfapi_client, "_fetch_live", lambda scheme_code: None)


def test_mutual_fund_compares_three_categories(seeded_user):
    state = {
        "user_id": seeded_user,
        "profile": {"risk_appetite": "moderate"},
        "budget_result": {"suggested_sip_range": [5000, 10000]},
    }
    result = mutual_fund.run(state)
    fund = result["fund_result"]
    assert fund["highlighted_category"] == "Flexi Cap"
    categories = {c["category"] for c in fund["comparisons"]}
    assert categories == {"Debt", "Flexi Cap", "Small Cap"}
    assert fund["sip_amount_used"] == 10000
    assert result["draft_texts"]


@pytest.mark.parametrize(
    "risk_appetite,expected_category",
    [("low", "Debt"), ("moderate", "Flexi Cap"), ("high", "Small Cap")],
)
def test_mutual_fund_highlights_category_by_risk(seeded_user, risk_appetite, expected_category):
    state = {
        "user_id": seeded_user,
        "profile": {"risk_appetite": risk_appetite},
        "budget_result": {"suggested_sip_range": [5000, 10000]},
    }
    result = mutual_fund.run(state)
    assert result["fund_result"]["highlighted_category"] == expected_category


def test_mutual_fund_never_says_buy(seeded_user):
    state = {
        "user_id": seeded_user,
        "profile": {"risk_appetite": "moderate"},
        "budget_result": {"suggested_sip_range": [5000, 10000]},
    }
    result = mutual_fund.run(state)
    draft = result["draft_texts"][0].lower()
    assert "you should invest" not in draft
    assert "best fund" not in draft


def test_mutual_fund_defaults_sip_amount_when_no_budget_result(seeded_user):
    state = {"user_id": seeded_user, "profile": {"risk_appetite": "moderate"}}
    result = mutual_fund.run(state)
    assert result["fund_result"]["sip_amount_used"] == 5000
