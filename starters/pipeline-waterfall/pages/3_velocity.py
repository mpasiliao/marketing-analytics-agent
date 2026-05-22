"""
Velocity page — days-in-stage and conversion timing.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
import pandas as pd
from lib.data import velocity_by_cohort, load_stage_history, FUNNEL_STAGES
from lib.viz import velocity_line


st.set_page_config(page_title="Velocity", layout="wide")
st.title("Velocity")
st.caption("How fast are contacts moving through the funnel?")

# --- MQL → SQL median time by cohort ---
st.subheader("Median days MQL → SQL, by cohort month")

velocity_df = velocity_by_cohort()
if velocity_df.empty:
    st.info("No MQL→SQL conversions in the data.")
else:
    velocity_df = velocity_df.copy()
    velocity_df["cohort_month"] = velocity_df["cohort_month"].astype(str)
    st.plotly_chart(
        velocity_line(velocity_df, "cohort_month", "median_days_to_sql",
                      "Median days from MQL to SQL"),
        use_container_width=True,
    )
    st.dataframe(velocity_df, use_container_width=True, hide_index=True)

st.divider()

# --- Days in each stage (from stage history) ---
st.subheader("Days spent in each stage (by entity)")
st.caption("Time from arrival at stage X to arrival at stage X+1.")

hist = load_stage_history()
hist = hist.copy()
hist["changed_at"] = pd.to_datetime(hist["changed_at"])
hist = hist.sort_values(["entity_id", "changed_at"])
hist["next_stage_at"] = hist.groupby("entity_id")["changed_at"].shift(-1)
hist["days_in_stage"] = (hist["next_stage_at"] - hist["changed_at"]).dt.total_seconds() / 86400.0

stage_summary = (
    hist[hist["days_in_stage"].notna()]
    .groupby("to_stage")["days_in_stage"]
    .agg(["count", "median", "mean", "max"])
    .reset_index()
    .rename(columns={
        "to_stage": "Stage",
        "count": "Transitions out",
        "median": "Median days in stage",
        "mean": "Mean days in stage",
        "max": "Max days in stage",
    })
)

# Only show known funnel stages, in order
stage_summary["__order"] = stage_summary["Stage"].map(
    {s: i for i, s in enumerate(FUNNEL_STAGES)}
)
stage_summary = (
    stage_summary[stage_summary["__order"].notna()]
    .sort_values("__order")
    .drop(columns="__order")
)

for col in ["Median days in stage", "Mean days in stage", "Max days in stage"]:
    stage_summary[col] = stage_summary[col].round(1)

st.dataframe(stage_summary, use_container_width=True, hide_index=True)

st.divider()

with st.expander("Methodology"):
    st.markdown(
        """
        - **Median beats mean** for velocity: a few 200-day outliers destroy the
          mean but not the median.
        - **In-progress entities** (at a stage right now, not yet transitioned) have
          undefined days-in-stage — they're excluded from these stats.
        - **Watch for velocity slowdown** + conversion-rate drop: typically signals
          a qualification-bar shift or market deterioration. See Chapter 10.
        """
    )
