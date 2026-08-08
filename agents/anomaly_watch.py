"""Anomaly Watch Agent — see fintech_app_roadmap_v2.md / v3.md.

Runs a statistical check (z-score against the category's own history) after
a new expense is logged, and flags outliers. Operates only on the user's own
self-reported ledger data — no new compliance exposure, since nothing here
is advice or leaves the process (fintech_app_roadmap_v3.md Section 4).
"""
from __future__ import annotations

import statistics

from hemara import db
from hemara.compliance.audit import log_event
from hemara.config import ANOMALY_ZSCORE_THRESHOLD
from hemara.logging_setup import get_logger
from hemara.state import HemaraState

logger = get_logger("agents.anomaly_watch")


def run(state: HemaraState) -> dict:
    user_id = state["user_id"]
    transactions = db.get_transactions(user_id)  # newest first
    if not transactions:
        text = "No expense was recognized in that message -- try a format like 'logged 500 for groceries'."
        return {
            "anomaly_result": {"flagged": False},
            "draft_texts": [text],
            "reasoning_trace": [{"node": "anomaly_watch", "summary": "No transaction found to check; nothing was parsed/logged."}],
        }

    latest = transactions[0]
    category = latest["category"]
    same_category = [t["amount"] for t in transactions if t["category"] == category]

    result = {"flagged": False, "category": category, "amount": latest["amount"]}

    baseline = same_category[1:]  # exclude the transaction just logged
    if len(baseline) >= 2:
        mean = statistics.mean(baseline)
        stdev = statistics.pstdev(baseline) or 1e-9
        z_score = (latest["amount"] - mean) / stdev
        result["z_score"] = round(z_score, 2)
        result["baseline_mean"] = round(mean, 2)
        if abs(z_score) >= ANOMALY_ZSCORE_THRESHOLD:
            result["flagged"] = True

    if result["flagged"]:
        text = (
            f"Heads up: this {category} expense of Rs.{latest['amount']:,.0f} is unusual compared to your "
            f"recent {category} spending (average around Rs.{result['baseline_mean']:,.0f}). Logged as entered — "
            f"just flagging it in case it wasn't intentional."
        )
    else:
        text = f"Logged Rs.{latest['amount']:,.0f} for {category}."

    log_event(
        user_id,
        "anomaly_watch",
        "anomaly_checked",
        input_summary=f"category={category}, amount={latest['amount']}",
        output_summary=text,
        reasoning_summary=f"z_score={result.get('z_score')}, threshold={ANOMALY_ZSCORE_THRESHOLD}",
    )

    return {
        "anomaly_result": result,
        "draft_texts": [text],
        "reasoning_trace": [{"node": "anomaly_watch", "summary": text}],
    }
