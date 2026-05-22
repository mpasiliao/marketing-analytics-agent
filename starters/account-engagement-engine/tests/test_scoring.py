"""
Tests for the account engagement scoring math.

Focuses on the highest-risk pieces: time decay correctness, per-contact cap,
threshold detection, and surge logic.

Run with: pytest tests/
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.config import HAND_TO_SALES_THRESHOLD, CONTACT_CAP_PCT, MAX_AGE_DAYS
from lib.scoring import compute_account_scores, newly_above_threshold


AS_OF = datetime(2026, 5, 22, tzinfo=timezone.utc)


def _touchpoint(account_id, contact_id, days_ago, channel, asset="", tp_id=None):
    return {
        "touchpoint_id": tp_id or f"{account_id}-{contact_id}-{days_ago}-{channel}",
        "contact_id": contact_id,
        "account_id": account_id,
        "timestamp": AS_OF - timedelta(days=days_ago),
        "channel": channel,
        "asset": asset,
    }


def test_empty_input_returns_empty_frame():
    df = pd.DataFrame(columns=["touchpoint_id", "contact_id", "account_id",
                                "timestamp", "channel", "asset"])
    result = compute_account_scores(df, accounts=None, as_of=AS_OF)
    assert result.empty


def test_single_demo_request_today_gets_full_weight():
    """A demo_request touchpoint today should produce account_score ≈ 50."""
    df = pd.DataFrame([
        _touchpoint("a1", "c1", days_ago=0, channel="demo", asset="demo-request-form"),
    ])
    result = compute_account_scores(df, as_of=AS_OF)
    assert len(result) == 1
    # Weight=50, decay=1.0 (zero days), no cap effect with single contact
    assert result.iloc[0]["account_score"] == pytest.approx(50.0, abs=0.01)


def test_time_decay_halves_after_one_half_life():
    """A demo_request 30 days ago (1 half-life) should be ≈ 25."""
    df = pd.DataFrame([
        _touchpoint("a1", "c1", days_ago=30, channel="demo", asset="demo-request-form"),
    ])
    result = compute_account_scores(df, as_of=AS_OF)
    assert result.iloc[0]["account_score"] == pytest.approx(25.0, abs=0.5)


def test_signals_older_than_max_age_excluded():
    """Touchpoints older than MAX_AGE_DAYS should not contribute to score."""
    df = pd.DataFrame([
        _touchpoint("a1", "c1", days_ago=MAX_AGE_DAYS + 1, channel="demo", asset="demo-request-form"),
    ])
    result = compute_account_scores(df, as_of=AS_OF)
    # Either empty or score is 0 — both are acceptable handling
    assert result.empty or result.iloc[0]["account_score"] == pytest.approx(0.0, abs=0.01)


def test_cap_skipped_for_single_contact_accounts():
    """
    Regression: the per-contact cap math (each contact ≤ CONTACT_CAP_PCT of
    total) degenerates for single-contact accounts — the lone contact IS
    100% of the total, so the formula clips them to 60% of themselves.
    Suppresses legitimate threshold alerts. The cap must skip single-contact
    accounts entirely.
    """
    df = pd.DataFrame([
        _touchpoint("a1", "lone", days_ago=0, channel="demo", asset="demo-request-form"),
    ])
    result = compute_account_scores(df, as_of=AS_OF)
    # Full demo_request weight (50.0), zero days decay, NO cap
    assert result.iloc[0]["account_score"] == pytest.approx(50.0, abs=0.01)


def test_per_contact_cap_prevents_one_champion_domination():
    """
    If an account has one super-engaged champion + several mildly-engaged
    contacts, the champion's contribution should be capped at CONTACT_CAP_PCT
    of the account total. The capped account_score must be strictly less than
    the uncapped sum.

    Setup:
    - Champion: 3 same-day demo requests → contact_score = 3 × 50 × 1.0 = 150
    - Each of c2/c3/c4: 1 event touchpoint → tof_content weight 2 × 1.0 = 2

    Uncapped account total = 150 + 6 = 156.
    With CONTACT_CAP_PCT = 0.6: champion clipped to min(150, 0.6 × 156) = 93.6.
    Capped account total = 93.6 + 6 = 99.6 — strictly less than 156.
    """
    rows = [
        _touchpoint("a1", "champion", days_ago=0, channel="demo", asset="demo-request-form", tp_id="ch1"),
        _touchpoint("a1", "champion", days_ago=0, channel="demo", asset="demo-request-form", tp_id="ch2"),
        _touchpoint("a1", "champion", days_ago=0, channel="demo", asset="demo-request-form", tp_id="ch3"),
        # event channel → tof_content (weight 2), not mid_intent_content
        _touchpoint("a1", "c2", days_ago=0, channel="event", asset=""),
        _touchpoint("a1", "c3", days_ago=0, channel="event", asset=""),
        _touchpoint("a1", "c4", days_ago=0, channel="event", asset=""),
    ]
    df = pd.DataFrame(rows)
    result = compute_account_scores(df, as_of=AS_OF)

    actual_score = result.iloc[0]["account_score"]
    uncapped_total = 150 + 2 + 2 + 2  # = 156

    assert actual_score < uncapped_total, (
        f"cap not applied: account_score {actual_score} should be < {uncapped_total}"
    )
    expected_capped = CONTACT_CAP_PCT * uncapped_total + 2 + 2 + 2  # 93.6 + 6 = 99.6
    assert actual_score == pytest.approx(expected_capped, abs=0.01), (
        f"capped account_score {actual_score} != expected {expected_capped}"
    )


def test_threshold_flag_set_correctly():
    """An account scoring above the threshold should have above_threshold=True."""
    rows = [
        # 2 demo requests today + 2 mid-intent → comfortably above threshold
        _touchpoint("a_above", "c1", days_ago=1, channel="demo", asset="demo-request-form"),
        _touchpoint("a_above", "c2", days_ago=1, channel="demo", asset="demo-request-form"),
        # 1 tof_content today → well below threshold
        _touchpoint("a_below", "c3", days_ago=0, channel="content", asset="blog/awareness"),
    ]
    df = pd.DataFrame(rows)
    result = compute_account_scores(df, as_of=AS_OF)

    above_row = result[result["account_id"] == "a_above"].iloc[0]
    below_row = result[result["account_id"] == "a_below"].iloc[0]

    assert above_row["adjusted_score"] > HAND_TO_SALES_THRESHOLD
    assert above_row["above_threshold"] == True
    assert below_row["adjusted_score"] < HAND_TO_SALES_THRESHOLD
    assert below_row["above_threshold"] == False


def test_newly_above_threshold_detects_crossings():
    """An account above-threshold this run but not in prior should be flagged."""
    current = pd.DataFrame([
        {"account_id": "a1", "above_threshold": True,  "adjusted_score": 90, "tier": "tier-1",
         "n_signals": 5, "n_contacts": 2, "top_signals": "demo_request"},
        {"account_id": "a2", "above_threshold": True,  "adjusted_score": 80, "tier": "tier-2",
         "n_signals": 3, "n_contacts": 1, "top_signals": "high_intent_content"},
        {"account_id": "a3", "above_threshold": False, "adjusted_score": 60, "tier": "tier-2",
         "n_signals": 2, "n_contacts": 1, "top_signals": "mid_intent_content"},
    ])
    prior = pd.DataFrame([
        {"account_id": "a1", "above_threshold": True},   # was already above
        {"account_id": "a2", "above_threshold": False},  # crossed!
        {"account_id": "a3", "above_threshold": False},
    ])

    newly = newly_above_threshold(current, prior)
    assert len(newly) == 1
    assert newly.iloc[0]["account_id"] == "a2"


def test_tier_multiplier_applied():
    """Tier-1 multiplier (1.0) vs tier-2 (0.9) should differ adjusted_score."""
    # Identical signals on two accounts, one tier-1, one tier-2
    df = pd.DataFrame([
        _touchpoint("acc_t1", "c1", days_ago=0, channel="demo", asset="demo-request-form"),
        _touchpoint("acc_t2", "c2", days_ago=0, channel="demo", asset="demo-request-form"),
    ])
    accounts = pd.DataFrame([
        {"account_id": "acc_t1", "tier": "tier-1", "company_name": "Tier1 Co"},
        {"account_id": "acc_t2", "tier": "tier-2", "company_name": "Tier2 Co"},
    ])
    result = compute_account_scores(df, accounts=accounts, as_of=AS_OF)
    t1_row = result[result["account_id"] == "acc_t1"].iloc[0]
    t2_row = result[result["account_id"] == "acc_t2"].iloc[0]

    # Raw scores equal; adjusted differs by tier multiplier (1.0 vs 0.9)
    assert t1_row["account_score"] == pytest.approx(t2_row["account_score"], abs=0.01)
    assert t1_row["adjusted_score"] > t2_row["adjusted_score"]
    assert t2_row["adjusted_score"] == pytest.approx(t1_row["adjusted_score"] * 0.9, abs=0.01)
