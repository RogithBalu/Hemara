"""Builds the Hemara LangGraph StateGraph: wires every agent and compliance
component from fintech_app_roadmap_v3.md Section 3/5 into one graph, with
conditional routing and a human-in-the-loop interrupt before anything is
saved as a confirmed plan.

See HEMARA_AGENTS_EXPLAINED.md for the full walkthrough of why the graph is
shaped this way and what each LangGraph primitive used here does.
"""
from __future__ import annotations

from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from hemara import db
from hemara.agents import anomaly_watch, budget_sip, guardrail, insurance, mutual_fund, orchestrator, reconciliation
from hemara.compliance.audit import log_event
from hemara.compliance.wrapper import wrap as compliance_wrap
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("graph")

# Intents that produce a "recommendation" and therefore must pass through
# Guardrail -> Compliance Wrapper -> human-in-the-loop confirmation before
# anything is saved. log_expense and general are informational only.
_RECOMMENDATION_INTENTS = {"budget_advice", "fund_advice", "insurance_advice", "full_plan"}


# --------------------------------------------------------------------- nodes ----

def _compliance_gate(state: HemaraState) -> dict:
    """Wraps whatever draft_texts the upstream agent(s) produced: joins every
    fragment (one per agent that ran on this turn -- e.g. Budget & SIP, Mutual
    Fund, and Insurance all contribute on a full_plan turn), rewrites
    prescriptive language, and appends the standing disclaimer (see
    hemara/compliance/wrapper.py). This node is shared by every intent."""
    user_id = state["user_id"]
    raw_draft = "\n\n".join(state.get("draft_texts", []))
    final_text = compliance_wrap(raw_draft, user_id=user_id, node="compliance_wrapper")

    disclaimers = state.get("disclaimers", [])
    flags = state.get("guardrail_flags", [])
    if flags:
        flag_note = "Guardrail notes: " + "; ".join(flags)
        final_text = f"{final_text}\n\n[{flag_note}]"

    return {
        "compliance_text": final_text,
        "disclaimers": ["standing_disclaimer_appended"],
        "reasoning_trace": [{"node": "compliance_wrapper", "summary": "Rewrote/annotated draft and appended the standing disclaimer."}],
    }


def _human_confirm(state: HemaraState) -> dict:
    """Human-in-the-Loop Gate — see fintech_app_roadmap_v3.md Section 3.

    Pauses the graph via LangGraph's interrupt(); the CLI (or any caller)
    resumes it with Command(resume=<'confirm'|'reject'>). Nothing is saved
    as a confirmed plan until this returns 'confirmed'.
    """
    payload = {
        "message": "Review the recommendation above. Confirm to save it, or decline.",
        "compliance_text": state.get("compliance_text", ""),
        "intent": state.get("intent"),
    }
    decision = interrupt(payload)
    normalized = "confirmed" if str(decision).strip().lower() in ("y", "yes", "confirm", "confirmed") else "rejected"

    log_event(
        state["user_id"],
        "human_confirm",
        f"human_{normalized}",
        input_summary=str(decision),
        output_summary=normalized,
        reasoning_summary="Human-in-the-loop gate resumed via Command(resume=...)",
    )
    return {
        "human_decision": normalized,
        "reasoning_trace": [{"node": "human_confirm", "summary": f"User {normalized} the recommendation."}],
    }


def _save_plan(state: HemaraState) -> dict:
    confirmed = state.get("human_decision") == "confirmed"
    card = {
        "intent": state.get("intent"),
        "confirmed": confirmed,
        "text": state.get("compliance_text") or "\n\n".join(state.get("draft_texts", [])),
        "budget_result": state.get("budget_result"),
        "fund_result": state.get("fund_result"),
        "insurance_result": state.get("insurance_result"),
        "reconciliation_result": state.get("reconciliation_result"),
        "guardrail_flags": state.get("guardrail_flags", []),
        "reasoning_trace": state.get("reasoning_trace", []),
    }
    db.save_plan(state["user_id"], state.get("intent", "unknown"), card, confirmed)
    log_event(
        state["user_id"],
        "save_plan",
        "plan_saved" if confirmed else "plan_declined_not_saved_as_active",
        output_summary=f"intent={state.get('intent')}, confirmed={confirmed}",
    )
    return {"card": card}


def _guardrail_blocked_finalize(state: HemaraState) -> dict:
    """Terminal node for a turn the Guardrail Agent hard-blocked (see
    hemara/agents/guardrail.py). Nothing from this turn reaches Compliance,
    human confirmation, or save_plan -- the Card explains why, and nothing
    is persisted as a plan at all (not even unconfirmed)."""
    reason = state.get("guardrail_block_reason", "")
    text = (
        "This recommendation was not shown because Hemara's safety checks could not "
        "verify it: " + reason + ". Please update the relevant profile information and try again."
    )
    card = {
        "intent": state.get("intent"),
        "confirmed": False,
        "blocked": True,
        "text": text,
        "guardrail_flags": state.get("guardrail_flags", []),
        "guardrail_block_reason": reason,
        "reasoning_trace": state.get("reasoning_trace", []),
    }
    log_event(
        state["user_id"],
        "guardrail_blocked_finalize",
        "turn_blocked_not_saved",
        output_summary=reason,
        reasoning_summary="Guardrail hard-block short-circuited the graph before Compliance/human-confirm/save.",
    )
    return {"card": card}


def _info_only_finalize(state: HemaraState) -> dict:
    """For log_expense / general intents: no recommendation was made, so no
    human confirmation is required -- build the Card directly from the
    compliance-wrapped text."""
    card = {
        "intent": state.get("intent"),
        "confirmed": True,
        "text": state.get("compliance_text") or "\n\n".join(state.get("draft_texts", [])),
        "anomaly_result": state.get("anomaly_result"),
        "reasoning_trace": state.get("reasoning_trace", []),
    }
    return {"card": card}


# --------------------------------------------------------------- routing ----

def _route_after_orchestrator(state: HemaraState) -> str:
    return {
        "log_expense": "anomaly_watch",
        "budget_advice": "budget_sip",
        "fund_advice": "budget_sip",
        "insurance_advice": "insurance",
        "full_plan": "budget_sip",
        "general": "general_response",
    }.get(state["intent"], "general_response")


def _route_after_budget(state: HemaraState) -> str:
    return "mutual_fund" if state["intent"] in ("fund_advice", "full_plan") else "guardrail"


def _route_after_fund(state: HemaraState) -> str:
    return "insurance" if state["intent"] == "full_plan" else "guardrail"


def _route_after_insurance(state: HemaraState) -> str:
    return "reconciliation" if state["intent"] == "full_plan" else "guardrail"


def _route_after_compliance(state: HemaraState) -> str:
    return "human_confirm" if state["intent"] in _RECOMMENDATION_INTENTS else "info_only_finalize"


def _route_after_guardrail(state: HemaraState) -> str:
    """Hard-blocked turns never reach the Compliance Wrapper at all -- see
    the Guardrail Agent's docstring for what counts as a hard block."""
    return "guardrail_blocked_finalize" if state.get("guardrail_block") else "compliance_wrapper"


# ---------------------------------------------------------------- builder ----

def build_graph():
    graph = StateGraph(HemaraState)

    graph.add_node("orchestrator", orchestrator.run)
    graph.add_node("general_response", orchestrator.run_general)
    graph.add_node("anomaly_watch", anomaly_watch.run)
    graph.add_node("budget_sip", budget_sip.run)
    graph.add_node("mutual_fund", mutual_fund.run)
    graph.add_node("insurance", insurance.run)
    graph.add_node("reconciliation", reconciliation.run)
    graph.add_node("guardrail", guardrail.run)
    graph.add_node("compliance_wrapper", _compliance_gate)
    graph.add_node("human_confirm", _human_confirm)
    graph.add_node("save_plan", _save_plan)
    graph.add_node("info_only_finalize", _info_only_finalize)
    graph.add_node("guardrail_blocked_finalize", _guardrail_blocked_finalize)

    graph.add_edge(START, "orchestrator")
    graph.add_conditional_edges(
        "orchestrator",
        _route_after_orchestrator,
        {
            "anomaly_watch": "anomaly_watch",
            "budget_sip": "budget_sip",
            "insurance": "insurance",
            "general_response": "general_response",
        },
    )

    graph.add_conditional_edges(
        "budget_sip", _route_after_budget, {"mutual_fund": "mutual_fund", "guardrail": "guardrail"}
    )
    graph.add_conditional_edges(
        "mutual_fund", _route_after_fund, {"insurance": "insurance", "guardrail": "guardrail"}
    )
    graph.add_conditional_edges(
        "insurance", _route_after_insurance, {"reconciliation": "reconciliation", "guardrail": "guardrail"}
    )
    graph.add_edge("reconciliation", "guardrail")
    graph.add_conditional_edges(
        "guardrail",
        _route_after_guardrail,
        {"compliance_wrapper": "compliance_wrapper", "guardrail_blocked_finalize": "guardrail_blocked_finalize"},
    )

    graph.add_edge("anomaly_watch", "compliance_wrapper")
    graph.add_edge("general_response", "compliance_wrapper")

    graph.add_conditional_edges(
        "compliance_wrapper",
        _route_after_compliance,
        {"human_confirm": "human_confirm", "info_only_finalize": "info_only_finalize"},
    )

    graph.add_edge("human_confirm", "save_plan")
    graph.add_edge("save_plan", END)
    graph.add_edge("info_only_finalize", END)
    graph.add_edge("guardrail_blocked_finalize", END)

    checkpointer = InMemorySaver()
    compiled = graph.compile(checkpointer=checkpointer)
    logger.info("Graph compiled: %d nodes", len(graph.nodes))
    return compiled


def new_initial_state(user_id: str, session_id: str, raw_message: str) -> dict[str, Any]:
    return {
        "user_id": user_id,
        "session_id": session_id,
        "raw_message": raw_message,
    }
