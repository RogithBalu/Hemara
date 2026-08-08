"""Data Minimizer — see fintech_app_roadmap_v3.md Section 3 / Component Reference.

Reduces raw user data to the smallest form useful to an agent *before* it is
placed in state["profile"], which is the only thing ever passed to the LLM
(hemara/llm.py). Exact salary, exact transaction notes, and raw health
condition free text never reach an external API call — only brackets,
category totals, and coded flags do.
"""
from __future__ import annotations

from typing import Any

from hemara.logging_setup import get_logger

logger = get_logger("compliance.minimizer")

_INCOME_BRACKETS = [
    (0, 25_000, "below ₹25,000/month"),
    (25_000, 50_000, "₹25,000–₹50,000/month"),
    (50_000, 100_000, "₹50,000–₹1,00,000/month"),
    (100_000, 200_000, "₹1,00,000–₹2,00,000/month"),
    (200_000, float("inf"), "above ₹2,00,000/month"),
]

_AGE_BRACKETS = [
    (0, 25, "18-25"),
    (25, 35, "26-35"),
    (35, 45, "36-45"),
    (45, 60, "46-60"),
    (60, 200, "60+"),
]


def _bracket(value: float, table: list[tuple[float, float, str]]) -> str:
    for low, high, label in table:
        if low <= value < high:
            return label
    return "unknown"


def income_bracket(monthly_income: float) -> str:
    return _bracket(monthly_income or 0, _INCOME_BRACKETS)


def age_bracket(age: int) -> str:
    return _bracket(age or 0, _AGE_BRACKETS)


def aggregate_expenses(transactions: list[dict[str, Any]]) -> dict[str, float]:
    """Category totals only — no raw transaction notes/descriptions survive this call."""
    totals: dict[str, float] = {}
    for tx in transactions:
        totals[tx["category"]] = totals.get(tx["category"], 0.0) + float(tx["amount"])
    return {k: round(v, 2) for k, v in totals.items()}


def minimize_profile(user: dict[str, Any], transactions: list[dict[str, Any]]) -> dict[str, Any]:
    """Builds the minimized profile placed in state['profile'].

    This is the ONLY representation of the user ever handed to a specialist
    agent or an LLM call — deterministic Python nodes may still read the raw
    DB row directly (e.g. Guardrail needs the exact emergency-fund balance
    for a threshold comparison), but nothing raw is forwarded externally.
    """
    expense_totals = aggregate_expenses(transactions)
    total_monthly_expense = round(sum(expense_totals.values()), 2)

    profile = {
        "income_bracket": income_bracket(user.get("monthly_income") or 0),
        "age_bracket": age_bracket(user.get("age") or 0),
        "dependents": user.get("dependents", 0),
        "risk_appetite": user.get("risk_appetite", "moderate"),
        "expense_categories": expense_totals,
        "total_monthly_expense": total_monthly_expense,
        "has_health_conditions": bool(user.get("health_conditions") not in (None, "", "[]")),
        "existing_cover_lakh": user.get("existing_cover_lakh", 0),
    }
    logger.debug("Minimized profile for user=%s -> %s", user.get("user_id"), profile)
    return profile
