#!/usr/bin/env python3
"""Project Vitruvian - one-command start.

    python start.py

Creates the virtual environment if it is missing, installs the pinned
dependencies on first run, then serves the application - backend and
prebuilt interface together - at http://127.0.0.1:8000

Requires Python 3.11 or 3.12, and an internet connection the first time only.
Nothing else: the interface is already built and the pose models are already
included, so there is no Node.js step and nothing further to download.

Written with no third-party imports so it runs before anything is installed.
"""

from __future__ import annotations

import os
import platform
import subprocess
import sys
import venv
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV = ROOT / "backend" / ".venv"
LOCK = ROOT / "backend" / "requirements.lock.txt"
STAMP = VENV / ".vitruvian-installed"

HOST = "127.0.0.1"
PORT = 8000

MIN_VERSION = (3, 11)
MAX_VERSION = (3, 13)  # exclusive


def fail(message: str) -> None:
    print(f"\n  {message}\n")
    raise SystemExit(1)


def venv_python() -> Path:
    if platform.system() == "Windows":
        return VENV / "Scripts" / "python.exe"
    return VENV / "bin" / "python"


def check_python() -> None:
    current = sys.version_info[:2]
    if not (MIN_VERSION <= current < MAX_VERSION):
        fail(
            f"Python {current[0]}.{current[1]} was found, but this project needs "
            f"3.11 or 3.12.\n"
            f"  Windows:  winget install Python.Python.3.11\n"
            f"  macOS:    brew install python@3.11\n"
            f"  Then run:  py -3.11 start.py    (Windows)\n"
            f"             python3.11 start.py  (macOS/Linux)"
        )


def run(args: list[str], description: str) -> None:
    print(f"  {description}")
    result = subprocess.run(args, cwd=ROOT)
    if result.returncode != 0:
        fail(f"Failed while {description.lower()}")


def ensure_environment() -> Path:
    python = venv_python()

    if not python.exists():
        print("  Creating the virtual environment (once)...")
        venv.EnvBuilder(with_pip=True, clear=False).create(VENV)

    # The stamp records that the lock file was installed successfully, so a
    # second run starts immediately instead of re-resolving every dependency.
    if not STAMP.exists():
        if not LOCK.is_file():
            fail(f"The dependency lock file is missing: {LOCK}")
        run(
            [str(python), "-m", "pip", "install", "--upgrade", "pip", "--quiet"],
            "Updating pip",
        )
        run(
            [str(python), "-m", "pip", "install", "-r", str(LOCK), "--quiet"],
            "Installing dependencies (a minute or two, once)",
        )
        STAMP.write_text("ok", encoding="utf-8")

    return python


def ensure_database(python: Path) -> None:
    database = ROOT / "data" / "vitruvian.db"
    if database.exists():
        return
    print("  Creating and seeding the database (once)...")
    seed = ROOT / "backend" / "scripts" / "seed_db.py"
    subprocess.run([str(python), str(seed)], cwd=ROOT / "backend", check=False)


def main() -> None:
    print("\n  PROJECT VITRUVIAN")
    print("  " + "=" * 44)

    check_python()
    python = ensure_environment()
    ensure_database(python)

    url = f"http://{HOST}:{PORT}"
    print(f"\n  Starting at {url}")
    print("  Press Ctrl+C to stop.\n")

    # Opening the browser is a convenience, not a requirement; a headless or
    # locked-down machine should still start the server.
    try:
        webbrowser.open(url)
    except Exception:
        pass

    environment = {**os.environ, "PYTHONPATH": str(ROOT / "backend")}
    try:
        subprocess.run(
            [
                str(python),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                HOST,
                "--port",
                str(PORT),
            ],
            cwd=ROOT / "backend",
            env=environment,
            check=False,
        )
    except KeyboardInterrupt:
        print("\n  Stopped.\n")


if __name__ == "__main__":
    main()
