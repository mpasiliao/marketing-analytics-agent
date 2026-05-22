"""
Tests for the cached query layer in lib/data.py.

These run real DuckDB queries against the committed sample CSVs, so they
catch SQL regressions (missing columns, broken stage filters, the kind of
"WHERE days_to_sql >= 0" guard we added in commit fdba8cf).

Streamlit's @st.cache_data decorator works when there's no Streamlit
runtime — it just warns about no runtime found and behaves as a pass-through.
"""
from __future__ import annotations

import sys
import warnings
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Suppress the "no Streamlit runtime found" warnings — expected outside the
# Streamlit server.
warnings.filterwarnings("ignore", message="No runtime found")

from lib.data import (  # noqa: E402
    FUNNEL_STAGES, MQL_STAGE, SQL_STAGE,
    kpi_overview, funnel_counts, cohort_mql_to_sql,
    velocity_by_cohort, attribution_journeys,
)


# ----------------------------------------------------------------------------
# kpi_overview
# ----------------------------------------------------------------------------

def test_kpi_overview_returns_expected_keys():
    kpi = kpi_overview()
    for key in ("mqls_total", "sqls_total", "accounts_count",
                "won_count", "won_arr", "open_pipeline"):
        assert key in kpi


def test_kpi_overview_against_samples():
    """Verify exact values against the committed sample CSVs.
    If the samples are changed intentionally, this test needs updating."""
    kpi = kpi_overview()
    assert kpi["mqls_total"] == 10
    assert kpi["sqls_total"] == 6
    assert kpi["accounts_count"] == 7
    assert kpi["won_count"] == 2


# ----------------------------------------------------------------------------
# funnel_counts
# ----------------------------------------------------------------------------

def test_funnel_counts_returns_one_row_per_stage_present():
    fc = funnel_counts()
    assert {"stage", "contact_count"} <= set(fc.columns)
    # Every stage in the result must be one we configured
    assert set(fc["stage"]) <= set(FUNNEL_STAGES), (
        f"unexpected stages: {set(fc['stage']) - set(FUNNEL_STAGES)}"
    )


def test_funnel_counts_includes_mql_stage():
    fc = funnel_counts()
    mql_row = fc[fc["stage"] == MQL_STAGE]
    assert len(mql_row) == 1, "expected exactly one row for MQL stage"
    # 5 contacts ever reached MQL per the sample stage_history
    assert mql_row["contact_count"].iloc[0] == 5


# ----------------------------------------------------------------------------
# cohort_mql_to_sql
# ----------------------------------------------------------------------------

def test_cohort_returns_expected_columns():
    ck = cohort_mql_to_sql("month")
    expected = {"cohort_period", "mql_count", "sql_count_in_30d",
                "sql_count_in_60d", "sql_count_in_90d", "conv_rate_90d_pct"}
    assert expected <= set(ck.columns)


def test_cohort_conversion_rates_within_bounds():
    """No cohort can have conversion > 100% — invariant against double-counting."""
    ck = cohort_mql_to_sql("month")
    for rate in ck["conv_rate_90d_pct"].dropna():
        assert 0 <= rate <= 100, f"impossible conv rate: {rate}"


def test_cohort_cumulative_buckets_are_monotonic():
    """30-day conversions must be ≤ 60-day must be ≤ 90-day."""
    ck = cohort_mql_to_sql("month")
    for _, row in ck.iterrows():
        assert row["sql_count_in_30d"] <= row["sql_count_in_60d"] <= row["sql_count_in_90d"]


def test_cohort_excludes_sql_before_mql():
    """
    Regression for commit fdba8cf finding #3: SQL transitions that predate
    MQL ones (dirty CRM backfill data) used to inflate conversion counts via
    the `<=90` filter. The CASE WHEN ... >= 0 guard prevents that — the bad
    row contributes to mql_count but not to any sql_count_in_Nd bucket.
    """
    ck = cohort_mql_to_sql("month")
    # Sample data is clean, so direct assertion: all sql counts are reasonable
    for _, row in ck.iterrows():
        assert row["sql_count_in_90d"] <= row["mql_count"], (
            f"sql_count exceeds mql_count in cohort {row['cohort_period']} — "
            "negative days_to_sql is leaking into the conversion count"
        )


# ----------------------------------------------------------------------------
# velocity_by_cohort
# ----------------------------------------------------------------------------

def test_velocity_returns_non_negative_median():
    """
    Regression for commit fdba8cf finding #3: without the `WHERE days_to_sql
    >= 0` guard, dirty data with SQL-before-MQL rows could push the median
    negative — a physically impossible "negative conversion time."
    """
    vc = velocity_by_cohort()
    for median in vc["median_days_to_sql"].dropna():
        assert median >= 0, f"impossible negative median velocity: {median}"


# ----------------------------------------------------------------------------
# attribution_journeys
# ----------------------------------------------------------------------------

def test_attribution_journeys_only_includes_closed_won():
    """Every journey row must come from an opp where is_closed_won = True."""
    aj = attribution_journeys()
    # Indirect check: the opp_ids must come from CW opps
    opps_csv = Path(__file__).resolve().parents[3] / "analytics-os" / "data" / "samples" / "opportunities.csv"
    opps = pd.read_csv(opps_csv)
    cw_opp_ids = set(opps[opps["is_closed_won"]]["opp_id"])
    journey_opp_ids = set(aj["opp_id"])
    assert journey_opp_ids <= cw_opp_ids, (
        f"non-closed-won opps in journeys: {journey_opp_ids - cw_opp_ids}"
    )


def test_attribution_journeys_excludes_post_opp_touches():
    """No touch may be later than its opp's created_date."""
    aj = attribution_journeys()
    assert (aj["days_before_opp"] >= 0).all(), (
        "post-opp touch is in attribution journey — that's sales activity, not marketing"
    )


def test_attribution_journeys_sequence_starts_at_1():
    """touch_seq is 1-indexed per opp."""
    aj = attribution_journeys()
    if aj.empty:
        pytest.skip("no closed-won journeys in samples")
    for opp_id, group in aj.groupby("opp_id"):
        assert group["touch_seq"].min() == 1, f"opp {opp_id} starts at seq {group['touch_seq'].min()}"
        assert group["touch_seq"].max() == group["total_touches"].iloc[0], (
            f"opp {opp_id} max seq != total_touches"
        )
