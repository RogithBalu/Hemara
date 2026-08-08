"""Guardrail Agent — see fintech_app_roadmap_v3.md Section 4 (expanded scope
from v2).

Enforces two kinds of rules, both deterministic (no LLM):

1. Financial safety — flags SIP suggestions made without an adequate
   emergency fund (fintech_app_roadmap.md's original 50/30/20-style
   safety-first principle, formalized in v2/v3).
2. Compliance tone — scans the accumulated draft text for prescriptive
   language BEFORE it reaches the Compliance Wrapper, so a flagged draft is
   visible in the audit trail even though the Wrapper will also rewrite it
   independently (defense-in-depth, matching the architecture's "Guardrail
   Agent... rejecting any draft output that reads as a directive rather than
   informational before it reaches the Compliance Wrapper").
"""
from __future__ import annotations

from hemara import db
from hemara.compliance.audit import log_event
from hemara.compliance.wrapper import detect_prescriptive_language
from hemara.config import EMERGENCY_FUND_MONTHS
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("agents.guardrail")


def run(state: HemaraState) -> dict:
    user_id = state["user_id"]
    user = db.get_user(user_id) or {}
    flags: list[str] = []

    budget = state.get("budget_result")
    if budget:
        total_expense = budget.get("total_monthly_expense", 0)
        emergency_fund = float(user.get("emergency_fund") or 0)
        required = EMERGENCY_FUND_MONTHS * total_expense
        if total_expense > 0 and emergency_fund < required:
            flags.append(
                f"emergency_fund_below_{EMERGENCY_FUND_MONTHS}_months "
                f"(have Rs.{emergency_fund:,.0f}, target Rs.{required:,.0f})"
            )

    draft = "\n\n".join(state.get("draft_texts", []))
    prescriptive_hits = detect_prescriptive_language(draft)
    if prescriptive_hits:
        flags.append("prescriptive_language_flagged_for_rewrite:" + ",".join(prescriptive_hits))

    log_event(
        user_id,
        "guardrail",
        "guardrail_checked",
        input_summary=draft,
        output_summary=str(flags) or "no flags",
        reasoning_summary=f"emergency_fund_months_required={EMERGENCY_FUND_MONTHS}",
    )

    trace_summary = (
        f"Guardrail flags: {'; '.join(flags)}" if flags else "Guardrail checks passed with no flags."
    )
    return {
        "guardrail_flags": flags,
        "guardrail_block": False,  # MVP: flags are surfaced to the user, not hard blocks
        "reasoning_trace": [{"node": "guardrail", "summary": trace_summary}],
    }
