"""Tests for hemara/compliance/audit.py -- the Audit Log."""
from __future__ import annotations

from hemara.compliance import audit


def test_log_event_writes_to_db(user_id):
    audit.log_event(
        user_id,
        "test_node",
        "test_event",
        input_summary="in",
        output_summary="out",
        reasoning_summary="why",
    )
    trail = audit.dump_trail(user_id)
    assert len(trail) == 1
    assert trail[0]["node"] == "test_node"
    assert trail[0]["event"] == "test_event"
    assert trail[0]["reasoning_summary"] == "why"


def test_dump_trail_respects_limit(user_id):
    for i in range(5):
        audit.log_event(user_id, "node", f"event_{i}")
    trail = audit.dump_trail(user_id, limit=2)
    assert len(trail) == 2


def test_clip_truncates_long_text():
    long_text = "x" * 500
    clipped = audit._clip(long_text, n=140)
    assert len(clipped) == 140
    assert clipped.endswith("…")


def test_clip_leaves_short_text_untouched():
    assert audit._clip("short") == "short"
