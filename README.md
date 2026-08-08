# Hemara

Multi-agent personal finance MVP (LangGraph + FastAPI).

## Install

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"          # or: pip install -r requirements.txt
cp .env.example .env             # optional -- runs fully offline without a key
```

## Run

CLI (scripted demo, exercises every agent):
```bash
python -m hemara.cli --demo
```

CLI (interactive chat):
```bash
python -m hemara.cli
```

API server:
```bash
uvicorn hemara.api.app:app --reload
```
Endpoints: `GET /api/health`, `POST /api/chat`, `POST /api/expense`,
`POST /api/plan`, `GET /api/plan/{user_id}`, `GET /api/transactions/{user_id}`.

## Test

```bash
python -m pytest
```

No `ANTHROPIC_API_KEY` is required to run the app or the tests -- without a
key, Hemara runs in fully offline/deterministic phrasing mode (see
`hemara/llm.py`); the tests additionally mock the `anthropic` SDK directly
in `tests/test_llm.py`.

## Remaining limitations

- The API auto-provisions a default profile + consent on a user's first
  call (see `hemara/api/service.py` docstring) instead of a dedicated
  onboarding/consent endpoint -- same simplification `--demo` mode makes.
