"""Tests for hemara/llm.py.

Per the task brief, Anthropic is mocked here rather than called for real --
no test in this suite (or anywhere else in the project) needs a live
ANTHROPIC_API_KEY.
"""
from __future__ import annotations

import sys
import types
from unittest.mock import MagicMock

import pytest


def _make_fake_anthropic_module(response_text: str | None = "Hello from mocked Claude", raise_error: bool = False):
    """Builds a fake `anthropic` module with an Anthropic client whose
    messages.create(...) returns a mocked response shaped like the real
    SDK's, without importing or contacting the real Anthropic API."""
    fake_module = types.ModuleType("anthropic")

    class FakeAnthropic:
        def __init__(self, api_key: str | None = None):
            self.api_key = api_key
            self.messages = MagicMock()
            if raise_error:
                self.messages.create.side_effect = RuntimeError("simulated network failure")
            else:
                block = MagicMock()
                block.type = "text"
                block.text = response_text
                response = MagicMock()
                response.content = [block]
                self.messages.create.return_value = response

    fake_module.Anthropic = FakeAnthropic
    return fake_module


@pytest.fixture
def hemara_llm_module(monkeypatch):
    """Re-imports hemara.llm fresh so its module-level `llm` singleton is
    rebuilt under whatever ANTHROPIC_API_KEY / mocked `anthropic` module a
    test sets up first."""
    import importlib

    import hemara.llm as llm_module

    yield llm_module
    # Restore the real (offline, no-key) singleton for any test after this one.
    importlib.reload(llm_module)


def test_llm_unavailable_without_api_key(monkeypatch, hemara_llm_module):
    monkeypatch.setattr(hemara_llm_module, "ANTHROPIC_API_KEY", None)
    instance = hemara_llm_module.HemaraLLM()
    assert instance.available() is False
    assert instance.complete(system="sys", user="hi") is None


def test_llm_uses_mocked_anthropic_client_when_key_present(monkeypatch, hemara_llm_module):
    fake_anthropic = _make_fake_anthropic_module("Mocked completion text")
    monkeypatch.setitem(sys.modules, "anthropic", fake_anthropic)
    monkeypatch.setattr(hemara_llm_module, "ANTHROPIC_API_KEY", "fake-test-key")

    instance = hemara_llm_module.HemaraLLM()
    assert instance.available() is True

    result = instance.complete(system="You are a test system prompt.", user="hello")
    assert result == "Mocked completion text"


def test_llm_falls_back_to_none_on_api_error(monkeypatch, hemara_llm_module):
    fake_anthropic = _make_fake_anthropic_module(raise_error=True)
    monkeypatch.setitem(sys.modules, "anthropic", fake_anthropic)
    monkeypatch.setattr(hemara_llm_module, "ANTHROPIC_API_KEY", "fake-test-key")

    instance = hemara_llm_module.HemaraLLM()
    assert instance.available() is True
    assert instance.complete(system="sys", user="hi") is None


def test_llm_returns_none_when_no_text_block(monkeypatch, hemara_llm_module):
    fake_anthropic = types.ModuleType("anthropic")

    class FakeAnthropicNoText:
        def __init__(self, api_key=None):
            self.messages = MagicMock()
            response = MagicMock()
            block = MagicMock()
            block.type = "tool_use"
            response.content = [block]
            self.messages.create.return_value = response

    fake_anthropic.Anthropic = FakeAnthropicNoText
    monkeypatch.setitem(sys.modules, "anthropic", fake_anthropic)
    monkeypatch.setattr(hemara_llm_module, "ANTHROPIC_API_KEY", "fake-test-key")

    instance = hemara_llm_module.HemaraLLM()
    assert instance.complete(system="sys", user="hi") is None
