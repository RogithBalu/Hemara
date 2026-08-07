"""Insurance Advisor Agent — see fintech_app_roadmap_v3.md Section 4.

Computes a coverage GAP between the user's self-reported existing coverage
and a computed need, using the synthetic plan dataset only (never a real
insurer or purchase link — see fintech_app_legal_issues.md Section 2). This
is framed as a gap calculator, not a "buy this plan" recommendation.
"""
from __future__ import annotations

import json

from hemara import db
from hemara.compliance.audit import log_event
from hemara.config import MOCK_INSURANCE_PATH
from hemara.llm import llm
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("agents.insurance")

_SYSTEM_PROMPT = (
    "You are the Insurance gap-calculator writer inside Hemara, a personal-finance "
    "education tool. Write ONE short paragraph (3-5 sentences) explaining a coverage "
    "gap estimate. Rules: NEVER say 'buy this plan' or name one plan as the one to "
    "purchase; present the synthetic sample plans as comparison context only; make "
    "clear these are illustrative synthetic plans, not real insurers; plain language."
)

_plans_cache: list[dict] | None = None


def _load_plans() -> list[dict]:
    global _plans_cache
    if _plans_cache is None:
        with open(MOCK_INSURANCE_PATH, encoding="utf-8") as f:
            _plans_cache = json.load(f)["plans"]
    return _plans_cache


def _estimate_needed_cover_lakh(dependents: int) -> float:
    # Simple, transparent heuristic for a microproject demo: a base of 5 lakh
    # plus 5 lakh per dependent, capped at 30 lakh. Documented, not hidden.
    return min(5 + 5 * dependents, 30)


def run(state: HemaraState) -> dict:
    user_id = state["user_id"]
    user = db.get_user(user_id) or {}
    profile = state.get("profile", {})

    age = int(user.get("age") or 30)
    dependents = int(profile.get("dependents") or 0)
    existing_cover = float(user.get("existing_cover_lakh") or 0)
    has_health_conditions = bool(profile.get("has_health_conditions"))

    needed_cover = _estimate_needed_cover_lakh(dependents)
    gap = round(max(needed_cover - existing_cover, 0), 2)

    plans = _load_plans()
    eligible = [
        p for p in plans
        if p["age_min"] <= age <= p["age_max"]
        and (p["accepts_pre_existing"] or not has_health_conditions)
        and (gap == 0 or p["cover_lakh"] >= gap)
    ]
    eligible.sort(key=lambda p: p["premium_annual"])
    top_plans = eligible[:3]

    result = {
        "age": age,
        "dependents": dependents,
        "needed_cover_lakh": needed_cover,
        "existing_cover_lakh": existing_cover,
        "gap_lakh": gap,
        "eligible_plan_count": len(eligible),
        "sample_plans": top_plans,
        "recommended_premium_annual": top_plans[0]["premium_annual"] if top_plans else 0,
    }

    sample_lines = "; ".join(
        f"{p['plan_name']} by {p['insurer']} ({p['type']}, {p['cover_lakh']}L cover, "
        f"Rs.{p['premium_annual']:,.0f}/yr)"
        for p in top_plans
    ) or "no eligible synthetic sample plans matched the inputs"
    user_prompt = (
        f"Age bracket: {profile.get('age_bracket')}. Dependents: {dependents}. "
        f"Estimated cover need: {needed_cover} lakh. Existing cover: {existing_cover} lakh. "
        f"Gap: {gap} lakh. Sample synthetic plans for comparison: {sample_lines}."
    )
    generated = llm.complete(system=_SYSTEM_PROMPT, user=user_prompt, effort="low", max_tokens=260)
    draft = generated or (
        f"Based on {dependents} stated dependent(s) and an age bracket of {profile.get('age_bracket')}, "
        f"a commonly used estimate for health cover need is about {needed_cover} lakh. You have {existing_cover} "
        f"lakh of existing cover on file, leaving an estimated gap of about {gap} lakh. For comparison, here are "
        f"synthetic sample plans (not real insurers, not purchasable): {sample_lines}."
    )

    log_event(
        user_id,
        "insurance",
        "coverage_gap_computed",
        input_summary=user_prompt,
        output_summary=draft,
        reasoning_summary=f"needed={needed_cover}L, existing={existing_cover}L, gap={gap}L",
    )

    return {
        "insurance_result": result,
        "draft_texts": [draft],
        "reasoning_trace": [
            {
                "node": "insurance",
                "summary": f"Coverage gap estimated at {gap} lakh (need {needed_cover}L vs existing {existing_cover}L).",
            }
        ],
    }
