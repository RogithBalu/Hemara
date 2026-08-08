"""Shared LangGraph state schema for Hemara's agent graph.

Every node reads/writes a subset of this TypedDict. Fields annotated with
`operator.add` are reducers — LangGraph merges concurrent/sequential writes
by concatenation instead of overwriting, which is how `reasoning_trace` and
`guardrail_flags` accumulate one entry per node instead of each node erasing
the last one's contribution. This is the mechanism behind the "explainable
recommendations" feature in roadmap_v2/v3: nothing discards the trace before
it reaches the UI.
"""
from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class ReasoningStep(TypedDict):
    node: str
    summary: str


class HemaraState(TypedDict, total=False):
    # --- identity / input ---
    user_id: str
    session_id: str
    raw_message: str

    # --- orchestrator output ---
    intent: str  # one of: log_expense | budget_advice | fund_advice | insurance_advice | full_plan | general

    # --- data-minimizer output (never the raw DB row) ---
    profile: dict[str, Any]

    # --- specialist agent outputs ---
    budget_result: dict[str, Any]
    fund_result: dict[str, Any]
    insurance_result: dict[str, Any]
    reconciliation_result: dict[str, Any]
    anomaly_result: dict[str, Any]

    # --- compliance pipeline ---
    guardrail_flags: Annotated[list[str], operator.add]  # a.k.a. "warnings" in the Guardrail's structured result
    guardrail_block: bool
    guardrail_passed: bool
    guardrail_block_reason: str
    draft_texts: Annotated[list[str], operator.add]  # one fragment per agent; joined by the Compliance Wrapper
    compliance_text: str
    disclaimers: Annotated[list[str], operator.add]

    # --- explainability ---
    reasoning_trace: Annotated[list[ReasoningStep], operator.add]

    # --- human-in-the-loop ---
    human_decision: str  # "confirmed" | "rejected" | ""
    human_feedback: str

    # --- final output ---
    card: dict[str, Any]
