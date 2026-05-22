"""
Cross-starter integrations.

This module is the contract surface between `weekly-digest` and other starters
in the repo. The integration is filesystem-mediated — `weekly-digest` reads
artifacts written by other starters, not Python-level imports.

Currently integrated:
- `account-engagement-engine` — top heating accounts (via account-scores-*.csv)
- (Future) anomaly canary — recent findings via canary-log.md

Graceful by design: if an upstream starter hasn't run, the digest pipeline
continues without that section.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Literal

import pandas as pd

from .config import OUTPUT_DIR


log = logging.getLogger("weekly-digest.integrations")


# How to pick the "top accounts" to include in the digest narrative.
# Configurable per client — see TOP_ACCOUNTS_SELECTOR in config.py.
TopAccountsSelector = Literal[
    "by_score",                       # straight top-N by adjusted_score
    "by_wow_change",                  # top-N by week-over-week score change
    "above_threshold_by_score",       # only above-threshold, then top-N by score
    "above_threshold_by_wow",         # only above-threshold, then top-N by wow_change
]


# ----------------------------------------------------------------------------
# account-engagement-engine integration
# ----------------------------------------------------------------------------

def find_latest_account_scores(output_dir: Path | None = None) -> Path | None:
    """
    Return the path to the most-recent `account-scores-YYYY-MM-DD.csv` in
    OUTPUT_DIR, or None if none exist.
    """
    output_dir = output_dir or OUTPUT_DIR
    if not output_dir.exists():
        return None
    candidates = sorted(output_dir.glob("account-scores-*.csv"), reverse=True)
    return candidates[0] if candidates else None


def load_top_heating_accounts(
    n: int = 5,
    selector: TopAccountsSelector = "by_score",
    output_dir: Path | None = None,
) -> pd.DataFrame:
    """
    Load the latest account-scores CSV and return the top-N for digest inclusion.

    Returns an empty DataFrame if no scores file exists (gracefully — the
    digest continues without an accounts section).

    The returned columns are narrative-ready:
      rank, account_name, tier, score, wow_change (if present), top_signals
    """
    path = find_latest_account_scores(output_dir)
    if path is None:
        log.info("No account-scores CSV found — skipping top-accounts section")
        return pd.DataFrame()

    df = pd.read_csv(path)
    log.info(f"Loaded {len(df)} accounts from {path.name}; selector={selector}")

    # Apply the selector
    selected = _apply_selector(df, selector, n)

    # Compose narrative-ready columns. Be flexible about what columns are present.
    display = pd.DataFrame()
    display["rank"] = range(1, len(selected) + 1)
    display["account"] = selected.get(
        "company_name", selected.get("account_id", pd.Series(["?"] * len(selected)))
    ).values
    if "tier" in selected.columns:
        display["tier"] = selected["tier"].fillna("—").values
    display["score"] = selected["adjusted_score"].round(1).values
    if "wow_change" in selected.columns:
        display["wow_change"] = selected["wow_change"].fillna(0).round(1).values
    if "top_signals" in selected.columns:
        display["top_signals"] = selected["top_signals"].fillna("—").values

    return display


def _apply_selector(df: pd.DataFrame, selector: TopAccountsSelector, n: int) -> pd.DataFrame:
    """Apply the named selector and return the top-N rows."""
    working = df.copy()

    if selector == "by_score":
        return working.sort_values("adjusted_score", ascending=False).head(n)

    if selector == "by_wow_change":
        if "wow_change" not in working.columns:
            log.warning(
                "selector='by_wow_change' requested but wow_change column missing — "
                "falling back to by_score. Run score.py with --compare to populate."
            )
            return working.sort_values("adjusted_score", ascending=False).head(n)
        return working.sort_values("wow_change", ascending=False).head(n)

    if selector == "above_threshold_by_score":
        if "above_threshold" not in working.columns:
            log.warning("above_threshold column missing — falling back to by_score")
            return working.sort_values("adjusted_score", ascending=False).head(n)
        filtered = working[working["above_threshold"]]
        if filtered.empty:
            log.info("No accounts above threshold — falling back to by_score")
            return working.sort_values("adjusted_score", ascending=False).head(n)
        return filtered.sort_values("adjusted_score", ascending=False).head(n)

    if selector == "above_threshold_by_wow":
        if "above_threshold" not in working.columns or "wow_change" not in working.columns:
            log.warning(
                "above_threshold or wow_change missing — falling back to by_score"
            )
            return working.sort_values("adjusted_score", ascending=False).head(n)
        filtered = working[working["above_threshold"]]
        if filtered.empty:
            return working.sort_values("adjusted_score", ascending=False).head(n)
        return filtered.sort_values("wow_change", ascending=False).head(n)

    raise ValueError(f"Unknown TopAccountsSelector: {selector!r}")
