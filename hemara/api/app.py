"""FastAPI application exposing Hemara over HTTP.

Every route is a thin wrapper around hemara/api/service.py, which is the
only module that talks to the graph/db/compliance layers (see that module's
docstring). No agent or graph logic is duplicated here -- this file only
does request/response translation.

Run with:
    uvicorn hemara.api.app:app --reload
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI, HTTPException

from hemara.api import service
from hemara.api.schemas import (
    ChatRequest,
    ChatResponse,
    ExpenseRequest,
    HealthResponse,
    PlanOut,
    PlanRequest,
    TransactionOut,
)
from hemara.logging_setup import get_logger

logger = get_logger("api.app")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Compiles the graph and ensures the DB schema exists once, at
    # process start, instead of lazily on the first request.
    service.get_graph_app()
    yield
    # Shutdown: Add any cleanup logic here if needed in the future


app = FastAPI(
    title="Hemara API",
    description="Multi-agent personal finance MVP (LangGraph + FastAPI).",
    version="0.1.0",
    lifespan=lifespan,
)


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(**service.health_check())


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    if not request.message and not (request.session_id and request.decision):
        raise HTTPException(
            status_code=400,
            detail="Provide 'message' for a new turn, or 'session_id' + 'decision' to resume a paused one.",
        )
    result = service.handle_turn(
        user_id=request.user_id,
        message=request.message,
        session_id=request.session_id,
        decision=request.decision,
    )
    return ChatResponse(**result)


@app.post("/api/expense", response_model=ChatResponse)
def log_expense(request: ExpenseRequest) -> ChatResponse:
    """Convenience endpoint for expense logging -- routes through the same
    graph turn as /api/chat (the orchestrator classifies the intent from
    the message text; see hemara/agents/orchestrator.py)."""
    result = service.handle_turn(
        user_id=request.user_id,
        message=request.message,
        session_id=None,
        decision=None,
    )
    return ChatResponse(**result)


@app.post("/api/plan", response_model=ChatResponse)
def create_plan(request: PlanRequest) -> ChatResponse:
    """Starts (or resumes, via session_id + decision) a full_plan turn.
    Defaults the message to a full-plan request so callers can just POST
    {"user_id": ...} to kick one off."""
    message = request.message if request.message is not None else "give me a full plan"
    result = service.handle_turn(
        user_id=request.user_id,
        message=message,
        session_id=request.session_id,
        decision=request.decision,
    )
    return ChatResponse(**result)


@app.get("/api/plan/{user_id}", response_model=Optional[PlanOut])
def get_plan(user_id: str):
    plan = service.get_plan(user_id)
    if plan is None:
        return None
    return PlanOut(**plan)


@app.get("/api/transactions/{user_id}", response_model=list[TransactionOut])
def get_transactions(user_id: str) -> list[TransactionOut]:
    return [TransactionOut(**t) for t in service.get_transactions(user_id)]
