"""
Compute the weekly metric table — the input to the narrative.

Standalone usage (writes table to stdout as markdown):
    python compute_metrics.py
    python compute_metrics.py --as-of 2026-05-22
    python compute_metrics.py --json out.json
"""
from __future__ import annotations

import sys

# Force UTF-8 on stdout/stderr so non-ASCII chars in markdown table output
# don't crash on Windows cp1252 consoles. errors="replace" substitutes
# unmappable chars with "?" instead of raising — safe for cron.
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass

import argparse
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.config import DATA_DIR


def _csv_path(name: str) -> str:
    return str((DATA_DIR / name)).replace("\\", "/")


def compute_weekly_metrics(as_of: date | None = None) -> pd.DataFrame:
    """
    Compute this-week / prior-week values for the standard metric set.

    Returns DataFrame with columns: metric, this_week, prior_week.
    """
    as_of = as_of or date.today()
    # "This week" = the 7 days ending at as_of (exclusive of as_of+1)
    this_start = as_of - timedelta(days=6)
    prior_end = this_start - timedelta(days=1)
    prior_start = prior_end - timedelta(days=6)

    con = duckdb.connect(":memory:")

    contacts = _csv_path("contacts.csv")
    opps = _csv_path("opportunities.csv")

    rows = []

    def _count_in_window(table: str, date_col: str, start: date, end: date) -> int:
        result = con.execute(
            f"""
            SELECT COUNT(*) AS n
            FROM read_csv_auto('{table}', sample_size=-1)
            WHERE {date_col} BETWEEN DATE '{start}' AND DATE '{end}'
            """
        ).fetchone()
        return int(result[0]) if result else 0

    def _sum_in_window(table: str, value_col: str, date_col: str,
                        start: date, end: date, where: str = "") -> float:
        extra = f" AND {where}" if where else ""
        result = con.execute(
            f"""
            SELECT COALESCE(SUM({value_col}), 0) AS s
            FROM read_csv_auto('{table}', sample_size=-1)
            WHERE {date_col} BETWEEN DATE '{start}' AND DATE '{end}'{extra}
            """
        ).fetchone()
        return float(result[0]) if result else 0.0

    # MQLs
    rows.append({
        "metric": "MQLs",
        "this_week": _count_in_window(contacts, "first_mql_date", this_start, as_of),
        "prior_week": _count_in_window(contacts, "first_mql_date", prior_start, prior_end),
    })

    # SQLs
    rows.append({
        "metric": "SQLs",
        "this_week": _count_in_window(contacts, "first_sql_date", this_start, as_of),
        "prior_week": _count_in_window(contacts, "first_sql_date", prior_start, prior_end),
    })

    # Pipeline created (ARR)
    rows.append({
        "metric": "Pipeline created (ARR)",
        "this_week": _sum_in_window(opps, "arr", "created_date", this_start, as_of),
        "prior_week": _sum_in_window(opps, "arr", "created_date", prior_start, prior_end),
    })

    # Closed-Won ARR
    rows.append({
        "metric": "Closed-Won ARR",
        "this_week": _sum_in_window(opps, "arr", "close_date", this_start, as_of,
                                     where="is_closed_won = true"),
        "prior_week": _sum_in_window(opps, "arr", "close_date", prior_start, prior_end,
                                     where="is_closed_won = true"),
    })

    # New opportunities (count)
    rows.append({
        "metric": "Opportunities created",
        "this_week": _count_in_window(opps, "created_date", this_start, as_of),
        "prior_week": _count_in_window(opps, "created_date", prior_start, prior_end),
    })

    return pd.DataFrame(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute the weekly metric table")
    parser.add_argument("--as-of", type=str, default=None,
                        help="Last day of the 'this week' window (YYYY-MM-DD)")
    parser.add_argument("--json", type=str, default=None,
                        help="Also write JSON to this path")
    args = parser.parse_args()

    as_of_date = date.fromisoformat(args.as_of) if args.as_of else date.today()

    df = compute_weekly_metrics(as_of_date)
    print(df.to_markdown(index=False))

    if args.json:
        Path(args.json).write_text(
            json.dumps(df.to_dict(orient="records"), indent=2, default=str),
            encoding="utf-8",
        )
        print(f"\nWrote {args.json}", file=sys.stderr)

    return 0


if __name__ == "__main__":
    sys.exit(main())
