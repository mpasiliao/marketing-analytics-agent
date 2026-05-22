"""
Regression tests for CLI Unicode-on-cp1252 crashes.

Before the fix, `score.py` and `alerts.py` crashed on Windows cp1252 consoles
when printing the ">=" symbol or em dashes — breaking unattended cron jobs and
any chained `score.py && alerts.py` invocation.

We test the fix by forcing PYTHONIOENCODING=cp1252:strict on the subprocess,
which makes Python start with the same crash-prone encoding regardless of
host OS. The CLI scripts must then reconfigure stdout/stderr to UTF-8 before
any print() runs.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pytest


STARTER_DIR = Path(__file__).resolve().parents[1]


def _cp1252_env() -> dict[str, str]:
    """Subprocess environment that forces cp1252:strict encoding at startup."""
    return {**os.environ, "PYTHONIOENCODING": "cp1252:strict"}


def test_score_cli_survives_cp1252_console():
    """Reproduce the bug environment: cp1252:strict stdout. Script must not crash."""
    result = subprocess.run(
        [sys.executable, "score.py"],
        cwd=STARTER_DIR,
        capture_output=True,
        timeout=60,
        env=_cp1252_env(),
    )
    assert result.returncode == 0, (
        f"score.py crashed under cp1252:strict (exit {result.returncode})\n"
        f"stderr: {result.stderr.decode('utf-8', errors='replace')[-500:]}"
    )


def test_alerts_cli_survives_cp1252_console_empty_path():
    """alerts.py with no above-threshold accounts — the empty-message path."""
    with tempfile.TemporaryDirectory() as td:
        empty_csv = Path(td) / "empty_scores.csv"
        # Need at least one row with above_threshold=False to exercise the empty
        # "no accounts crossed" message path
        pd.DataFrame([
            {"rank": 1, "account_id": "a1", "adjusted_score": 10.0,
             "above_threshold": False, "n_signals": 1, "n_contacts": 1,
             "top_signals": "tof_content"},
        ]).to_csv(empty_csv, index=False)

        result = subprocess.run(
            [sys.executable, "alerts.py", "--current", str(empty_csv)],
            cwd=STARTER_DIR,
            capture_output=True,
            timeout=60,
            env=_cp1252_env(),
        )
        assert result.returncode == 0, (
            f"alerts.py (empty) crashed under cp1252:strict (exit {result.returncode})\n"
            f"stderr: {result.stderr.decode('utf-8', errors='replace')[-500:]}"
        )


def test_alerts_cli_survives_cp1252_console_with_findings():
    """alerts.py with newly-above-threshold accounts — the path that emits em dashes and ≥."""
    with tempfile.TemporaryDirectory() as td:
        current = Path(td) / "current.csv"
        prior = Path(td) / "prior.csv"
        pd.DataFrame([
            {"rank": 1, "account_id": "a1", "company_name": "Globex",
             "tier": "tier-1", "adjusted_score": 125.0,
             "n_signals": 8, "n_contacts": 3, "above_threshold": True,
             "top_signals": "demo_request, high_intent_content"},
        ]).to_csv(current, index=False)
        pd.DataFrame([{"account_id": "a1", "above_threshold": False}]).to_csv(prior, index=False)

        result = subprocess.run(
            [sys.executable, "alerts.py", "--current", str(current), "--prior", str(prior)],
            cwd=STARTER_DIR,
            capture_output=True,
            timeout=60,
            env=_cp1252_env(),
        )
        assert result.returncode == 0, (
            f"alerts.py (with findings) crashed under cp1252:strict (exit {result.returncode})\n"
            f"stderr: {result.stderr.decode('utf-8', errors='replace')[-500:]}"
        )
