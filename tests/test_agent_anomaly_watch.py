"""Tests for hemara/agents/anomaly_watch.py -- the Anomaly Watch Agent."""
from __future__ import annotations

from hemara import db
from hemara.agents import anomaly_watch


def test_anomaly_watch_no_transactions(seeded_user):
    state = {"user_id": seeded_user}
    result = anomaly_watch.run(state)
    assert result["anomaly_result"]["flagged"] is False
    assert "try a format like" in result["draft_texts"][0]


def test_anomaly_watch_logs_normally_without_baseline(seeded_user):
    db.add_transaction(seeded_user, "groceries", 500)
    state = {"user_id": seeded_user}
    result = anomaly_watch.run(state)
    assert result["anomaly_result"]["flagged"] is False
    assert "Logged Rs.500" in result["draft_texts"][0]


def test_anomaly_watch_flags_outlier_expense(seeded_user):
    # Build a consistent baseline, then log a wild outlier.
    for amount in (450, 500, 480, 520, 470):
        db.add_transaction(seeded_user, "groceries", amount)
    db.add_transaction(seeded_user, "groceries", 6000)

    state = {"user_id": seeded_user}
    result = anomaly_watch.run(state)
    assert result["anomaly_result"]["flagged"] is True
    assert "unusual" in result["draft_texts"][0].lower()


def test_anomaly_watch_does_not_flag_consistent_spending(seeded_user):
    for amount in (450, 500, 480, 520, 470, 490):
        db.add_transaction(seeded_user, "groceries", amount)

    state = {"user_id": seeded_user}
    result = anomaly_watch.run(state)
    assert result["anomaly_result"]["flagged"] is False
