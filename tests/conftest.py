"""Shared pytest fixtures.

Design notes:
- No test ever needs a real ANTHROPIC_API_KEY. hemara.llm.llm is a module
  level singleton built once at import time from config.ANTHROPIC_API_KEY;
  since that env var is never set in this test run, llm.available() is
  False everywhere and every agent falls back to its deterministic template
  text automatically -- this alone is enough for the whole suite (graph,
  API, CLI-equivalent flows) to run with zero network/API dependency.
- tests/test_llm.py additionally mocks the `anthropic` SDK directly to
  exercise the code path that DOES call it, per the "mock Anthropic" brief.
- Every test gets an isolated SQLite file via hemara.config.DB_PATH, which
  hemara/db.py re-reads on every call (not cached at import), so pointing
  it at a fresh tmp_path file per test is enough for full isolation --
  no test can see another test's data.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

# Make sure no real key is ever picked up, even if the environment the
# suite runs in happens to have one exported.
os.environ.pop("ANTHROPIC_API_KEY", None)

from hemara import config, db  # noqa: E402
from hemara.compliance import consent  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Points hemara.config.DB_PATH at a throwaway file for this test only,
    and initializes the schema. Applied to every test automatically."""
    db_path = tmp_path / "hemara_test.db"
    monkeypatch.setattr(config, "DB_PATH", db_path)
    db.init_db()
    yield db_path


@pytest.fixture
def user_id() -> str:
    return "test_user"


def seed_profile(
    uid: str,
    *,
    monthly_income: float = 70000,
    age: int = 29,
    dependents: int = 1,
    risk_appetite: str = "moderate",
    existing_cover_lakh: float = 3,
    emergency_fund: float = 15000,
    health_conditions: str = "[]",
) -> None:
    """Seeds a user profile and records consent -- the two preconditions
    the orchestrator/graph require before any agent will run for a user."""
    db.upsert_user(
        uid,
        display_name=uid,
        monthly_income=monthly_income,
        age=age,
        dependents=dependents,
        risk_appetite=risk_appetite,
        health_conditions=health_conditions,
        existing_cover_lakh=existing_cover_lakh,
        emergency_fund=emergency_fund,
    )
    consent.accept(uid)


@pytest.fixture
def seeded_user(user_id: str) -> str:
    """A fully-onboarded user with a reasonable default profile."""
    seed_profile(user_id)
    return user_id


@pytest.fixture
def graph_app():
    """A freshly-compiled graph (fresh InMemorySaver, so no cross-test
    checkpoint leakage)."""
    from hemara.graph import build_graph

    return build_graph()


@pytest.fixture
def api_client(monkeypatch: pytest.MonkeyPatch):
    """A FastAPI TestClient wired to the same isolated DB as the rest of
    the test, with the service module's cached graph reset first (it is a
    process-level singleton -- see hemara/api/service.py) so each test that
    uses this fixture gets a graph bound to its own tmp DB/checkpointer."""
    from fastapi.testclient import TestClient

    from hemara.api import service
    from hemara.api.app import app

    monkeypatch.setattr(service, "_graph_app", None)

    with TestClient(app) as client:
        yield client
