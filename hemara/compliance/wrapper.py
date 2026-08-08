"""Compliance Wrapper — see fintech_app_roadmap_v3.md Section 3 / Component Reference.

Deliberately NOT an LLM call. Every agent output passes through this
deterministic regex rewriter before it can reach the user, so the
informational-vs-advice boundary (fintech_app_legal_issues.md §1, §2) is
enforced the same way every time, and is auditable by reading this file
rather than by trusting a model's compliance with a system prompt.

This is the single mechanism that keeps the Mutual Fund and Insurance agents
on the "comparison," not "advice," side of SEBI/IRDAI's line: even if an
agent (or its optional LLM phrasing pass) drafts something like "you should
invest ₹5,000 in this fund," the wrapper rewrites it before it is shown.
"""
from __future__ import annotations

import re

from hemara.config import DISCLAIMER_TEXT
from hemara.compliance.audit import log_event
from hemara.logging_setup import get_logger

logger = get_logger("compliance.wrapper")

# Each rule is (pattern, replacement). Order matters — more specific patterns first.
_PRESCRIPTIVE_REWRITES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\byou should (definitely )?invest\b", re.I), "one option to consider comparing is investing"),
    (re.compile(r"\byou should buy\b", re.I), "for comparison, one option is"),
    (re.compile(r"\bi recommend\b", re.I), "one informational option is"),
    (re.compile(r"\bwe recommend\b", re.I), "one informational option is"),
    (re.compile(r"\binvest (now|immediately|today)\b", re.I), "review this option"),
    (re.compile(r"\byou must (invest|buy|purchase)\b", re.I), r"you could consider whether to \1"),
    (re.compile(r"\bbuy this (fund|plan|policy)\b", re.I), r"this \1, shown here for comparison,"),
    (re.compile(r"\bguaranteed returns?\b", re.I), "historical (not guaranteed) returns"),
    (re.compile(r"\brisk-?free investment\b", re.I), "investment framed as risk-free (no investment is fully risk-free)"),
    (re.compile(r"\bbest investment for everyone\b", re.I), "one option that may suit some profiles, shown for comparison"),
    (re.compile(r"\bbest fund\b", re.I), "one fund in this comparison"),
    (re.compile(r"\bbest plan\b", re.I), "one plan in this comparison"),
]

# Patterns the Guardrail Agent checks BEFORE the wrapper runs, to decide
# whether a draft needs to be sent back rather than silently rewritten.
_FLAG_PATTERNS: list[re.Pattern[str]] = [p for p, _ in _PRESCRIPTIVE_REWRITES]


def detect_prescriptive_language(text: str) -> list[str]:
    """Returns the list of matched phrases (for Guardrail Agent flagging)."""
    hits: list[str] = []
    for pattern in _FLAG_PATTERNS:
        match = pattern.search(text or "")
        if match:
            hits.append(match.group(0))
    return hits


def rewrite(text: str) -> tuple[str, bool]:
    """Applies every rewrite rule. Returns (rewritten_text, was_changed)."""
    rewritten = text or ""
    changed = False
    for pattern, replacement in _PRESCRIPTIVE_REWRITES:
        new_text, n = pattern.subn(replacement, rewritten)
        if n:
            changed = True
        rewritten = new_text
    return rewritten, changed


def wrap(raw_text: str, *, user_id: str, node: str = "compliance_wrapper") -> str:
    """Rewrites prescriptive language and appends the standing disclaimer.

    This is the last stop before a Card reaches the user (see graph.py) —
    nothing downstream of this function is allowed to add unreviewed text.
    """
    rewritten, changed = rewrite(raw_text)
    final_text = f"{rewritten}\n\n---\n{DISCLAIMER_TEXT}"

    log_event(
        user_id,
        node,
        "compliance_rewrite_applied" if changed else "compliance_rewrite_noop",
        input_summary=raw_text,
        output_summary=final_text,
        reasoning_summary="Rewrote prescriptive phrasing to informational phrasing" if changed
        else "No prescriptive language detected; disclaimer appended",
    )
    return final_text
