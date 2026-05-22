"""
Tests for cross-starter integrations.

These verify the filesystem contract between `account-engagement-engine` (which
writes ranked CSVs) and `weekly-digest` (which reads them). Graceful behavior
when no upstream artifact exists is the critical invariant.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.integrations import (
    find_latest_account_scores,
    load_top_heating_accounts,
    _apply_selector,
)


# ----------------------------------------------------------------------------
# find_latest_account_scores
# ----------------------------------------------------------------------------

def test_find_returns_none_when_directory_missing(tmp_path):
    nonexistent = tmp_path / "does_not_exist"
    assert find_latest_account_scores(nonexistent) is None


def test_find_returns_none_when_no_scores(tmp_path):
    # Empty directory exists but has no account-scores-*.csv
    (tmp_path / "weekly-digest-2026-05-22.md").write_text("not a scores file")
    assert find_latest_account_scores(tmp_path) is None


def test_find_picks_most_recent(tmp_path):
    """The sort works lexically because the filenames are ISO dates."""
    (tmp_path / "account-scores-2026-05-15.csv").write_text("x")
    (tmp_path / "account-scores-2026-05-22.csv").write_text("x")
    (tmp_path / "account-scores-2026-05-08.csv").write_text("x")
    latest = find_latest_account_scores(tmp_path)
    assert latest is not None
    assert latest.name == "account-scores-2026-05-22.csv"


# ----------------------------------------------------------------------------
# load_top_heating_accounts
# ----------------------------------------------------------------------------

def test_load_returns_empty_when_no_scores_file(tmp_path):
    """The critical graceful-degrade invariant."""
    result = load_top_heating_accounts(output_dir=tmp_path)
    assert result.empty
    assert isinstance(result, pd.DataFrame)


def _make_scores_csv(tmp_path: Path, name: str = "account-scores-2026-05-22.csv") -> Path:
    """Write a realistic ranked CSV (matches the shape score.py produces)."""
    df = pd.DataFrame([
        {"rank": 1, "account_id": "a001", "company_name": "Globex",
         "tier": "tier-1", "adjusted_score": 125.0, "n_signals": 8, "n_contacts": 3,
         "above_threshold": True,  "top_signals": "demo_request, high_intent_content",
         "wow_change":  30.0},
        {"rank": 2, "account_id": "a002", "company_name": "Acme Corp",
         "tier": "tier-2", "adjusted_score": 90.0,  "n_signals": 5, "n_contacts": 2,
         "above_threshold": True,  "top_signals": "demo_request, mid_intent_content",
         "wow_change":  -5.0},
        {"rank": 3, "account_id": "a003", "company_name": "Initech",
         "tier": "tier-2", "adjusted_score": 70.0,  "n_signals": 4, "n_contacts": 1,
         "above_threshold": False, "top_signals": "mid_intent_content",
         "wow_change":  45.0},
        {"rank": 4, "account_id": "a004", "company_name": "Hooli",
         "tier": "tier-1", "adjusted_score": 50.0,  "n_signals": 3, "n_contacts": 1,
         "above_threshold": False, "top_signals": "tof_content",
         "wow_change":   2.0},
    ])
    path = tmp_path / name
    df.to_csv(path, index=False)
    return path


def test_load_default_selector_returns_top_by_score(tmp_path):
    _make_scores_csv(tmp_path)
    result = load_top_heating_accounts(n=3, selector="by_score", output_dir=tmp_path)
    assert len(result) == 3
    # First account is the top scorer
    assert result.iloc[0]["account"] == "Globex"
    assert result.iloc[0]["score"] == 125.0


def test_load_by_wow_change_picks_largest_change(tmp_path):
    _make_scores_csv(tmp_path)
    result = load_top_heating_accounts(n=2, selector="by_wow_change", output_dir=tmp_path)
    assert len(result) == 2
    # Initech has the biggest WoW change (+45)
    assert result.iloc[0]["account"] == "Initech"


def test_load_above_threshold_filters_correctly(tmp_path):
    _make_scores_csv(tmp_path)
    result = load_top_heating_accounts(
        n=10, selector="above_threshold_by_score", output_dir=tmp_path
    )
    # Only Globex (125) and Acme (90) are above 75. Initech (70) and Hooli (50) excluded.
    assert len(result) == 2
    assert set(result["account"]) == {"Globex", "Acme Corp"}


def test_load_returns_narrative_ready_columns(tmp_path):
    _make_scores_csv(tmp_path)
    result = load_top_heating_accounts(n=2, output_dir=tmp_path)
    # Must have these columns for the stub narrator + Claude prompt
    assert "account" in result.columns
    assert "tier" in result.columns
    assert "score" in result.columns
    # Rank is reset to 1..N for the digest (not the full leaderboard rank)
    assert list(result["rank"]) == [1, 2]


# ----------------------------------------------------------------------------
# _apply_selector — selector logic in isolation
# ----------------------------------------------------------------------------

def test_apply_selector_falls_back_when_wow_missing(tmp_path):
    """If the user asks for by_wow_change but the CSV lacks the column, fall back gracefully."""
    df = pd.DataFrame([
        {"account_id": "a1", "adjusted_score": 100, "above_threshold": True},
        {"account_id": "a2", "adjusted_score": 50,  "above_threshold": False},
    ])
    # No wow_change column — should fall back to by_score
    result = _apply_selector(df, "by_wow_change", n=2)
    assert result.iloc[0]["account_id"] == "a1"  # ordered by score


def test_apply_selector_unknown_raises():
    df = pd.DataFrame([{"adjusted_score": 1}])
    with pytest.raises(ValueError):
        _apply_selector(df, "nonsense", n=1)


# ----------------------------------------------------------------------------
# End-to-end: integration runs and produces narrative-ready output
# ----------------------------------------------------------------------------

def test_integration_with_stub_narrator(tmp_path, monkeypatch):
    """Top accounts loaded via integration → fed into stub_narrative → validates clean."""
    from narrate import stub_narrative
    from lib.validation import validate

    # Write a scores CSV
    _make_scores_csv(tmp_path)
    top = load_top_heating_accounts(n=3, output_dir=tmp_path)

    # A minimal metric table
    metrics = pd.DataFrame([
        {"metric": "MQLs", "this_week": 50, "prior_week": 40},
    ])
    narrative = stub_narrative(metrics, top_accounts=top)

    # The narrative should include account names but no unsourced numbers
    # (stub deliberately doesn't print score values to keep validation clean)
    assert "Globex" in narrative
    assert "Top heating accounts" in narrative

    unsourced = validate(narrative, metrics)
    assert unsourced == [], f"integration produced unsourced numbers: {unsourced}"
