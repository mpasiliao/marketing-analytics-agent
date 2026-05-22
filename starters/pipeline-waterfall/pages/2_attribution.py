"""
Attribution page — six-model side-by-side comparison.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
import pandas as pd
from lib.data import ATTRIBUTION_MODEL, TIME_DECAY_HALF_LIFE_DAYS, attribution_journeys
from lib.attribution import MODELS, side_by_side
from lib.viz import channel_bar


st.set_page_config(page_title="Attribution", layout="wide")
st.title("Attribution")
st.caption(
    "Five attribution models compared side-by-side. "
    "Primary model is configured in `lib/data.py` and documented in "
    "`analytics-os/definitions/attribution.md`."
)

journeys = attribution_journeys()

if journeys.empty:
    st.warning(
        "No closed-won opportunities with touchpoint data. "
        "Drop closed-won opps in `analytics-os/data/clean/opportunities.csv` "
        "and matching touches in `touchpoints.csv` to populate this page."
    )
    st.stop()

# --- Summary stats ---
unique_opps = journeys["opp_id"].nunique()
total_arr = journeys.drop_duplicates("opp_id")["arr"].sum()
median_touches = int(journeys.drop_duplicates("opp_id")["total_touches"].median())

col1, col2, col3 = st.columns(3)
col1.metric("Closed-won opps in scope", unique_opps)
col2.metric("Total ARR being attributed", f"${int(total_arr):,}")
col3.metric("Median touches per opp", median_touches)

st.divider()

# --- Side-by-side comparison ---
st.subheader("Side-by-side model comparison")
comparison = side_by_side(journeys, half_life_days=TIME_DECAY_HALF_LIFE_DAYS)

formatted = comparison.copy()
for col in ["first_touch", "last_touch", "linear", "u_shape", "time_decay"]:
    formatted[col] = formatted[col].round(0).astype(int).apply(lambda v: f"${v:,}")

st.dataframe(formatted, use_container_width=True, hide_index=True)

st.caption(
    f"**Primary model:** `{ATTRIBUTION_MODEL}` — highlighted in the chart below."
)

st.divider()

# --- Primary model bar chart ---
st.subheader(f"Channel attribution under {ATTRIBUTION_MODEL}")
primary_fn = MODELS[ATTRIBUTION_MODEL]
primary_df = (
    primary_fn(journeys, half_life_days=TIME_DECAY_HALF_LIFE_DAYS)
    if ATTRIBUTION_MODEL == "time_decay"
    else primary_fn(journeys)
)

st.plotly_chart(channel_bar(primary_df, "attributed_arr", f"Channel ARR — {ATTRIBUTION_MODEL}"),
                use_container_width=True)

st.divider()

# --- Per-opp journey explorer ---
st.subheader("Per-opp journey explorer")
opp_ids = journeys["opp_id"].unique().tolist()
selected_opp = st.selectbox("Pick an opp to inspect its journey", opp_ids)

if selected_opp:
    journey = journeys[journeys["opp_id"] == selected_opp][
        ["touch_seq", "timestamp", "channel", "asset", "days_before_opp"]
    ].copy()
    journey["timestamp"] = pd.to_datetime(journey["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
    st.dataframe(journey, use_container_width=True, hide_index=True)

st.divider()

with st.expander("Methodology"):
    st.markdown(
        """
        - **Journey definition:** all touchpoints on the opp's account that occurred
          *before* opp_created_date. Post-opp touches are sales activity, excluded.
        - **First-touch:** 100% credit to the earliest touch.
        - **Last-touch:** 100% to the latest touch before opp creation.
        - **Linear:** 1/n per touch.
        - **U-shape:** 40% first + 40% last + 20% distributed across middle touches.
        - **Time-decay:** exponential, half-life = """ + f"`{TIME_DECAY_HALF_LIFE_DAYS}` days" + """ (configurable in `lib/data.py`).
        - **W-shape is intentionally omitted** — adds complexity without much defensibility gain. Add to `lib/attribution.py` if your client needs it.
        - See **Chapter 07** for the full math and selection guidance.
        """
    )
