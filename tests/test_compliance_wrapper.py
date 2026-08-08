"""Tests for hemara/compliance/wrapper.py -- the Compliance Wrapper."""
from __future__ import annotations

from hemara.compliance import wrapper


def test_detect_prescriptive_language_finds_hits():
    hits = wrapper.detect_prescriptive_language("You should invest in this fund right now.")
    assert hits


def test_detect_prescriptive_language_clean_text():
    assert wrapper.detect_prescriptive_language("Here is a comparison of fund categories.") == []


def test_rewrite_you_should_invest():
    text, changed = wrapper.rewrite("You should invest in the Flexi Cap fund.")
    assert changed is True
    assert "you should invest" not in text.lower()


def test_rewrite_i_recommend():
    text, changed = wrapper.rewrite("I recommend the Small Cap category.")
    assert changed is True
    assert "i recommend" not in text.lower()


def test_rewrite_guaranteed_returns():
    text, changed = wrapper.rewrite("This fund offers guaranteed returns.")
    assert changed is True
    assert "guaranteed returns" not in text.lower()


def test_rewrite_noop_on_clean_text():
    text, changed = wrapper.rewrite("Here is a neutral comparison.")
    assert changed is False
    assert text == "Here is a neutral comparison."


def test_wrap_appends_disclaimer(user_id):
    result = wrapper.wrap("Some draft text.", user_id=user_id)
    assert "Some draft text." in result
    assert "informational" in result.lower()


def test_wrap_rewrites_and_appends_disclaimer(user_id):
    result = wrapper.wrap("You should buy this plan.", user_id=user_id)
    assert "you should buy" not in result.lower()
    assert "informational" in result.lower()
