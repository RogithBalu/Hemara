"""Reconciliation Agent — see fintech_app_roadmap_v3.md Section 4 and v2's
"Reconciliation Agent" addition.

Negotiates the split of disposable income between the SIP allocation
(Budget & SIP Agent) and the insurance premium (Insurance Advisor Agent)
when both are present in the same turn (the "full_plan" intent) and
together they exceed disposable income. Deterministic, rule-based — this is
what makes the graph a genuine negotiation between agents rather than a
straight pipeline where each one greedily assumes it gets the full budget
(see fintech_app_roadmap_v2.md's rationale for this agent).
"""
from __future__ import annotations

from hemara.compliance.audit import log_event
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("agents.reconciliation")


def run(state: HemaraState) -> dict:
    user_id = state["user_id"]
    budget = state.get("budget_result")
    insurance = state.get("insurance_result")

    if not budget or not insurance:
        # Nothing to reconcile on this path; should not normally happen given
        # graph.py only routes here for the full_plan intent.
        return {"reasoning_trace": [{"node": "reconciliation", "summary": "Skipped: missing budget or insurance result."}]}

    disposable = budget["disposable_income"]
    sip_high = budget["suggested_sip_range"][1]
    annual_premium = insurance["recommended_premium_annual"]
    monthly_premium = round(annual_premium / 12, 2)
    total_ask = round(sip_high + monthly_premium, 2)

    if total_ask <= disposable:
        result = {
            "status": "fits",
            "sip_monthly": sip_high,
            "insurance_monthly": monthly_premium,
            "remaining_monthly": round(disposable - total_ask, 2),
            "note": "Both the informational SIP range and the illustrative insurance premium fit within disposable income.",
        }
    else:
        # Protection-first negotiation: the insurance premium (a fixed,
        # near-term obligation) is prioritized up to its full monthly cost,
        # capped at disposable income; whatever remains goes to the SIP range.
        insurance_monthly = round(min(monthly_premium, disposable), 2)
        remaining_for_sip = round(max(disposable - insurance_monthly, 0), 2)
        sip_final = round(min(sip_high, remaining_for_sip), 2)
        result = {
            "status": "reconciled",
            "sip_monthly": sip_final,
            "insurance_monthly": insurance_monthly,
            "remaining_monthly": round(disposable - insurance_monthly - sip_final, 2),
            "note": (
                "Disposable income could not cover both the full SIP range and the illustrative "
                "insurance premium, so the insurance premium was prioritized as a near-term protection "
                "cost and the SIP allocation was reduced to fit what remained."
            ),
        }

    log_event(
        user_id,
        "reconciliation",
        f"reconciliation_{result['status']}",
        input_summary=f"disposable={disposable}, sip_high={sip_high}, monthly_premium={monthly_premium}",
        output_summary=str(result),
        reasoning_summary=result["note"],
    )

    draft_addendum = (
        f"Combining both suggestions against your disposable income: {result['note']} "
        f"Informational monthly split shown here -- SIP Rs.{result['sip_monthly']:,.0f}, "
        f"insurance premium Rs.{result['insurance_monthly']:,.0f}."
    )

    return {
        "reconciliation_result": result,
        "draft_texts": [draft_addendum],
        "reasoning_trace": [{"node": "reconciliation", "summary": result["note"]}],
    }
