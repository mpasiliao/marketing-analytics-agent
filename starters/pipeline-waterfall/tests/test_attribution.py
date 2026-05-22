"""
Tests for the attribution module.

The math here is the most error-prone part of the dashboard — five different
models with overlapping but distinct credit-distribution rules. The
conservation invariant (every model's column sums to total ARR) is the
single most-important property; if any model leaks or double-counts, the
side-by-side comparison becomes uninterpretable.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lib.attribution import (
    MODELS, side_by_side,
    first_touch, last_touch, linear, u_shape, time_decay,
)


# Two opps with varying touch counts. Easy to verify the math by hand.
#   opp1: 3 touches (organic → content → demo), ARR $100K
#   opp2: 2 touches (paid → demo), ARR $50K
# Total ARR = $150K
JOURNEYS = pd.DataFrame([
    {"opp_id": "o1", "arr": 100000, "channel": "organic", "touch_seq": 1, "total_touches": 3, "days_before_opp": 60},
    {"opp_id": "o1", "arr": 100000, "channel": "content", "touch_seq": 2, "total_touches": 3, "days_before_opp": 30},
    {"opp_id": "o1", "arr": 100000, "channel": "demo",    "touch_seq": 3, "total_touches": 3, "days_before_opp": 5},
    {"opp_id": "o2", "arr": 50000,  "channel": "paid",    "touch_seq": 1, "total_touches": 2, "days_before_opp": 20},
    {"opp_id": "o2", "arr": 50000,  "channel": "demo",    "touch_seq": 2, "total_touches": 2, "days_before_opp": 3},
])
TOTAL_ARR = 150000


# ----------------------------------------------------------------------------
# Conservation: each model's column-sum equals total ARR (no leakage)
# ----------------------------------------------------------------------------

@pytest.mark.parametrize("model_name", list(MODELS.keys()))
def test_each_model_conserves_total_arr(model_name):
    fn = MODELS[model_name]
    result = fn(JOURNEYS, half_life_days=14.0) if model_name == "time_decay" else fn(JOURNEYS)
    actual = result["attributed_arr"].sum()
    assert actual == pytest.approx(TOTAL_ARR, abs=1), (
        f"{model_name} attribution leaked: {actual} != {TOTAL_ARR}"
    )


# ----------------------------------------------------------------------------
# Per-model semantics
# ----------------------------------------------------------------------------

def test_first_touch_credits_earliest_touch_per_opp():
    result = first_touch(JOURNEYS)
    organic = result[result["channel"] == "organic"]["attributed_arr"].iloc[0]
    paid = result[result["channel"] == "paid"]["attributed_arr"].iloc[0]
    # opp1's first touch is organic → $100K; opp2's first touch is paid → $50K
    assert organic == 100000
    assert paid == 50000


def test_last_touch_credits_latest_touch_per_opp():
    result = last_touch(JOURNEYS)
    demo = result[result["channel"] == "demo"]["attributed_arr"].iloc[0]
    # Both opps end on demo → $100K + $50K = $150K
    assert demo == 150000


def test_linear_splits_equally_per_opp():
    result = linear(JOURNEYS)
    # opp1: $100K / 3 = ~33.3K per touch; opp2: $50K / 2 = $25K per touch
    # demo appears in both: 33.3K + 25K = ~58.3K
    demo = result[result["channel"] == "demo"]["attributed_arr"].iloc[0]
    assert demo == pytest.approx(100000 / 3 + 50000 / 2, abs=0.01)


def test_u_shape_single_touch_journey_gets_full_credit():
    """When the only touch IS the journey, that touch gets 100%."""
    single = pd.DataFrame([
        {"opp_id": "o1", "arr": 25000, "channel": "organic",
         "touch_seq": 1, "total_touches": 1, "days_before_opp": 1},
    ])
    result = u_shape(single)
    assert result["attributed_arr"].iloc[0] == 25000


def test_u_shape_two_touch_journey_splits_evenly():
    """With 2 touches, U-shape collapses to 50/50 (no middle exists)."""
    two = pd.DataFrame([
        {"opp_id": "o1", "arr": 100000, "channel": "paid", "touch_seq": 1, "total_touches": 2, "days_before_opp": 20},
        {"opp_id": "o1", "arr": 100000, "channel": "demo", "touch_seq": 2, "total_touches": 2, "days_before_opp": 3},
    ])
    result = u_shape(two)
    paid = result[result["channel"] == "paid"]["attributed_arr"].iloc[0]
    demo = result[result["channel"] == "demo"]["attributed_arr"].iloc[0]
    assert paid == 50000
    assert demo == 50000


def test_u_shape_three_touch_journey_uses_40_20_40():
    """3 touches: 40% first + 20% middle + 40% last."""
    three = pd.DataFrame([
        {"opp_id": "o1", "arr": 100000, "channel": "A", "touch_seq": 1, "total_touches": 3, "days_before_opp": 60},
        {"opp_id": "o1", "arr": 100000, "channel": "B", "touch_seq": 2, "total_touches": 3, "days_before_opp": 30},
        {"opp_id": "o1", "arr": 100000, "channel": "C", "touch_seq": 3, "total_touches": 3, "days_before_opp": 5},
    ])
    result = u_shape(three)
    a = result[result["channel"] == "A"]["attributed_arr"].iloc[0]
    b = result[result["channel"] == "B"]["attributed_arr"].iloc[0]
    c = result[result["channel"] == "C"]["attributed_arr"].iloc[0]
    assert a == pytest.approx(40000, abs=0.01)
    assert b == pytest.approx(20000, abs=0.01)
    assert c == pytest.approx(40000, abs=0.01)


def test_time_decay_weights_recent_touches_higher():
    """A touch 1 day before opp creation should receive more credit than one 60 days before."""
    result = time_decay(JOURNEYS, half_life_days=14.0)
    organic = result[result["channel"] == "organic"]["attributed_arr"].iloc[0]
    demo = result[result["channel"] == "demo"]["attributed_arr"].iloc[0]
    # opp1's organic is 60 days before; opp1's demo is 5 days before — demo should
    # dominate. opp2's demo is 3 days before; opp2's paid is 20 days before.
    assert demo > organic


# ----------------------------------------------------------------------------
# Side-by-side comparison shape
# ----------------------------------------------------------------------------

def test_side_by_side_returns_one_row_per_channel():
    result = side_by_side(JOURNEYS)
    assert set(result["channel"]) == {"organic", "content", "demo", "paid"}


def test_side_by_side_has_all_five_model_columns():
    result = side_by_side(JOURNEYS)
    for col in ["first_touch", "last_touch", "linear", "u_shape", "time_decay"]:
        assert col in result.columns, f"missing model column {col}"


def test_side_by_side_sorts_by_u_shape_descending():
    result = side_by_side(JOURNEYS)
    u_shape_values = result["u_shape"].tolist()
    assert u_shape_values == sorted(u_shape_values, reverse=True), (
        f"side_by_side should sort by u_shape desc; got {u_shape_values}"
    )
