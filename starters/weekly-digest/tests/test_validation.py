"""
Tests for the anti-hallucination validator.

The validator is the safety net between Claude's narrative and the CMO's inbox.
If it produces false positives (flagging legitimate numbers) the orchestrator
will retry forever. If it produces false negatives (missing hallucinated
numbers), the wrong digest ships.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.validation import extract_numbers, table_numbers, validate, is_acceptable


# ----------------------------------------------------------------------------
# extract_numbers
# ----------------------------------------------------------------------------

def test_extract_integers():
    assert extract_numbers("MQLs: 312") == {"312"}


def test_extract_decimals_and_currency():
    nums = extract_numbers("Closed-won was $87,500 at 22.5% conversion.")
    assert "87500" in nums
    assert "22.5" in nums


def test_extract_negative_and_signed():
    nums = extract_numbers("Down -12% from last quarter, up +8% WoW.")
    assert "-12" in nums or "12" in nums
    assert "8" in nums or "+8" in nums


def test_extract_no_numbers_in_pure_prose():
    assert extract_numbers("Marketing continues to outperform expectations.") == set()


def test_extract_does_not_pull_digits_from_tier_labels():
    """
    Regression test for a real bug: the validator was treating the `-1` in
    `tier-1` as a signed number, producing false-positive validation failures
    when the narrator legitimately mentioned tier labels.
    """
    nums = extract_numbers("Globex (tier-1) and Acme (tier-2) are top accounts")
    assert nums == set(), f"tier labels leaked into number extraction: {nums}"


def test_extract_does_not_pull_digits_from_quarter_labels():
    """Q4 / Q1 should not be treated as numbers either."""
    nums = extract_numbers("Q4 review showed Q1 growth")
    assert nums == set(), f"quarter labels leaked: {nums}"


def test_extract_handles_words_with_embedded_numbers():
    """Words like 'COVID-19' should not yield 19 / -19."""
    nums = extract_numbers("Compared to COVID-19 era patterns")
    assert "19" not in nums and "-19" not in nums, f"embedded digits leaked: {nums}"


def test_extract_strips_leading_plus_sign():
    """
    Regression: stub narrator outputs "+8% WoW" via f-string ":+.0f". The
    extracted token used to be "+8", which never matched table-sourced "8"
    forms. Validator must normalize away the explicit-positive prefix.
    """
    nums = extract_numbers("MQLs at 312 (+8% WoW)")
    assert "8" in nums, f"expected unsigned 8 in nums, got {nums}"
    assert "+8" not in nums


def test_extract_keeps_leading_minus_sign():
    """The negative sign IS semantically meaningful — keep it."""
    nums = extract_numbers("MQLs at 290 (-12% WoW)")
    assert "-12" in nums or "12" in nums
    # canonical_number_forms produces both signed and abs forms, so either is OK


def test_extract_does_not_swallow_trailing_sentence_period():
    """
    Regression: 'MQLs reached 40.' (period at end of sentence) used to extract
    '40.' as a token, which then failed validation because the source table
    only had '40' / '40.0' / '40.00' forms — not '40.'.
    """
    nums = extract_numbers("MQLs reached 40. Closed-Won ARR was 50.")
    assert "40" in nums and "50" in nums
    assert "40." not in nums and "50." not in nums, f"trailing period leaked: {nums}"


# ----------------------------------------------------------------------------
# table_numbers
# ----------------------------------------------------------------------------

def test_table_numbers_basic():
    df = pd.DataFrame([{"metric": "MQL", "this_week": 312, "prior_week": 290}])
    nums = table_numbers(df)
    assert "312" in nums
    assert "290" in nums


def test_table_numbers_includes_deltas():
    """The validator should accept WoW deltas computed from this_week/prior_week."""
    df = pd.DataFrame([{"metric": "MQL", "this_week": 100, "prior_week": 80}])
    nums = table_numbers(df)
    # Absolute diff = 20; pct diff = 25%
    assert "20" in nums
    assert "25" in nums or "25.0" in nums


def test_table_numbers_skips_nan():
    df = pd.DataFrame([{"metric": "X", "this_week": 50, "prior_week": float("nan")}])
    nums = table_numbers(df)
    assert "50" in nums
    # NaN shouldn't appear
    assert "nan" not in nums


# ----------------------------------------------------------------------------
# is_acceptable
# ----------------------------------------------------------------------------

def test_years_acceptable():
    assert is_acceptable("2024")
    assert is_acceptable("2026")


def test_small_counts_NOT_acceptable():
    """
    Regression: a previous version allowed all 0–31 whole numbers through as
    "day-of-month or small counts." In practice this let hallucinated
    percentages and counts like "12%" or "3 deals" pass validation without
    being in the source table.
    """
    assert not is_acceptable("3")
    assert not is_acceptable("12")
    assert not is_acceptable("15")
    assert not is_acceptable("31")


def test_arbitrary_large_number_not_acceptable():
    assert not is_acceptable("87500")
    assert not is_acceptable("312")


# ----------------------------------------------------------------------------
# validate end-to-end
# ----------------------------------------------------------------------------

def test_validate_clean_narrative_passes():
    """A narrative using only table values + WoW deltas should pass."""
    table = pd.DataFrame([{"metric": "MQL", "this_week": 100, "prior_week": 80}])
    narrative = "MQL volume reached 100 this week, up from 80 prior — a 25% increase."
    unsourced = validate(narrative, table)
    assert unsourced == [], f"unexpected unsourced: {unsourced}"


def test_validate_hallucinated_number_caught():
    """If Claude invents 318 when the table says 312, validate should catch it."""
    table = pd.DataFrame([{"metric": "MQL", "this_week": 312, "prior_week": 290}])
    narrative = "MQL volume reached 318 this week (the table says 312, but the agent invented 318)."
    unsourced = validate(narrative, table)
    assert "318" in unsourced, f"expected 318 to be flagged, got {unsourced}"


def test_validate_catches_hallucinated_small_percentage():
    """
    Regression: a narrative saying "MQL volume fell 12% this week" used to
    pass validation against a table whose actual WoW delta is something else
    entirely — because 12 was on the "small whole numbers always OK" allowlist.
    """
    # Table where the actual WoW delta is +22 (≈ 7.6%), not -12%
    table = pd.DataFrame([{"metric": "MQL", "this_week": 312, "prior_week": 290}])
    bad = "MQL volume fell 12% this week."
    unsourced = validate(bad, table)
    assert "12" in unsourced, f"hallucinated 12% should be flagged, got {unsourced}"


def test_validate_allows_years_in_text():
    table = pd.DataFrame([{"metric": "MQL", "this_week": 312, "prior_week": 290}])
    narrative = "Comparing to Q1 2026, MQL is up by 22 to 312."
    unsourced = validate(narrative, table)
    assert "2026" not in unsourced


def test_validate_extra_allowed():
    """If the orchestrator passes extra allowed numbers (e.g., anomaly z-scores), accept them."""
    table = pd.DataFrame([{"metric": "MQL", "this_week": 312, "prior_week": 290}])
    narrative = "Anomaly detection flagged a -3.1 z-score on Tuesday."
    # Without extra_allowed, -3.1 / 3.1 isn't in the table
    unsourced_default = validate(narrative, table)
    assert "3.1" in unsourced_default or "-3.1" in unsourced_default

    # With extra_allowed, it's accepted
    unsourced_allowed = validate(narrative, table, extra_allowed={"3.1", "-3.1"})
    assert "3.1" not in unsourced_allowed and "-3.1" not in unsourced_allowed
