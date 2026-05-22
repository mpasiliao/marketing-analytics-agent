"""
Shared data layer for the pipeline-waterfall dashboard.

All cached DuckDB queries and configurable per-client constants live here.
Streamlit pages should import from this module — never read CSVs directly.

Per-client customization (the spots where YOUR domain knowledge matters):
- DATA_DIR — path to the CSV exports (defaults to repo samples)
- FUNNEL_STAGES — your client's funnel stage names, in order
- ATTRIBUTION_MODEL — which attribution model to highlight on the attribution page
- ANOMALY_METRICS — which metrics the canary monitors
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import duckdb
import pandas as pd
import streamlit as st


# ============================================================================
# Per-client configuration — customize these for each client engagement
# ============================================================================

# Repo root is two parents up from this file (starters/pipeline-waterfall/lib/data.py)
REPO_ROOT: Path = Path(__file__).resolve().parents[3]

# Override via env var: PIPELINE_WATERFALL_DATA_DIR=/path/to/client/data/clean
# Default: committed sample CSVs (runnable out of the box)
DATA_DIR: Path = Path(
    os.environ.get("PIPELINE_WATERFALL_DATA_DIR", REPO_ROOT / "analytics-os" / "data" / "samples")
)

# Two qualifying-stage values referenced by name in the cohort + velocity
# queries. Centralized here so a per-client rename (e.g. "mql" instead of
# "marketingqualifiedlead") is a one-line change.
MQL_STAGE: str = "marketingqualifiedlead"
SQL_STAGE: str = "salesqualifiedlead"

# Funnel stage values as they appear in the contacts.lifecycle_stage column.
# Order matters — first = top of funnel, last = closed-won.
# TODO: replace with your client's actual stage names from analytics-os/definitions/funnel.md
FUNNEL_STAGES: list[str] = [
    "subscriber",
    "lead",
    MQL_STAGE,
    SQL_STAGE,
    "opportunity",
    "customer",
]

# Human-readable display labels for the stages above
FUNNEL_STAGE_LABELS: dict[str, str] = {
    "subscriber": "Subscriber",
    "lead": "Lead",
    MQL_STAGE: "MQL",
    SQL_STAGE: "SQL",
    "opportunity": "Opportunity",
    "customer": "Closed Won",
}

# Which attribution model to use as the "primary" view on the attribution page.
# Pick one of: "first_touch", "last_touch", "linear", "u_shape", "time_decay"
# Per `analytics-os/definitions/attribution.md`.
PrimaryAttributionModel = Literal["first_touch", "last_touch", "linear", "u_shape", "time_decay"]
ATTRIBUTION_MODEL: PrimaryAttributionModel = "u_shape"

# Time-decay half-life in days (only used if ATTRIBUTION_MODEL == "time_decay")
TIME_DECAY_HALF_LIFE_DAYS: float = 14.0


# ============================================================================
# Paths to the CSVs used by the dashboard
# ============================================================================

def csv_path(name: str) -> str:
    """Return a CSV path that DuckDB can read. Quote-safe for embedding in SQL."""
    return str(DATA_DIR / name).replace("\\", "/")


# ============================================================================
# Cached loaders
# ============================================================================

@st.cache_resource
def get_duckdb_connection() -> duckdb.DuckDBPyConnection:
    """One DuckDB in-memory connection per Streamlit session."""
    return duckdb.connect(":memory:")


@st.cache_data(ttl=3600, show_spinner=False)
def load_contacts() -> pd.DataFrame:
    con = get_duckdb_connection()
    return con.execute(
        f"SELECT * FROM read_csv_auto('{csv_path('contacts.csv')}', sample_size=-1)"
    ).df()


@st.cache_data(ttl=3600, show_spinner=False)
def load_accounts() -> pd.DataFrame:
    con = get_duckdb_connection()
    return con.execute(
        f"SELECT * FROM read_csv_auto('{csv_path('accounts.csv')}', sample_size=-1)"
    ).df()


@st.cache_data(ttl=3600, show_spinner=False)
def load_opportunities() -> pd.DataFrame:
    con = get_duckdb_connection()
    return con.execute(
        f"SELECT * FROM read_csv_auto('{csv_path('opportunities.csv')}', sample_size=-1)"
    ).df()


@st.cache_data(ttl=3600, show_spinner=False)
def load_touchpoints() -> pd.DataFrame:
    con = get_duckdb_connection()
    return con.execute(
        f"SELECT * FROM read_csv_auto('{csv_path('touchpoints.csv')}', sample_size=-1)"
    ).df()


@st.cache_data(ttl=3600, show_spinner=False)
def load_stage_history() -> pd.DataFrame:
    con = get_duckdb_connection()
    return con.execute(
        f"SELECT * FROM read_csv_auto('{csv_path('stage_history.csv')}', sample_size=-1)"
    ).df()


# ============================================================================
# Computed queries (cached)
# ============================================================================

@st.cache_data(ttl=3600, show_spinner=False)
def kpi_overview() -> dict[str, int | float]:
    """Top-line counts for the home page KPI strip."""
    con = get_duckdb_connection()
    contacts = csv_path("contacts.csv")
    opps = csv_path("opportunities.csv")
    accounts = csv_path("accounts.csv")

    row = con.execute(
        f"""
        SELECT
            (SELECT COUNT(*) FROM '{contacts}' WHERE first_mql_date IS NOT NULL) AS mqls_total,
            (SELECT COUNT(*) FROM '{contacts}' WHERE first_sql_date IS NOT NULL) AS sqls_total,
            (SELECT COUNT(*) FROM '{accounts}') AS accounts_count,
            (SELECT COUNT(*) FROM '{opps}' WHERE is_closed_won) AS won_count,
            (SELECT COALESCE(SUM(arr), 0) FROM '{opps}' WHERE is_closed_won) AS won_arr,
            (SELECT COALESCE(SUM(arr), 0) FROM '{opps}'
                WHERE opp_stage NOT IN ('Closed Won', 'Closed Lost')) AS open_pipeline
        """
    ).df().iloc[0]
    return row.to_dict()


@st.cache_data(ttl=3600, show_spinner=False)
def funnel_counts() -> pd.DataFrame:
    """
    Returns one row per funnel stage with the count of distinct contacts who
    ever reached that stage (from stage_history).
    """
    con = get_duckdb_connection()
    hist = csv_path("stage_history.csv")
    stages_csv = ", ".join(f"'{s}'" for s in FUNNEL_STAGES)

    return con.execute(
        f"""
        WITH ever_reached AS (
            SELECT DISTINCT entity_id, to_stage
            FROM '{hist}'
            WHERE to_stage IN ({stages_csv})
        )
        SELECT
            to_stage AS stage,
            COUNT(DISTINCT entity_id) AS contact_count
        FROM ever_reached
        GROUP BY to_stage
        """
    ).df()


@st.cache_data(ttl=3600, show_spinner=False)
def cohort_mql_to_sql(cohort_grain: str = "month") -> pd.DataFrame:
    """
    MQL → SQL cohort table.
    Columns: cohort_period, mql_count, sql_count_in_30d/60d/90d, conv_rate_90d_pct
    """
    con = get_duckdb_connection()
    hist = csv_path("stage_history.csv")

    return con.execute(
        f"""
        WITH first_mql AS (
            SELECT entity_id, MIN(changed_at) AS mql_at
            FROM '{hist}' WHERE to_stage = '{MQL_STAGE}'
            GROUP BY entity_id
        ),
        first_sql AS (
            SELECT entity_id, MIN(changed_at) AS sql_at
            FROM '{hist}' WHERE to_stage = '{SQL_STAGE}'
            GROUP BY entity_id
        ),
        pairs AS (
            SELECT
                DATE_TRUNC('{cohort_grain}', m.mql_at) AS cohort_period,
                -- Negative days mean the SQL transition predates the MQL one
                -- (typically a dirty CRM backfill). Coerce to NULL so they
                -- don't inflate conversion counts via the <=90 filter below.
                CASE WHEN DATE_DIFF('day', m.mql_at, s.sql_at) >= 0
                     THEN DATE_DIFF('day', m.mql_at, s.sql_at)
                     ELSE NULL END AS days_to_sql
            FROM first_mql m LEFT JOIN first_sql s USING (entity_id)
        )
        SELECT
            cohort_period,
            COUNT(*) AS mql_count,
            COUNT(*) FILTER (WHERE days_to_sql IS NOT NULL AND days_to_sql <= 30) AS sql_count_in_30d,
            COUNT(*) FILTER (WHERE days_to_sql IS NOT NULL AND days_to_sql <= 60) AS sql_count_in_60d,
            COUNT(*) FILTER (WHERE days_to_sql IS NOT NULL AND days_to_sql <= 90) AS sql_count_in_90d,
            ROUND(100.0 * COUNT(*) FILTER (WHERE days_to_sql IS NOT NULL AND days_to_sql <= 90)
                  / NULLIF(COUNT(*), 0), 1) AS conv_rate_90d_pct
        FROM pairs
        GROUP BY cohort_period
        ORDER BY cohort_period
        """
    ).df()


@st.cache_data(ttl=3600, show_spinner=False)
def velocity_by_cohort() -> pd.DataFrame:
    """Median days from MQL to SQL by cohort month."""
    con = get_duckdb_connection()
    hist = csv_path("stage_history.csv")

    return con.execute(
        f"""
        WITH first_mql AS (
            SELECT entity_id, MIN(changed_at) AS mql_at
            FROM '{hist}' WHERE to_stage = '{MQL_STAGE}' GROUP BY entity_id
        ),
        first_sql AS (
            SELECT entity_id, MIN(changed_at) AS sql_at
            FROM '{hist}' WHERE to_stage = '{SQL_STAGE}' GROUP BY entity_id
        )
        SELECT
            DATE_TRUNC('month', m.mql_at) AS cohort_month,
            MEDIAN(DATE_DIFF('day', m.mql_at, s.sql_at)) AS median_days_to_sql,
            COUNT(*) AS converted_count
        FROM first_mql m JOIN first_sql s USING (entity_id)
        -- Exclude entities whose SQL transition predates the MQL one. Backfills
        -- and admin edits cause this and would skew the median negative.
        WHERE DATE_DIFF('day', m.mql_at, s.sql_at) >= 0
        GROUP BY cohort_month
        ORDER BY cohort_month
        """
    ).df()


@st.cache_data(ttl=3600, show_spinner=False)
def attribution_journeys() -> pd.DataFrame:
    """
    Returns one row per (closed-won opp, touchpoint) pair, with sequence info.
    This is the input every attribution model takes — see lib.attribution.
    """
    con = get_duckdb_connection()
    opps = csv_path("opportunities.csv")
    tps = csv_path("touchpoints.csv")

    return con.execute(
        f"""
        SELECT
            o.opp_id,
            o.account_id,
            o.arr,
            t.touchpoint_id,
            t.timestamp,
            t.channel,
            t.asset,
            ROW_NUMBER() OVER (PARTITION BY o.opp_id ORDER BY t.timestamp) AS touch_seq,
            COUNT(*) OVER (PARTITION BY o.opp_id) AS total_touches,
            DATE_DIFF('day', t.timestamp, o.created_date) AS days_before_opp
        FROM '{opps}' o
        JOIN '{tps}' t
            ON t.account_id = o.account_id
           AND t.timestamp <= o.created_date
        WHERE o.is_closed_won
        ORDER BY o.opp_id, t.timestamp
        """
    ).df()
