"""MFapi.in client with an automatic offline fallback.

Tries the real, free, public MFapi.in API first (read-only NAV data — no
advice implied, see fintech_app_roadmap_v3.md Section 4). If the network is
unavailable or a scheme code no longer resolves, falls back to the bundled
synthetic sample cache (hemara/data/sample_nav_cache.json) so the Mutual
Fund Analyst Agent always has something to compare, offline or online.
"""
from __future__ import annotations

import json
from typing import Any

import requests

from hemara.config import MFAPI_BASE_URL, MFAPI_TIMEOUT_SECONDS, SAMPLE_NAV_CACHE_PATH
from hemara.logging_setup import get_logger

logger = get_logger("data.mfapi_client")

# Best-effort real MFapi.in scheme codes, one per category, for demo variety.
# If a code fails to resolve (offline sandbox, retired scheme, etc.) the
# matching sample-cache entry is used instead, automatically and silently
# to the caller — only logged, since either path returns the same shape.
_CANDIDATE_LIVE_CODES = {
    "Large Cap": "119551",
    "Flexi Cap": "122639",
    "Mid Cap": "118989",
    "Small Cap": "125354",
    "Debt": "100357",
    "Hybrid": "120716",
}

_sample_cache: dict[str, Any] | None = None


def _load_sample_cache() -> dict[str, Any]:
    global _sample_cache
    if _sample_cache is None:
        with open(SAMPLE_NAV_CACHE_PATH, encoding="utf-8") as f:
            _sample_cache = json.load(f)
    return _sample_cache


def _sample_scheme_for_category(category: str) -> dict[str, Any] | None:
    cache = _load_sample_cache()
    for scheme in cache["schemes"]:
        if scheme["category"] == category:
            return scheme
    return None


def _fetch_live(scheme_code: str) -> dict[str, Any] | None:
    try:
        resp = requests.get(f"{MFAPI_BASE_URL}/{scheme_code}", timeout=MFAPI_TIMEOUT_SECONDS)
        resp.raise_for_status()
        payload = resp.json()
        if not payload.get("data"):
            return None
        meta = payload["meta"]
        history = list(reversed(payload["data"]))  # API returns newest-first; we want oldest -> newest
        return {
            "scheme_code": scheme_code,
            "scheme_name": meta.get("scheme_name"),
            "fund_house": meta.get("fund_house"),
            "category": meta.get("scheme_category", "Unknown"),
            "risk_level": "unknown",
            "expense_ratio_percent": None,
            "source": "mfapi.in (live public data)",
            "nav_history": [{"date": d["date"], "nav": float(d["nav"])} for d in history[-12:]],
        }
    except Exception as exc:  # noqa: BLE001 - network failure is an expected, handled path
        logger.info("Live MFapi.in fetch failed for scheme %s (%s) -- using offline sample", scheme_code, exc)
        return None


def get_fund_for_category(category: str) -> dict[str, Any]:
    """Returns one representative fund's data for the given category."""
    code = _CANDIDATE_LIVE_CODES.get(category)
    if code:
        live = _fetch_live(code)
        if live:
            return live
    sample = _sample_scheme_for_category(category)
    if sample:
        result = dict(sample)
        result["source"] = "offline sample (hemara/data/sample_nav_cache.json)"
        return result
    raise ValueError(f"No fund data available for category '{category}'")


def list_categories() -> list[str]:
    return list(_CANDIDATE_LIVE_CODES.keys())


def compute_return_percent(nav_history: list[dict[str, Any]]) -> float:
    """Simple start-to-end NAV change over the retained history window."""
    if len(nav_history) < 2:
        return 0.0
    start, end = nav_history[0]["nav"], nav_history[-1]["nav"]
    if start == 0:
        return 0.0
    return round((end - start) / start * 100, 2)


def project_sip(monthly_amount: float, nav_history: list[dict[str, Any]]) -> dict[str, Any]:
    """Illustrative backtest: pure arithmetic on already-available historical
    NAV data -- no LLM involved, and explicitly framed as illustrative, not
    a return guarantee (fintech_app_legal_issues.md Section 1)."""
    if not nav_history or monthly_amount <= 0:
        return {"invested": 0.0, "current_value": 0.0, "growth_percent": 0.0}
    units = 0.0
    invested = 0.0
    for point in nav_history:
        if point["nav"] > 0:
            units += monthly_amount / point["nav"]
            invested += monthly_amount
    current_value = round(units * nav_history[-1]["nav"], 2)
    growth = round((current_value - invested) / invested * 100, 2) if invested else 0.0
    return {"invested": round(invested, 2), "current_value": current_value, "growth_percent": growth}
