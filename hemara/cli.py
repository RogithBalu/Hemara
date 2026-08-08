"""Hemara CLI — the runnable MVP entry point.

Two modes:
  python -m hemara.cli --demo    Scripted walkthrough exercising every agent
                                  and compliance component in one run.
  python -m hemara.cli           Interactive chat loop with a real onboarding
                                  (Consent Gate) flow.

Both modes go through the exact same graph (hemara/graph.py) -- the demo
just supplies its inputs non-interactively where the interactive mode would
prompt, so what you see in --demo is exactly what a live session does.
"""
from __future__ import annotations

import argparse
import sys
import uuid

# Windows consoles often default to a cp1252 stream that can't encode the
# rupee sign or em-dashes used in Hemara's output; force UTF-8 so the CLI
# works the same on Windows, macOS, and Linux without editing every string.
for _stream_name in ("stdout", "stderr"):
    _stream = getattr(sys, _stream_name)
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

from langgraph.types import Command

from hemara import db
from hemara.compliance import consent
from hemara.compliance.audit import dump_trail
from hemara.config import LOG_FILE
from hemara.graph import build_graph, new_initial_state
from hemara.logging_setup import get_logger, setup_logging

logger = get_logger("cli")

DEMO_USER_ID = "demo_user"


def _print_header(text: str) -> None:
    print("\n" + "=" * 78)
    print(text)
    print("=" * 78)


def _print_card(card: dict) -> None:
    if not card:
        print("(no card produced)")
        return
    status = "CONFIRMED" if card.get("confirmed") else "NOT CONFIRMED"
    print(f"\n--- Hemara Card [{card.get('intent')}] [{status}] ---")
    print(card.get("text", "").strip())
    flags = card.get("guardrail_flags")
    if flags:
        print(f"\nGuardrail flags: {flags}")
    trace = card.get("reasoning_trace") or []
    if trace:
        print("\nReasoning trace (why you're seeing this):")
        for step in trace:
            print(f"  - [{step['node']}] {step['summary']}")
    print("-" * 60)


def ensure_onboarded(user_id: str, *, interactive: bool) -> None:
    """Consent Gate — see hemara/compliance/consent.py. Nothing else runs
    for this user until this returns."""
    if consent.is_consented(user_id):
        return

    _print_header("Welcome to Hemara")
    print(consent.notice_text())
    if interactive:
        answer = input("\nDo you accept this privacy notice and disclaimer? [y/N]: ").strip().lower()
        if answer not in ("y", "yes"):
            print("Consent not given. Hemara cannot proceed without it. Exiting.")
            sys.exit(0)
    else:
        print("\n[--demo mode: auto-accepting for demonstration purposes]")

    consent.accept(user_id)


def run_turn(app, user_id: str, message: str, *, interactive: bool) -> dict:
    """Invokes the graph for one user message, handling the human-in-the-loop
    interrupt if the graph produced a recommendation that needs confirmation."""
    session_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": session_id}}
    state = new_initial_state(user_id, session_id, message)

    print(f"\n>>> {message}")
    result = app.invoke(state, config=config)

    while "__interrupt__" in result and result["__interrupt__"]:
        payload = result["__interrupt__"][0].value
        print(f"\n[Human-in-the-loop] {payload['message']}")
        print(payload["compliance_text"])
        if interactive:
            answer = input("\nConfirm this recommendation? [y/n]: ").strip().lower()
        else:
            answer = "y"
            print("\n[--demo mode: auto-confirming] y")
        result = app.invoke(Command(resume=answer), config=config)

    _print_card(result.get("card", {}))
    return result


def _seed_demo_profile() -> None:
    if db.get_user(DEMO_USER_ID):
        return
    db.upsert_user(
        DEMO_USER_ID,
        display_name="Demo User",
        monthly_income=70000,
        age=29,
        dependents=1,
        risk_appetite="moderate",
        health_conditions="[]",
        existing_cover_lakh=3,
        emergency_fund=15000,
    )
    logger.info("Seeded demo profile for %s", DEMO_USER_ID)


def run_demo() -> None:
    setup_logging()
    db.init_db()
    ensure_onboarded(DEMO_USER_ID, interactive=False)
    _seed_demo_profile()
    app = build_graph()

    _print_header("Hemara MVP — scripted walkthrough")
    print("This exercises every agent and compliance component in one run.")
    print(f"Full audit/operational log is being written to: {LOG_FILE}")

    run_turn(app, DEMO_USER_ID, "logged 450 for groceries", interactive=False)
    run_turn(app, DEMO_USER_ID, "logged 500 for groceries", interactive=False)
    run_turn(app, DEMO_USER_ID, "logged 6000 for groceries", interactive=False)  # should trip Anomaly Watch
    run_turn(app, DEMO_USER_ID, "how much should I budget for SIP?", interactive=False)
    run_turn(app, DEMO_USER_ID, "compare mutual fund options for me", interactive=False)
    run_turn(app, DEMO_USER_ID, "what health insurance cover do I need?", interactive=False)
    run_turn(app, DEMO_USER_ID, "give me a full plan", interactive=False)

    _print_header("Recent audit trail (also mirrored to logs/hemara.log)")
    for row in reversed(dump_trail(DEMO_USER_ID, limit=12)):
        print(f"  {row['created_at']} | {row['node']:<20} | {row['event']}")

    _print_header("Demo complete")
    print(f"Try interactive mode with: python -m hemara.cli")
    print(f"Inspect the full log at: {LOG_FILE}")


def run_interactive() -> None:
    setup_logging()
    db.init_db()
    user_id = input("Enter a user id (any name, reused across runs): ").strip() or "guest"
    ensure_onboarded(user_id, interactive=True)

    if not db.get_user(user_id):
        print("\nQuick profile setup (used only for local calculations, never sent externally as raw values):")
        income = float(input("Monthly income (Rs.): ") or 50000)
        age = int(input("Age: ") or 30)
        dependents = int(input("Number of dependents: ") or 0)
        risk = input("Risk appetite [low/moderate/high]: ").strip() or "moderate"
        emergency_fund = float(input("Current emergency fund savings (Rs.): ") or 0)
        existing_cover = float(input("Existing health insurance cover (lakh, 0 if none): ") or 0)
        db.upsert_user(
            user_id,
            display_name=user_id,
            monthly_income=income,
            age=age,
            dependents=dependents,
            risk_appetite=risk,
            health_conditions="[]",
            existing_cover_lakh=existing_cover,
            emergency_fund=emergency_fund,
        )

    app = build_graph()
    _print_header(f"Hemara — chatting as '{user_id}' (type 'quit' to exit)")
    print("Try: 'logged 500 for groceries', 'budget advice', 'compare mutual funds', 'insurance advice', 'full plan'")

    while True:
        try:
            message = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not message:
            continue
        if message.lower() in ("quit", "exit"):
            break
        run_turn(app, user_id, message, interactive=True)

    print("\nGoodbye.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Hemara — multi-agent personal finance MVP")
    parser.add_argument("--demo", action="store_true", help="Run the non-interactive scripted walkthrough")
    args = parser.parse_args()

    if args.demo:
        run_demo()
    else:
        run_interactive()


if __name__ == "__main__":
    main()
