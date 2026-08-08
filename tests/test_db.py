"""Tests for hemara/db.py -- users, transactions, consent, audit log, plans."""
from __future__ import annotations

from hemara import db


def test_init_db_is_idempotent():
    db.init_db()
    db.init_db()  # should not raise on a second call


def test_upsert_user_insert_then_update(user_id):
    assert db.get_user(user_id) is None

    db.upsert_user(user_id, display_name="Alice", monthly_income=50000, age=30)
    user = db.get_user(user_id)
    assert user is not None
    assert user["display_name"] == "Alice"
    assert user["monthly_income"] == 50000

    db.upsert_user(user_id, display_name="Alice", monthly_income=60000, age=31)
    updated = db.get_user(user_id)
    assert updated["monthly_income"] == 60000
    assert updated["age"] == 31


def test_add_and_get_transactions(user_id):
    db.upsert_user(user_id, display_name=user_id)
    tid = db.add_transaction(user_id, "groceries", 500, note="logged 500 for groceries")
    assert isinstance(tid, int)

    txs = db.get_transactions(user_id)
    assert len(txs) == 1
    assert txs[0]["category"] == "groceries"
    assert txs[0]["amount"] == 500

    db.add_transaction(user_id, "lunch", 200)
    txs = db.get_transactions(user_id)
    assert len(txs) == 2
    # newest first
    assert txs[0]["category"] == "lunch"


def test_transactions_scoped_per_user(user_id):
    other = "other_user"
    db.upsert_user(user_id, display_name=user_id)
    db.upsert_user(other, display_name=other)
    db.add_transaction(user_id, "groceries", 500)
    db.add_transaction(other, "travel", 1000)

    assert len(db.get_transactions(user_id)) == 1
    assert len(db.get_transactions(other)) == 1


def test_consent_record_and_check(user_id):
    assert db.has_consent(user_id, "1.0") is False
    db.record_consent(user_id, "1.0")
    assert db.has_consent(user_id, "1.0") is True
    assert db.has_consent(user_id, "2.0") is False


def test_consent_upsert_overwrites_version(user_id):
    db.record_consent(user_id, "1.0")
    db.record_consent(user_id, "2.0")
    assert db.has_consent(user_id, "2.0") is True
    assert db.has_consent(user_id, "1.0") is False


def test_write_and_get_audit_trail(user_id):
    db.write_audit(user_id, "test_node", "test_event", input_summary="in", output_summary="out")
    trail = db.get_audit_trail(user_id)
    assert len(trail) == 1
    assert trail[0]["node"] == "test_node"
    assert trail[0]["event"] == "test_event"


def test_audit_trail_most_recent_first(user_id):
    db.write_audit(user_id, "node_a", "event_a")
    db.write_audit(user_id, "node_b", "event_b")
    trail = db.get_audit_trail(user_id)
    assert trail[0]["node"] == "node_b"
    assert trail[1]["node"] == "node_a"


def test_save_and_get_plans(user_id):
    db.upsert_user(user_id, display_name=user_id)
    card = {"intent": "budget_advice", "text": "hello"}
    db.save_plan(user_id, "budget_advice", card, True)

    plans = db.get_plans(user_id)
    assert len(plans) == 1
    assert plans[0]["intent"] == "budget_advice"
    assert plans[0]["confirmed"] is True
    assert plans[0]["card"] == card


def test_get_latest_plan_returns_most_recent(user_id):
    db.upsert_user(user_id, display_name=user_id)
    db.save_plan(user_id, "budget_advice", {"intent": "budget_advice"}, False)
    db.save_plan(user_id, "full_plan", {"intent": "full_plan"}, True)

    latest = db.get_latest_plan(user_id)
    assert latest["intent"] == "full_plan"
    assert latest["confirmed"] is True


def test_get_latest_plan_none_when_no_plans(user_id):
    assert db.get_latest_plan(user_id) is None
