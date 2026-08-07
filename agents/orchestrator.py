"""Orchestrator (Supervisor) Agent — see fintech_app_roadmap_v3.md Section 4.

Classifies the user's message into an intent and routes the graph
accordingly (routing functions live in hemara/graph.py, which reads
state["intent"]). Also the entry point that enforces "no agent runs before
consent is on record" — it re-checks consent even though the CLI already
gated on it, as defense-in-depth per the compliance-by-design architecture.

Intent classification here is deterministic keyword matching, not an LLM
call: the roster of intents is small and fixed, and a wrong deterministic
route is easy to reason about and fix. Nothing about the user's raw data
is minimized before this point because nothing here leaves the process.
"""
from __future__ import annotations

import re

from hemara import db
from hemara.compliance.audit import log_event
from hemara.compliance.consent import require_consent
from hemara.compliance.minimizer import minimize_profile
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("agents.orchestrator")

_INTENT_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("log_expense", ("logged", "log expense", "i spent", "spent ₹", "paid ₹", "spent rs")),
    ("full_plan", ("full plan", "complete plan", "everything", "sip and insurance", "plan for me", "whole plan")),
    ("insurance_advice", ("insurance", "health cover", "policy", "medical cover")),
    ("fund_advice", ("mutual fund", "fund", "invest in", "sip options")),
    ("budget_advice", ("budget", "sip", "disposable income", "how much should i save", "save")),
]

# Deterministic parser for structured expense-logging messages, e.g.
# "logged 450 for groceries" / "i spent 500 on dining". No LLM involved --
# this is the only place raw expense text is parsed, and it never leaves
# the process (see hemara/compliance/minimizer.py for what DOES leave it).
_EXPENSE_PATTERN = re.compile(
    r"(\d+(?:\.\d+)?)\s*(?:rs\.?|inr|rupees|₹)?\s*(?:for|on|towards)\s+([a-zA-Z][\w\s]*)", re.I
)


def classify_intent(message: str) -> str:
    text = (message or "").lower()
    for intent, keywords in _INTENT_KEYWORDS:
        if any(kw in text for kw in keywords):
            return intent
    return "general"


def _parse_expense(message: str) -> tuple[float, str] | None:
    match = _EXPENSE_PATTERN.search(message or "")
    if not match:
        return None
    amount = float(match.group(1))
    category = re.sub(r"[^\w\s]", "", match.group(2)).strip().lower() or "uncategorized"
    return amount, category


def run(state: HemaraState) -> dict:
    user_id = state["user_id"]
    require_consent(user_id)  # defense-in-depth; CLI already gates this before invoking the graph

    user = db.get_user(user_id)
    transactions = db.get_transactions(user_id)
    profile = minimize_profile(user or {}, transactions)

    intent = classify_intent(state.get("raw_message", ""))

    log_event(
        user_id,
        "orchestrator",
        "intent_classified",
        input_summary=state.get("raw_message", ""),
        output_summary=f"intent={intent}",
        reasoning_summary="Deterministic keyword classification over the raw message",
    )

    if intent == "log_expense":
        parsed = _parse_expense(state.get("raw_message", ""))
        if parsed:
            amount, category = parsed
            db.add_transaction(user_id, category, amount, note=state.get("raw_message", ""))
            log_event(
                user_id,
                "orchestrator",
                "expense_logged",
                input_summary=state.get("raw_message", ""),
                output_summary=f"category={category}, amount={amount}",
                reasoning_summary="Deterministic regex parse of the structured log message; no LLM involved",
            )
            # Re-minimize the profile now that the new transaction exists,
            # so anything downstream sees an up-to-date expense total.
            profile = minimize_profile(user or {}, db.get_transactions(user_id))

    return {
        "intent": intent,
        "profile": profile,
        "guardrail_flags": [],
        "disclaimers": [],
        "human_decision": "",
        "reasoning_trace": [
            {"node": "orchestrator", "summary": f"Classified intent as '{intent}' and built a minimized profile."}
        ],
    }


def run_general(state: HemaraState) -> dict:
    """Handles the 'general' intent — a short informational reply with no
    recommendation, so it skips Guardrail and human confirmation entirely
    (see route_after_orchestrator / route_after_compliance in graph.py)."""
    text = (
        "Hemara can help with three things right now: a budget/SIP estimate, "
        "a mutual fund category comparison, or a health insurance coverage-gap "
        "estimate — try asking about one of those, or say \"full plan\" for all three. "
        "You can also log an expense, e.g. \"logged 500 for groceries\"."
    )
    log_event(state["user_id"], "orchestrator.general", "general_reply", output_summary=text)
    return {
        "draft_texts": [text],
        "reasoning_trace": [{"node": "general_response", "summary": "No specific intent matched; sent the help message."}],
    }
