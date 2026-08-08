"""Tests for hemara/compliance/consent.py -- the Consent Gate."""
from __future__ import annotations

import pytest

from hemara.compliance import consent


def test_not_consented_by_default(user_id):
    assert consent.is_consented(user_id) is False


def test_accept_records_consent(user_id):
    consent.accept(user_id)
    assert consent.is_consented(user_id) is True


def test_require_consent_raises_when_missing(user_id):
    with pytest.raises(consent.ConsentRequiredError):
        consent.require_consent(user_id)


def test_require_consent_passes_when_present(user_id):
    consent.accept(user_id)
    consent.require_consent(user_id)  # should not raise


def test_notice_text_contains_disclaimer_and_privacy_notice():
    text = consent.notice_text()
    assert "informational" in text.lower()
    assert "stores" in text.lower() or "privacy" in text.lower() or "data" in text.lower()
