"""Tests for hemara/compliance/minimizer.py -- the Data Minimizer."""
from __future__ import annotations

from hemara.compliance import minimizer


def test_income_bracket_boundaries():
    assert minimizer.income_bracket(10000) == "below ₹25,000/month"
    assert minimizer.income_bracket(25000) == "₹25,000–₹50,000/month"
    assert minimizer.income_bracket(75000) == "₹50,000–₹1,00,000/month"
    assert minimizer.income_bracket(150000) == "₹1,00,000–₹2,00,000/month"
    assert minimizer.income_bracket(250000) == "above ₹2,00,000/month"


def test_age_bracket_boundaries():
    assert minimizer.age_bracket(22) == "18-25"
    assert minimizer.age_bracket(30) == "26-35"
    assert minimizer.age_bracket(40) == "36-45"
    assert minimizer.age_bracket(50) == "46-60"
    assert minimizer.age_bracket(70) == "60+"


def test_aggregate_expenses_sums_by_category():
    transactions = [
        {"category": "groceries", "amount": 500},
        {"category": "groceries", "amount": 300},
        {"category": "lunch", "amount": 200},
    ]
    totals = minimizer.aggregate_expenses(transactions)
    assert totals == {"groceries": 800, "lunch": 200}


def test_aggregate_expenses_empty():
    assert minimizer.aggregate_expenses([]) == {}


def test_minimize_profile_never_leaks_exact_income_or_notes():
    user = {
        "monthly_income": 73000,
        "age": 29,
        "dependents": 2,
        "risk_appetite": "high",
        "health_conditions": "diabetes",
        "existing_cover_lakh": 5,
    }
    transactions = [{"category": "groceries", "amount": 500, "note": "very private note"}]
    profile = minimizer.minimize_profile(user, transactions)

    # exact income and raw notes must never appear in the minimized profile
    assert "73000" not in str(profile)
    assert "very private note" not in str(profile)
    assert profile["income_bracket"] == "₹50,000–₹1,00,000/month"
    assert profile["age_bracket"] == "26-35"
    assert profile["dependents"] == 2
    assert profile["risk_appetite"] == "high"
    assert profile["has_health_conditions"] is True
    assert profile["expense_categories"] == {"groceries": 500}


def test_minimize_profile_no_health_conditions():
    user = {"monthly_income": 50000, "age": 30, "health_conditions": "[]"}
    profile = minimizer.minimize_profile(user, [])
    assert profile["has_health_conditions"] is False
