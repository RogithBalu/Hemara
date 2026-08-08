"""Guardrail Agent — see fintech_app_roadmap_v3.md Section 4 (expanded scope
from v2).

Everything here is deterministic (no LLM) and falls into two tiers:

1. WARNINGS (soft) — surfaced to the user alongside the recommendation, but
   do not stop the turn: emergency fund below target, prescriptive language
   caught before the Compliance Wrapper rewrites it, unsafe absolute-return
   phrasing caught before rewrite. These are defense-in-depth: the Wrapper
   independently rewrites/handles the underlying text either way.

2. HARD BLOCKS (guardrail_block=True) — the recommendation does not reach
   Compliance/human-confirm/save at all (see the routing in hemara/graph.py):
   missing profile data the calculation depended on, an invalid/nonsensical
   calculated number, or a defensive re-check of the risk<->category mapping
   / insurance eligibility math failing its own invariant. These indicate the
   *numbers themselves* can't be trusted, which prescriptive-language
   rewriting cannot fix.

Returns a structured result (guardrail_passed, guardrail_block, warnings,
reason) in addition to the flags list already consumed by graph.py/cli.py.
"""
from __future__ import annotations

import math
from typing import Any

from hemara import db
from hemara.compliance.audit import log_event
from hemara.compliance.wrapper import detect_prescriptive_language
from hemara.config import EMERGENCY_FUND_MONTHS
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("agents.guardrail")

_UNSAFE_CLAIM_PHRASES = (
    "guaranteed return",
    "guaranteed returns",
    "risk-free investment",
    "risk free investment",
    "no risk",
    "100% safe",
    "best investment for everyone",
)

_RISK_TO_CATEGORY = {"low": "Debt", "moderate": "Flexi Cap", "high": "Small Cap"}


def _is_bad_number(value: Any) -> bool:
    try:
        f = float(value)
    except (TypeError, ValueError):
        return True
    return math.isnan(f) or math.isinf(f)


def run(state: HemaraState) -> dict:
    user_id = state["user_id"]
    user = db.get_user(user_id) or {}

    warnings: list[str] = []
    block_reasons: list[str] = []

    budget = state.get("budget_result")
    fund = state.get("fund_result")
    insurance = state.get("insurance_result")
    reconciliation = state.get("reconciliation_result")

    # --- warning: emergency fund below target (existing check) ---
    if budget:
        total_expense = budget.get("total_monthly_expense", 0)
        emergency_fund = float(user.get("emergency_fund") or 0)
        required = EMERGENCY_FUND_MONTHS * total_expense
        if total_expense > 0 and emergency_fund < required:
            warnings.append(
                f"emergency_fund_below_{EMERGENCY_FUND_MONTHS}_months "
                f"(have Rs.{emergency_fund:,.0f}, target Rs.{required:,.0f})"
            )

    # --- warning: prescriptive / unsafe-claim language in the draft ---
    draft = "\n\n".join(state.get("draft_texts", []))
    prescriptive_hits = detect_prescriptive_language(draft)
    if prescriptive_hits:
        warnings.append("prescriptive_language_flagged_for_rewrite:" + ",".join(prescriptive_hits))

    lowered_draft = draft.lower()
    unsafe_claim_hits = [p for p in _UNSAFE_CLAIM_PHRASES if p in lowered_draft]
    if unsafe_claim_hits:
        warnings.append("unsafe_claim_language_flagged_for_rewrite:" + ",".join(unsafe_claim_hits))

    # --- hard block: missing profile data the calculation depended on ---
    if budget is not None and float(user.get("monthly_income") or 0) <= 0:
        block_reasons.append(
            "missing_required_profile_data: no monthly_income on file, so disposable income "
            "and the SIP range cannot be trusted"
        )
    if insurance is not None and int(user.get("age") or 0) <= 0:
        block_reasons.append(
            "missing_required_profile_data: no valid age on file, so the coverage-gap estimate "
            "and plan eligibility filter cannot be trusted"
        )

    # --- hard block: invalid / nonsensical calculated numbers ---
    if budget is not None:
        for field in ("total_monthly_expense", "disposable_income"):
            if _is_bad_number(budget.get(field)):
                block_reasons.append(f"invalid_calculation: budget_result.{field} is not a valid number")
        if budget.get("disposable_income", 0) < 0:
            block_reasons.append("invalid_calculation: disposable_income computed as negative")
    if insurance is not None:
        if _is_bad_number(insurance.get("gap_lakh")):
            block_reasons.append("invalid_calculation: insurance gap_lakh is not a valid number")
        elif insurance.get("gap_lakh", 0) < 0:
            block_reasons.append("invalid_calculation: insurance coverage gap computed as negative")
        # unsuitable recommendation: a premium quoted with no eligible plan behind it
        if insurance.get("eligible_plan_count", 0) == 0 and insurance.get("recommended_premium_annual", 0) > 0:
            block_reasons.append(
                "unsuitable_recommendation: a premium figure was produced with zero eligible sample plans"
            )
    if fund is not None:
        for c in fund.get("comparisons", []):
            if _is_bad_number(c.get("period_return_percent")):
                block_reasons.append(f"invalid_calculation: {c.get('category')} return percent is not a valid number")
        # defensive re-check of the deterministic risk->category mapping (mutual_fund.py
        # already enforces this; this re-validates rather than trusts it silently)
        expected = _RISK_TO_CATEGORY.get(fund.get("risk_appetite"), "Flexi Cap")
        if fund.get("highlighted_category") != expected:
            block_reasons.append(
                "excessive_risk: highlighted fund category does not match the user's stated risk "
                f"appetite (expected {expected}, got {fund.get('highlighted_category')})"
            )
    if reconciliation is not None and reconciliation.get("remaining_monthly", 0) < 0:
        block_reasons.append("invalid_calculation: reconciliation left a negative remaining monthly amount")

    guardrail_block = bool(block_reasons)
    reason = "; ".join(block_reasons)

    log_event(
        user_id,
        "guardrail",
        "guardrail_blocked" if guardrail_block else "guardrail_checked",
        input_summary=draft,
        output_summary=f"warnings={warnings} block_reasons={block_reasons}",
        reasoning_summary=f"emergency_fund_months_required={EMERGENCY_FUND_MONTHS}",
    )

    if guardrail_block:
        trace_summary = f"BLOCKED before reaching the user: {reason}"
    elif warnings:
        trace_summary = f"Guardrail warnings (non-blocking): {'; '.join(warnings)}"
    else:
        trace_summary = "Guardrail checks passed with no warnings."

    return {
        "guardrail_flags": warnings,
        "guardrail_block": guardrail_block,
        "guardrail_passed": not guardrail_block,
        "guardrail_block_reason": reason,
        "reasoning_trace": [{"node": "guardrail", "summary": trace_summary}],
    }
