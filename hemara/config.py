"""Central configuration for Hemara, loaded from environment variables (.env)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

# DB_PATH can be overridden via HEMARA_DB_PATH (used by the test suite to
# point at an isolated, throwaway SQLite file instead of the real one).
DB_PATH = Path(os.getenv("HEMARA_DB_PATH", str(BASE_DIR / "hemara.db")))
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "hemara.log"

DATA_DIR = Path(__file__).resolve().parent / "data"
MOCK_INSURANCE_PATH = DATA_DIR / "mock_insurance_plans.json"
SAMPLE_NAV_CACHE_PATH = DATA_DIR / "sample_nav_cache.json"

# --- Compliance thresholds (see fintech_app_legal_issues.md / roadmap_v3.md) ---
EMERGENCY_FUND_MONTHS = 3          # Guardrail Agent: minimum months of expenses held as buffer
DEFAULT_SIP_PERCENT_RANGE = (0.10, 0.20)  # informational range, not a directive amount
ANOMALY_ZSCORE_THRESHOLD = 2.0     # Anomaly Watch Agent: flag expenses beyond this many std-devs

# --- LLM configuration ---
# Never hard-code a key. HEMARA_LLM_MODEL has a sane default so the app runs
# out of the box, but is fully overridable via .env without touching code.
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
HEMARA_LLM_MODEL = os.getenv("HEMARA_LLM_MODEL", "claude-sonnet-5")

# --- Data source configuration (compliance-by-design: sandbox/public only) ---
MFAPI_BASE_URL = os.getenv("MFAPI_BASE_URL", "https://api.mfapi.in/mf")
MFAPI_TIMEOUT_SECONDS = 6

POLICY_VERSION = "1.0"
DISCLAIMER_TEXT = (
    "Hemara provides informational, educational output only. It is not a "
    "SEBI-registered investment adviser or an IRDAI-licensed insurance "
    "intermediary, and nothing shown here is personalized financial or "
    "insurance advice. Figures are illustrative and not a recommendation "
    "to buy, sell, or invest."
)
PRIVACY_NOTICE_TEXT = (
    "Hemara stores what you tell it (income bracket, expenses, and stated "
    "preferences) locally in SQLite to compute budgets and comparisons. "
    "Data sent to the language model is minimized first (e.g. income "
    "brackets instead of exact salary). Nothing is shared with a real "
    "insurer or broker. You can request deletion at any time."
)
