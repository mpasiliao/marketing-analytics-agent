"""
Account engagement scoring CLI.

Reads touchpoints + accounts from the configured DATA_DIR, computes scores,
and writes a ranked CSV to OUTPUT_DIR.

Usage:
    python score.py                          # use current time as as-of
    python score.py --as-of 2026-05-22       # use specific date for time decay
    python score.py --top 25                 # print top 25 to stdout
    python score.py --output ranked.csv      # custom output file
    python score.py --compare PRIOR.csv      # also compute WoW changes
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.config import DATA_DIR, OUTPUT_DIR, HAND_TO_SALES_THRESHOLD
from lib.scoring import compute_account_scores


def _csv_path(name: str) -> str:
    return str((DATA_DIR / name)).replace("\\", "/")


def load_inputs() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load touchpoints + accounts via DuckDB (handles CSV type inference cleanly)."""
    con = duckdb.connect(":memory:")
    touchpoints = con.execute(
        f"SELECT * FROM read_csv_auto('{_csv_path('touchpoints.csv')}', sample_size=-1)"
    ).df()
    accounts = con.execute(
        f"SELECT * FROM read_csv_auto('{_csv_path('accounts.csv')}', sample_size=-1)"
    ).df()
    return touchpoints, accounts


def main() -> int:
    parser = argparse.ArgumentParser(description="Compute account engagement scores")
    parser.add_argument("--as-of", type=str, default=None,
                        help="Reference date (YYYY-MM-DD). Default: now (UTC).")
    parser.add_argument("--top", type=int, default=10,
                        help="Print top-N to stdout (default 10)")
    parser.add_argument("--output", type=str, default=None,
                        help="Output CSV path (default: OUTPUT_DIR/account-scores-YYYY-MM-DD.csv)")
    parser.add_argument("--compare", type=str, default=None,
                        help="Path to a prior-week ranked CSV for WoW comparison")
    args = parser.parse_args()

    if args.as_of:
        as_of = datetime.fromisoformat(args.as_of).replace(tzinfo=timezone.utc)
    else:
        as_of = datetime.now(timezone.utc)

    print(f"Computing scores as of {as_of.isoformat()}", file=sys.stderr)
    print(f"Reading from {DATA_DIR}", file=sys.stderr)

    touchpoints, accounts = load_inputs()
    if touchpoints.empty:
        print("No touchpoints found — nothing to score.", file=sys.stderr)
        return 1

    scores = compute_account_scores(touchpoints, accounts, as_of=as_of)

    # Compare to prior week if requested
    if args.compare:
        prior = pd.read_csv(args.compare)
        scores = scores.merge(
            prior[["account_id", "adjusted_score"]].rename(
                columns={"adjusted_score": "prior_score"}
            ),
            on="account_id", how="left",
        )
        scores["wow_change"] = scores["adjusted_score"] - scores["prior_score"].fillna(0)

    # Write output
    output_path = (
        Path(args.output)
        if args.output
        else OUTPUT_DIR / f"account-scores-{as_of.date().isoformat()}.csv"
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    scores.to_csv(output_path, index=False)
    print(f"Wrote {len(scores)} accounts → {output_path}", file=sys.stderr)

    # Print top-N to stdout
    above_threshold_count = int(scores["above_threshold"].sum())
    print(f"\nTop {args.top} accounts by adjusted score:")
    print(f"({above_threshold_count} accounts above threshold ≥ {HAND_TO_SALES_THRESHOLD})\n")

    display_cols = ["rank", "account_id"]
    if "company_name" in scores.columns:
        display_cols.append("company_name")
    if "tier" in scores.columns:
        display_cols.append("tier")
    display_cols.extend(["adjusted_score", "n_signals", "n_contacts", "above_threshold", "top_signals"])
    if "wow_change" in scores.columns:
        display_cols.append("wow_change")

    pd.set_option("display.max_colwidth", 60)
    pd.set_option("display.width", 200)
    print(scores[display_cols].head(args.top).to_string(index=False))

    return 0


if __name__ == "__main__":
    sys.exit(main())
