"""Pydantic request/response models for the FastAPI layer.

Kept deliberately separate from hemara/api/app.py (routes) and
hemara/api/service.py (logic that actually calls the graph) so each file
has one job -- see hemara/api/service.py's module docstring for why no
business logic lives in the route handlers themselves.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    user_id: str = Field(..., description="Any stable identifier for the user; reused across turns.")
    message: str | None = Field(None, description="The user's message. Omit only when resuming with `decision`.")
    session_id: str | None = Field(
        None, description="Thread id from a previous turn. Required (with `decision`) to resume a paused turn."
    )
    decision: str | None = Field(
        None, description="'confirm' or 'reject' -- resumes a turn that is waiting on human confirmation."
    )


class ChatResponse(BaseModel):
    session_id: str
    requires_confirmation: bool
    intent: str | None = None
    message: str | None = Field(None, description="Prompt shown to the user when requires_confirmation is true.")
    compliance_text: str | None = Field(None, description="The recommendation text awaiting confirmation, if any.")
    card: dict[str, Any] | None = Field(None, description="The finalized Card, once the turn is complete.")


class ExpenseRequest(BaseModel):
    user_id: str
    message: str = Field(..., description="Free-text expense message, e.g. 'spent 500 on lunch'.")


class PlanRequest(BaseModel):
    user_id: str
    message: str | None = Field(None, description="Defaults to a full-plan request if omitted.")
    session_id: str | None = None
    decision: str | None = None


class TransactionOut(BaseModel):
    id: int
    category: str
    amount: float
    note: str | None = None
    created_at: str


class PlanOut(BaseModel):
    id: int
    intent: str
    confirmed: bool
    card: dict[str, Any]
    created_at: str


class HealthResponse(BaseModel):
    status: str
    llm_available: bool
    db_ok: bool
