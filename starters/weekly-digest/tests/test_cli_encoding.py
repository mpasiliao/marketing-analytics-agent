"""
Regression test for CLI Unicode-on-cp1252 crashes.

Before the fix, the weekly-digest CLIs would crash on Windows cp1252 consoles
when printing logs / narrative previews / markdown tables containing em dashes
and other non-ASCII characters. This test forces PYTHONIOENCODING=cp1252:strict
on subprocess startup; the CLI's UTF-8 reconfigure must run before any print().

`compute_metrics.py` is the simplest CLI to exercise (no Claude / no email
backend dependencies needed). Its markdown table output via `df.to_markdown()`
historically emits Unicode pipe/dash characters that crash on cp1252.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


STARTER_DIR = Path(__file__).resolve().parents[1]


def _cp1252_env() -> dict[str, str]:
    return {**os.environ, "PYTHONIOENCODING": "cp1252:strict"}


def test_compute_metrics_cli_survives_cp1252_console():
    """compute_metrics.py emits a markdown table to stdout. Must not crash on cp1252."""
    result = subprocess.run(
        [sys.executable, "compute_metrics.py", "--as-of", "2025-11-22"],
        cwd=STARTER_DIR,
        capture_output=True,
        timeout=60,
        env=_cp1252_env(),
    )
    assert result.returncode == 0, (
        f"compute_metrics.py crashed under cp1252:strict (exit {result.returncode})\n"
        f"stderr: {result.stderr.decode('utf-8', errors='replace')[-500:]}"
    )


def test_generate_cli_stub_mode_survives_cp1252_console():
    """generate.py in --stub mode runs the full pipeline (no Claude needed).
    Must not crash on cp1252 — exercises compute → narrate(stub) → file write paths.
    """
    result = subprocess.run(
        [sys.executable, "generate.py", "--stub", "--as-of", "2025-11-22"],
        cwd=STARTER_DIR,
        capture_output=True,
        timeout=60,
        env=_cp1252_env(),
    )
    assert result.returncode == 0, (
        f"generate.py --stub crashed under cp1252:strict (exit {result.returncode})\n"
        f"stderr: {result.stderr.decode('utf-8', errors='replace')[-500:]}"
    )
