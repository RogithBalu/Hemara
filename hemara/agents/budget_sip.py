"""Budget & SIP Agent — see fintech_app_roadmap_v3.md Section 4.

Computes disposable income and a suggested SIP *percentage/range*, not a
directive amount to invest — deliberately deterministic Python arithmetic,
never delegated to the LLM (see hemara/llm.py's module docstring for why).
The LLM, if available, is only used to phrase the explanation in prose.
"""
from __future__ import annotations

from hemara import db
from hemara.compliance.audit import log_event
from hemara.config import DEFAULT_SIP_PERCENT_RANGE
from hemara.compliance.minimizer import aggregate_expenses
from hemara.llm import llm
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("agents.budget_sip")

_SYSTEM_PROMPT = (
    "You are the Budget & SIP explanation writer inside Hemara, a personal-finance "
    "education tool. Write ONE short paragraph (3-4 sentences) explaining a budget "
    "calculation to the user. Rules: never say 'you should invest' or give a directive "
    "instruction; present the SIP range as informational, not a recommendation; do not "
    "invent numbers beyond what is given; plain language, no bullet points."
)


def run(state: HemaraState) -> dict:
    user_id = state["user_id"]
    user = db.get_user(user_id) or {}
    transactions = db.get_transactions(user_id)

    monthly_income = float(user.get("monthly_income") or 0)
    expense_totals = aggregate_expenses(transactions)
    total_expense = round(sum(expense_totals.values()), 2)
    disposable_income = round(max(monthly_income - total_expense, 0), 2)

    low_pct, high_pct = DEFAULT_SIP_PERCENT_RANGE
    sip_low = round(disposable_income * low_pct, 2)
    sip_high = round(disposable_income * high_pct, 2)

    result = {
        "monthly_income": monthly_income,
        "total_monthly_expense": total_expense,
        "disposable_income": disposable_income,
        "suggested_sip_range": [sip_low, sip_high],
        "rule": f"{int(low_pct * 100)}-{int(high_pct * 100)}% of disposable income (informational range)",
    }

    profile = state.get("profile", {})
    user_prompt = (
        f"Income bracket: {profile.get('income_bracket')}. "
        f"Total monthly expenses: roughly Rs.{total_expense:,.0f}. "
        f"Disposable income: roughly Rs.{disposable_income:,.0f}. "
        f"Informational SIP range ({result['rule']}): Rs.{sip_low:,.0f} to Rs.{sip_high:,.0f} per month."
    )
    generated = llm.complete(system=_SYSTEM_PROMPT, user=user_prompt, effort="low", max_tokens=220)
    draft = generated or (
        f"Based on an income in the {profile.get('income_bracket', 'stated')} range and monthly expenses "
        f"of about Rs.{total_expense:,.0f}, disposable income comes to roughly Rs.{disposable_income:,.0f}. "
        f"A commonly referenced range for SIP allocation is {result['rule']}, which here works out to "
        f"about Rs.{sip_low:,.0f}-Rs.{sip_high:,.0f} per month. This is an illustrative range, not a "
        f"specific amount you are being told to invest."
    )

    log_event(
        user_id,
        "budget_sip",
        "budget_computed",
        input_summary=user_prompt,
        output_summary=draft,
        reasoning_summary=f"disposable_income={disposable_income}, rule={result['rule']}",
    )

    return {
        "budget_result": result,
        "draft_texts": [draft],
        "reasoning_trace": [
            {
                "node": "budget_sip",
                "summary": (
                    f"disposable income ~Rs.{disposable_income:,.0f} -> informational SIP range "
                    f"Rs.{sip_low:,.0f}-Rs.{sip_high:,.0f} ({result['rule']})"
                ),
            }
        ],
    }
