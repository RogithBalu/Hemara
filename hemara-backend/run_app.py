"""Unified Hemara Application Runner.

Runs the Hemara Backend API (FastAPI + LangGraph) and integrates with the
Flutter frontend to serve the fullstack application on http://localhost:8731.
"""
import os
import sys
import subprocess
import webbrowser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
HEMARA_DIR = ROOT_DIR / "Hemara"
FRONTEND_DIR = ROOT_DIR / "hemarafrontend"
VENV_PYTHON = HEMARA_DIR / ".venv" / "Scripts" / "python.exe"


def main():
    print("=" * 60)
    print("  Starting Hemara Fullstack Application")
    print("=" * 60)

    python_exe = str(VENV_PYTHON) if VENV_PYTHON.exists() else sys.executable

    # Add Hemara to PYTHONPATH so modules are resolved properly
    env = os.environ.copy()
    env["PYTHONPATH"] = str(HEMARA_DIR) + os.path.pathsep + env.get("PYTHONPATH", "")
    env["USE_SQLITE"] = os.getenv("USE_SQLITE", "1")

    print("\n[1/2] Starting FastAPI Backend on http://localhost:8731 ...")
    print("      - Health Endpoint: http://localhost:8731/health")
    print("      - API Docs:        http://localhost:8731/docs\n")

    cmd = [
        python_exe,
        "-m",
        "uvicorn",
        "api:app",
        "--host",
        "0.0.0.0",
        "--port",
        "8731",
        "--reload",
    ]

    try:
        subprocess.run(cmd, cwd=str(HEMARA_DIR), env=env)
    except KeyboardInterrupt:
        print("\nStopping Hemara application.")


if __name__ == "__main__":
    main()
