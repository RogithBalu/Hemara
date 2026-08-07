"""Configures Hemara's logging: every agent/component logs to console + logs/hemara.log.

This is the operational log file requested alongside the Audit Log DB table
(hemara/compliance/audit.py) — the DB table is the structured, queryable
compliance record; this file is the human-readable running trace of what the
whole system (orchestrator, each agent, compliance middleware) is doing.
"""
from __future__ import annotations

import logging
import logging.handlers

from hemara.config import LOG_DIR, LOG_FILE

_CONFIGURED = False


def setup_logging(level: int = logging.INFO) -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-7s | %(name)-28s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.WARNING)  # keep the CLI transcript clean; full detail goes to file

    root = logging.getLogger("hemara")
    root.setLevel(level)
    root.addHandler(file_handler)
    root.addHandler(console_handler)
    root.propagate = False

    _CONFIGURED = True
    root.info("Logging initialized -> %s", LOG_FILE)


def get_logger(name: str) -> logging.Logger:
    setup_logging()
    return logging.getLogger(f"hemara.{name}")
