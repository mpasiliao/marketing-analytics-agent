"""
Account engagement scoring math.

Pipeline (per Chapter 08):
  1. classify each touchpoint into a signal category
  2. compute time-decayed weight per touchpoint
  3. sum to contact-level scores
  4. apply per-contact cap, sum to account-level score
  5. apply tier multiplier
  6. detect surges (current vs rolling baseline)
"""
from __future__ import annotations

from datetime import datetime, timezone

import numpy as np
import pandas as pd

from .config import (
    WEIGHTS, HALF_LIVES, MAX_AGE_DAYS, CONTACT_CAP_PCT,
    TIER_MULTIPLIERS, HAND_TO_SALES_THRESHOLD,
    SURGE_WINDOW_WEEKS, SURGE_Z_THRESHOLD,
)
from .signals import channel_to_category


# Schema of the empty-result DataFrame returned by compute_account_scores when
# there's nothing to score. Centralized so the two early-exit paths can't drift.
_EMPTY_SCORE_COLS: tuple[str, ...] = (
    "account_id", "account_score", "adjusted_score",
    "n_signals", "n_contacts", "above_threshold", "top_signals",
)


def _empty_scores() -> pd.DataFrame:
    return pd.DataFrame(columns=list(_EMPTY_SCORE_COLS))


def _ensure_utc(ts: pd.Series) -> pd.Series:
    # Coerce mixed-tz / naive timestamps to one UTC axis so arithmetic is valid.
    return pd.to_datetime(ts, errors="coerce", utc=True)


def display_columns(scores: pd.DataFrame) -> list[str]:
    """
    Column order for analyst-facing displays (CLI top-N, viewer leaderboard).
    Returns only columns that exist on `scores`, so optional ones (tier,
    company_name, wow_change) are included when present.
    """
    cols = ["rank", "account_id"]
    for opt in ("company_name", "tier"):
        if opt in scores.columns:
            cols.append(opt)
    cols.extend(["adjusted_score", "n_signals", "n_contacts", "above_threshold", "top_signals"])
    if "wow_change" in scores.columns:
        cols.append("wow_change")
    return cols


def compute_account_scores(
    touchpoints: pd.DataFrame,
    accounts: pd.DataFrame | None = None,
    as_of: datetime | None = None,
) -> pd.DataFrame:
    """
    Compute account-level engagement scores.

    Args:
        touchpoints: DataFrame with at least: contact_id, account_id, timestamp,
                     channel, asset
        accounts:    Optional accounts DataFrame for tier lookup (columns:
                     account_id, tier, company_name). If None, no tier adjustment.
        as_of:       Reference timestamp for time decay. Defaults to now (UTC).

    Returns:
        DataFrame: account_id, company_name (if accounts provided), tier (if provided),
                   account_score, adjusted_score, n_signals, n_contacts,
                   above_threshold (bool), top_signals (str)
    """
    as_of = as_of or datetime.now(timezone.utc)

    df = touchpoints.copy()
    df = df[df["account_id"].notna()]
    if df.empty:
        return _empty_scores()

    # Step 1: classify. List comprehension over the two columns is ~20x faster
    # than df.apply(axis=1) on touchpoint datasets in the 100k+ row range.
    channels = df["channel"].fillna("").tolist()
    assets = df.get("asset", pd.Series("", index=df.index)).fillna("").tolist()
    df["category"] = [channel_to_category(c, a) for c, a in zip(channels, assets)]

    # Step 2: time-decayed weight
    df["timestamp"] = _ensure_utc(df["timestamp"])
    df["days_since"] = (as_of - df["timestamp"]).dt.total_seconds() / 86400.0

    # Drop signals older than max age
    df = df[df["days_since"].notna() & (df["days_since"] <= MAX_AGE_DAYS) & (df["days_since"] >= 0)]
    if df.empty:
        return _empty_scores()

    df["base_weight"] = df["category"].map(WEIGHTS).fillna(0.0)
    df["half_life"] = df["category"].map(HALF_LIVES).fillna(14.0)
    df["weight_today"] = df["base_weight"] * np.power(0.5, df["days_since"] / df["half_life"])

    # Step 3: contact-level scores
    contact_scores = (
        df.groupby(["account_id", "contact_id"], dropna=False)["weight_today"]
          .sum()
          .reset_index(name="contact_score")
    )

    # Step 4: account roll-up with per-contact cap. Fully vectorized.
    # The cap prevents one super-active champion from dominating an account's
    # score when *multiple* contacts are engaged. With exactly one contact,
    # there's no one to dominate over — that contact IS the account's signal,
    # so the cap is skipped (capping a single-contact account at 60% of itself
    # would just suppress legitimate engagement).
    account_totals = contact_scores.groupby("account_id")["contact_score"].transform("sum")
    contact_counts = contact_scores.groupby("account_id")["contact_score"].transform("count")
    raw = contact_scores["contact_score"].to_numpy()
    capped = np.where(
        contact_counts.to_numpy() > 1,
        np.minimum(raw, CONTACT_CAP_PCT * account_totals.to_numpy()),
        raw,
    )
    rolled = (
        pd.DataFrame({"account_id": contact_scores["account_id"], "_capped": capped})
          .groupby("account_id")["_capped"].sum()
          .reset_index(name="account_score")
    )

    # Counts for context
    counts = (
        df.groupby("account_id")
          .agg(n_signals=("touchpoint_id", "count") if "touchpoint_id" in df.columns
                          else ("timestamp", "count"),
               n_contacts=("contact_id", lambda s: s.dropna().nunique()))
          .reset_index()
    )
    rolled = rolled.merge(counts, on="account_id", how="left")

    # Top signal categories (most-weighted)
    top_cats = (
        df.groupby(["account_id", "category"])["weight_today"]
          .sum()
          .reset_index()
          .sort_values(["account_id", "weight_today"], ascending=[True, False])
          .groupby("account_id")["category"]
          .apply(lambda s: ", ".join(s.head(3)))
          .reset_index(name="top_signals")
    )
    rolled = rolled.merge(top_cats, on="account_id", how="left")

    # Step 5: tier adjustment
    if accounts is not None and "tier" in accounts.columns:
        merge_cols = ["account_id", "tier"]
        if "company_name" in accounts.columns:
            merge_cols.append("company_name")
        rolled = rolled.merge(accounts[merge_cols], on="account_id", how="left")
        rolled["tier_multiplier"] = rolled["tier"].map(TIER_MULTIPLIERS).fillna(1.0)
        rolled["adjusted_score"] = rolled["account_score"] * rolled["tier_multiplier"]
    else:
        rolled["adjusted_score"] = rolled["account_score"]

    rolled["above_threshold"] = rolled["adjusted_score"] >= HAND_TO_SALES_THRESHOLD

    # Sort by adjusted score, descending
    rolled = rolled.sort_values("adjusted_score", ascending=False).reset_index(drop=True)
    rolled.insert(0, "rank", rolled.index + 1)

    return rolled


def detect_surges(
    current_scores: pd.DataFrame,
    history: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """
    Compare current account scores to a historical baseline.

    Args:
        current_scores: Output of compute_account_scores() for the current run.
        history:        DataFrame with columns: account_id, week (date), score
                        for the last N weeks. If None, surge detection is skipped.

    Returns:
        DataFrame: account_id, current_score, baseline_mean, baseline_std,
                   z_score, is_surge (bool)
    """
    if history is None or history.empty:
        out = current_scores[["account_id", "adjusted_score"]].copy()
        out = out.rename(columns={"adjusted_score": "current_score"})
        out["baseline_mean"] = np.nan
        out["baseline_std"] = np.nan
        out["z_score"] = np.nan
        out["is_surge"] = False
        return out

    baseline = (
        history.groupby("account_id")["score"]
               .agg(["mean", "std"])
               .reset_index()
               .rename(columns={"mean": "baseline_mean", "std": "baseline_std"})
    )

    out = current_scores[["account_id", "adjusted_score"]].rename(
        columns={"adjusted_score": "current_score"}
    ).merge(baseline, on="account_id", how="left")

    out["z_score"] = (out["current_score"] - out["baseline_mean"]) / out["baseline_std"].replace(0, np.nan)
    out["is_surge"] = out["z_score"].fillna(0) > SURGE_Z_THRESHOLD
    return out


def newly_above_threshold(
    current_scores: pd.DataFrame,
    prior_scores: pd.DataFrame | None,
) -> pd.DataFrame:
    """
    Return accounts that just crossed the hand-to-sales threshold this run
    (above-threshold now, below-threshold in the prior run).
    """
    if prior_scores is None or prior_scores.empty:
        return current_scores[current_scores["above_threshold"]].copy()

    prior_above = set(
        prior_scores[prior_scores["above_threshold"]]["account_id"].tolist()
    )
    current_above = current_scores[current_scores["above_threshold"]].copy()
    return current_above[~current_above["account_id"].isin(prior_above)].copy()
