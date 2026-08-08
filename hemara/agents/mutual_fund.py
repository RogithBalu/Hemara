"""Mutual Fund Analyst Agent — see fintech_app_roadmap_v3.md Section 4.

Filters and compares funds by category, risk, and historical NAV. Reports
comparisons; never says "buy this one" (and even if the LLM phrasing pass
drifted that way, the Compliance Wrapper rewrites it before it reaches the
user — see hemara/compliance/wrapper.py). All the math (returns, illustrative
SIP backtest) is plain arithmetic on data already fetched — see
hemara/data/mfapi_client.py.
"""
from __future__ import annotations

from hemara.compliance.audit import log_event
from hemara.data import mfapi_client
from hemara.llm import llm
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("agents.mutual_fund")

_COMPARISON_CATEGORIES = ["Debt", "Flexi Cap", "Small Cap"]
_RISK_TO_CATEGORY = {"low": "Debt", "moderate": "Flexi Cap", "high": "Small Cap"}

_SYSTEM_PROMPT = (
    "You are the Mutual Fund comparison writer inside Hemara, a personal-finance "
    "education tool. Write ONE short paragraph (3-5 sentences) comparing the given "
    "fund categories. Rules: NEVER say 'buy', 'you should invest in', or name one "
    "fund as 'the best' — present figures side by side as a comparison only; make "
    "clear historical returns are illustrative and not a guarantee of future returns; "
    "plain language, no bullet points."
)


def run(state: HemaraState) -> dict:
    user_id = state["user_id"]
    profile = state.get("profile", {})
    risk_appetite = profile.get("risk_appetite", "moderate")

    budget = state.get("budget_result") or {}
    sip_amount = (budget.get("suggested_sip_range") or [5000, 5000])[1] or 5000

    comparisons = []
    for category in _COMPARISON_CATEGORIES:
        fund = mfapi_client.get_fund_for_category(category)
        return_pct = mfapi_client.compute_return_percent(fund["nav_history"])
        projection = mfapi_client.project_sip(sip_amount, fund["nav_history"])
        comparisons.append(
            {
                "category": category,
                "scheme_name": fund["scheme_name"],
                "fund_house": fund["fund_house"],
                "source": fund["source"],
                "period_return_percent": return_pct,
                "illustrative_sip_projection": projection,
            }
        )

    highlighted = _RISK_TO_CATEGORY.get(risk_appetite, "Flexi Cap")
    result = {
        "sip_amount_used": sip_amount,
        "risk_appetite": risk_appetite,
        "highlighted_category": highlighted,
        "comparisons": comparisons,
    }

    lines = "; ".join(
        f"{c['category']} ({c['scheme_name']}): {c['period_return_percent']}% over the tracked period, "
        f"illustrative SIP of Rs.{sip_amount:,.0f}/mo would show Rs.{c['illustrative_sip_projection']['current_value']:,.0f} "
        f"(invested Rs.{c['illustrative_sip_projection']['invested']:,.0f})"
        for c in comparisons
    )
    user_prompt = (
        f"Risk appetite on file: {risk_appetite}. Category typically associated with that risk "
        f"appetite: {highlighted}. Comparison data: {lines}."
    )
    generated = llm.complete(system=_SYSTEM_PROMPT, user=user_prompt, effort="low", max_tokens=260)
    draft = generated or (
        f"For comparison, here is how a {sip_amount:,.0f}/month illustrative SIP would have tracked across "
        f"three fund categories over the available history: {lines}. Your stated risk appetite ({risk_appetite}) "
        f"is typically associated with the {highlighted} category, shown here alongside the others for context, "
        f"not as a recommendation. Past performance is not a guarantee of future returns."
    )

    log_event(
        user_id,
        "mutual_fund",
        "fund_comparison_built",
        input_summary=user_prompt,
        output_summary=draft,
        reasoning_summary=f"categories={_COMPARISON_CATEGORIES}, sip_amount_used={sip_amount}",
    )

    return {
        "fund_result": result,
        "draft_texts": [draft],
        "reasoning_trace": [
            {
                "node": "mutual_fund",
                "summary": f"Compared {', '.join(_COMPARISON_CATEGORIES)} at an illustrative Rs.{sip_amount:,.0f}/mo SIP.",
            }
        ],
    }
