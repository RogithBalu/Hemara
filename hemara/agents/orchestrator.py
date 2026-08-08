"""Orchestrator (Supervisor) Agent — see fintech_app_roadmap_v3.md Section 4.

Classifies the user's message into an intent and routes the graph
accordingly (routing functions live in hemara/graph.py, which reads
state["intent"]). Also the entry point that enforces "no agent runs before
consent is on record" — it re-checks consent even though the CLI already
gated on it, as defense-in-depth per the compliance-by-design architecture.

Intent classification is deterministic keyword matching FIRST (unchanged
design: the roster of intents is small and fixed, and a wrong deterministic
route is easy to reason about and fix). Only when no keyword rule matches
does an optional LLM classification pass run, strictly constrained to the
same fixed intent set and re-validated against it -- if the LLM is
unavailable, fails, or returns anything outside the fixed set, the intent
stays "general" rather than guessing. This keeps the deterministic routing
as the source of truth and only adds coverage for phrasing the keyword
rules genuinely miss (e.g. "how much should I invest?").
"""
from __future__ import annotations

import re

from hemara import db
from hemara.compliance.audit import log_event
from hemara.compliance.consent import require_consent
from hemara.compliance.minimizer import minimize_profile
from hemara.llm import llm
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("agents.orchestrator")

_VALID_INTENTS = ("log_expense", "budget_advice", "fund_advice", "insurance_advice", "full_plan", "general")

_INTENT_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("log_expense", ("logged", "log expense", "i spent", "spent ₹", "paid ₹", "spent rs", "i paid", "bought", "spent")),
    (
        "full_plan",
        (
            "full plan", "complete plan", "complete financial plan", "financial plan", "everything",
            "sip and insurance", "plan for me", "whole plan", "entire plan",
        ),
    ),
    ("insurance_advice", ("insurance", "health cover", "policy", "medical cover", "do i need insurance")),
    ("fund_advice", ("mutual fund", "fund", "invest in", "sip options", "should i invest", "how much should i invest")),
    ("budget_advice", ("budget", "sip", "disposable income", "how much should i save", "save")),
]

_INTENT_SYSTEM_PROMPT = (
    "You classify a personal-finance chat message into EXACTLY ONE of these intents: "
    "log_expense, budget_advice, fund_advice, insurance_advice, full_plan, general. "
    "Reply with ONLY the intent word, nothing else. If nothing clearly fits, reply 'general'."
)

# Deterministic parsers for structured expense-logging messages, tried in
# order. No LLM involved -- this is the only place raw expense text is
# parsed, and it never leaves the process (see
# hemara/compliance/minimizer.py for what DOES leave it). Amounts are only
# ever taken from an explicit digit match -- never invented/defaulted.
_EXPENSE_PATTERNS: list[re.Pattern[str]] = [
    # "bought groceries for ₹500" / "purchased dinner for rs 500" (category before amount)
    re.compile(
        r"(?:bought|purchased)\s+(?P<category>[a-zA-Z][\w\s]*?)\s+for\s+"
        r"(?:rs\.?|inr|rupees|₹)?\s*(?P<amount>\d+(?:\.\d+)?)",
        re.I,
    ),
    # "I spent ₹500 on groceries" / "I paid 500 for food" / "spent 500 on lunch" (amount before category)
    re.compile(
        r"(?:₹|rs\.?|inr|rupees)?\s*(?P<amount>\d+(?:\.\d+)?)\s*(?:rs\.?|inr|rupees|₹)?\s*"
        r"(?:for|on|towards)\s+(?P<category>[a-zA-Z][\w\s]*)",
        re.I,
    ),
    # "₹500 groceries" -- bare amount immediately followed by a category, no connector word
    re.compile(
        r"(?:₹|rs\.?|inr|rupees)\s*(?P<amount>\d+(?:\.\d+)?)\s+(?P<category>[a-zA-Z][\w\s]*)",
        re.I,
    ),
]

_CATEGORY_TRAILING_FILLER = re.compile(r"\s+(today|yesterday|please|thanks|thank you)$")


def _keyword_classify(message: str) -> str | None:
    text = (message or "").lower()
    for intent, keywords in _INTENT_KEYWORDS:
        if any(kw in text for kw in keywords):
            return intent
    return None


def _llm_classify(message: str) -> str | None:
    """Only called when the deterministic keyword rules found nothing.
    Returns a validated intent from the fixed set, or None (never guesses
    outside the set, never runs if the LLM is unavailable)."""
    if not llm.available():
        return None
    raw = llm.complete(system=_INTENT_SYSTEM_PROMPT, user=message or "", effort="low", max_tokens=10)
    if not raw:
        return None
    candidate = raw.strip().lower().split()[0].strip(".,!\"'") if raw.strip() else ""
    return candidate if candidate in _VALID_INTENTS else None


def classify_intent(message: str) -> str:
    intent = _keyword_classify(message)
    if intent:
        return intent
    llm_intent = _llm_classify(message)
    return llm_intent or "general"


def _clean_category(raw: str) -> str:
    category = re.sub(r"[^\w\s]", "", raw or "").strip().lower()
    category = _CATEGORY_TRAILING_FILLER.sub("", category).strip()
    return category or "uncategorized"


def _parse_expense(message: str) -> tuple[float, str] | None:
    text = message or ""
    for pattern in _EXPENSE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        try:
            amount = float(match.group("amount"))
        except (TypeError, ValueError):
            continue
        if amount <= 0:
            continue  # never invent/accept a non-positive amount
        category = _clean_category(match.group("category"))
        return amount, category
    return None


def run(state: HemaraState) -> dict:
    user_id = state["user_id"]
    require_consent(user_id)  # defense-in-depth; CLI already gates this before invoking the graph

    user = db.get_user(user_id)
    transactions = db.get_transactions(user_id)
    profile = minimize_profile(user or {}, transactions)

    raw_message = state.get("raw_message", "")
    deterministic_intent = _keyword_classify(raw_message)
    if deterministic_intent:
        intent = deterministic_intent
        reasoning = "Deterministic keyword classification over the raw message"
    else:
        llm_intent = _llm_classify(raw_message)
        intent = llm_intent or "general"
        reasoning = (
            f"No deterministic keyword matched; LLM classification fallback returned '{llm_intent}'"
            if llm_intent
            else "No deterministic keyword matched and LLM classification was unavailable/unhelpful; defaulted to general"
        )

    log_event(
        user_id,
        "orchestrator",
        "intent_classified",
        input_summary=raw_message,
        output_summary=f"intent={intent}",
        reasoning_summary=reasoning,
    )

    if intent == "log_expense":
        parsed = _parse_expense(raw_message)
        if parsed:
            amount, category = parsed
            db.add_transaction(user_id, category, amount, note=raw_message)
            log_event(
                user_id,
                "orchestrator",
                "expense_logged",
                input_summary=raw_message,
                output_summary=f"category={category}, amount={amount}",
                reasoning_summary="Deterministic regex parse of the structured log message; no LLM involved",
            )
            # Re-minimize the profile now that the new transaction exists,
            # so anything downstream sees an up-to-date expense total.
            profile = minimize_profile(user or {}, db.get_transactions(user_id))
        else:
            log_event(
                user_id,
                "orchestrator",
                "expense_parse_failed",
                input_summary=raw_message,
                reasoning_summary="No amount/category could be parsed; nothing was logged or invented",
            )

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
