"""
Attribution models implemented against a touchpoint journey DataFrame.

Input: DataFrame from data.attribution_journeys() — one row per (opp, touchpoint)
       with columns: opp_id, arr, channel, touch_seq, total_touches, days_before_opp

Output: DataFrame with columns: channel, <model_name>_arr
        Sums attributed ARR per channel under the given model.

Models:
- first_touch    — 100% to seq=1
- last_touch     — 100% to seq=total_touches
- linear         — 1/n per touch
- u_shape        — 40% first + 40% last + 20% middle (evenly across middle touches)
- time_decay     — exponential decay, half-life configurable
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _per_opp_credit(journeys: pd.DataFrame, weight_col: str) -> pd.DataFrame:
    """Helper: multiply arr × weight per touchpoint, group by channel."""
    journeys = journeys.copy()
    journeys["credit"] = journeys["arr"] * journeys[weight_col]
    return (
        journeys.groupby("channel")["credit"].sum().reset_index()
        .rename(columns={"credit": "attributed_arr"})
        .sort_values("attributed_arr", ascending=False)
    )


def first_touch(journeys: pd.DataFrame) -> pd.DataFrame:
    j = journeys.copy()
    j["weight"] = (j["touch_seq"] == 1).astype(float)
    return _per_opp_credit(j, "weight")


def last_touch(journeys: pd.DataFrame) -> pd.DataFrame:
    j = journeys.copy()
    j["weight"] = (j["touch_seq"] == j["total_touches"]).astype(float)
    return _per_opp_credit(j, "weight")


def linear(journeys: pd.DataFrame) -> pd.DataFrame:
    j = journeys.copy()
    j["weight"] = 1.0 / j["total_touches"]
    return _per_opp_credit(j, "weight")


def u_shape(journeys: pd.DataFrame) -> pd.DataFrame:
    """40% first, 40% last, 20% spread across middle touches. Vectorized."""
    j = journeys.copy()
    n = j["total_touches"].to_numpy()
    seq = j["touch_seq"].to_numpy()
    # np.where handles the n=1 / n=2 / first-or-last / middle cases without
    # per-row Python — ~50x faster than .apply(axis=1) at 100k+ rows.
    j["weight"] = np.where(
        n == 1, 1.0,
        np.where(
            n == 2, 0.5,
            np.where((seq == 1) | (seq == n), 0.4, 0.2 / np.maximum(n - 2, 1)),
        ),
    )
    return _per_opp_credit(j, "weight")


def time_decay(journeys: pd.DataFrame, half_life_days: float = 14.0) -> pd.DataFrame:
    """Exponential decay: weight = 0.5 ** (days_before_opp / half_life), normalized per opp."""
    j = journeys.copy()
    j["raw_weight"] = np.power(0.5, j["days_before_opp"].astype(float) / half_life_days)
    # Normalize so each opp's weights sum to 1
    opp_totals = j.groupby("opp_id")["raw_weight"].transform("sum")
    j["weight"] = j["raw_weight"] / opp_totals.replace(0, 1)
    return _per_opp_credit(j, "weight")


# Model registry — used by the comparison view
MODELS = {
    "first_touch": first_touch,
    "last_touch": last_touch,
    "linear": linear,
    "u_shape": u_shape,
    "time_decay": time_decay,
}


def side_by_side(journeys: pd.DataFrame, half_life_days: float = 14.0) -> pd.DataFrame:
    """
    Returns a wide DataFrame with columns: channel, first_touch, last_touch, linear, u_shape, time_decay.
    Each column is the attributed ARR under that model.
    """
    result = None
    for name, fn in MODELS.items():
        if name == "time_decay":
            df = fn(journeys, half_life_days=half_life_days)
        else:
            df = fn(journeys)
        df = df.rename(columns={"attributed_arr": name})
        result = df if result is None else result.merge(df, on="channel", how="outer")
    return result.fillna(0).sort_values("u_shape", ascending=False).reset_index(drop=True)
