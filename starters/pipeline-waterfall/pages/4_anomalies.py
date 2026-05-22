"""
Anomalies page — z-score canary findings on key metrics.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from lib.data import load_contacts


st.set_page_config(page_title="Anomalies", layout="wide")
st.title("Anomalies")
st.caption(
    "Rolling z-score canary on key metrics. Configured per-client — see Chapter 11 "
    "for the full pattern. The scheduled `marketing-canary.py` job is not shipped "
    "with the repo; you create it from Chapter 11's worked example and run it via "
    "cron/launchd."
)

# --- Controls ---
col_a, col_b, col_c = st.columns(3)
with col_a:
    window = st.slider("Baseline window (days)", 7, 56, 28, step=7)
with col_b:
    threshold = st.slider("Z-score threshold", 1.5, 4.0, 2.5, step=0.1)
with col_c:
    metric_choice = st.selectbox(
        "Metric to check",
        options=["Daily MQL count", "Daily Lead count", "Weekly SQL count"],
    )

# --- Build the metric series ---
contacts = load_contacts().copy()

date_cols = {
    "Daily MQL count": "first_mql_date",
    "Daily Lead count": "created_date",
    "Weekly SQL count": "first_sql_date",
}

date_col = date_cols[metric_choice]
freq = "W" if "Weekly" in metric_choice else "D"

contacts[date_col] = pd.to_datetime(contacts[date_col], errors="coerce")
series = (
    contacts.dropna(subset=[date_col])
    .groupby(pd.Grouper(key=date_col, freq=freq))
    .size()
    .rename("value")
)


def detect(series: pd.Series, window: int, threshold: float) -> pd.DataFrame:
    rolling_mean = series.shift(1).rolling(window=window, min_periods=max(window // 2, 3)).mean()
    rolling_std = series.shift(1).rolling(window=window, min_periods=max(window // 2, 3)).std()
    z = (series - rolling_mean) / rolling_std.replace(0, np.nan)
    df = pd.DataFrame({
        "value": series,
        "baseline_mean": rolling_mean,
        "baseline_std": rolling_std,
        "z_score": z,
        "is_anomaly": z.abs() > threshold,
        "direction": np.where(z > 0, "spike", "drop"),
    })
    return df


if series.empty:
    st.info(f"No data found for {metric_choice}. Drop fresh exports into `analytics-os/data/clean/`.")
    st.stop()

st.divider()

result = detect(series, window=window, threshold=threshold)
anomalies = result[result["is_anomaly"].fillna(False)]

# --- Headline numbers ---
col_x, col_y, col_z = st.columns(3)
col_x.metric("Data points", len(result))
col_y.metric("Anomalies detected", len(anomalies))
col_z.metric(
    "Most recent anomaly",
    str(anomalies.index.max().date()) if not anomalies.empty else "—"
)

# --- The series chart with anomalies marked ---
st.subheader(metric_choice)
chart_df = result.reset_index().rename(columns={date_col: "date"})

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=chart_df["date"], y=chart_df["value"],
    mode="lines+markers", name="value",
    line={"color": "#1F77B4"},
))
fig.add_trace(go.Scatter(
    x=chart_df["date"], y=chart_df["baseline_mean"],
    mode="lines", name="baseline (rolling mean)",
    line={"color": "#777", "dash": "dash"},
))
anomaly_points = chart_df[chart_df["is_anomaly"].fillna(False)]
if not anomaly_points.empty:
    fig.add_trace(go.Scatter(
        x=anomaly_points["date"], y=anomaly_points["value"],
        mode="markers", name="anomaly",
        marker={"color": "#FF4B4B", "size": 12, "symbol": "x"},
    ))
fig.update_layout(height=400, margin=dict(l=60, r=20, t=40, b=40))
st.plotly_chart(fig, use_container_width=True)

# --- Anomaly table ---
if not anomalies.empty:
    st.subheader("Anomaly detail")
    anomaly_table = anomalies.reset_index().copy()
    anomaly_table.columns = ["date", "value", "baseline_mean", "baseline_std",
                              "z_score", "is_anomaly", "direction"]
    anomaly_table["z_score"] = anomaly_table["z_score"].round(2)
    anomaly_table["baseline_mean"] = anomaly_table["baseline_mean"].round(1)
    anomaly_table["baseline_std"] = anomaly_table["baseline_std"].round(2)
    st.dataframe(
        anomaly_table[["date", "value", "baseline_mean", "z_score", "direction"]],
        use_container_width=True, hide_index=True,
    )

st.divider()

with st.expander("Methodology"):
    st.markdown(
        f"""
        - **Rolling z-score:** `z = (value − rolling_mean) / rolling_std`. Computed
          over a {window}-period trailing window, shifted by 1 so each point is
          compared against history.
        - **Threshold:** values where `|z| > {threshold}` are flagged.
        - **Drops vs spikes:** drops are usually instrumentation breakage; spikes
          are sometimes bots, sometimes campaigns working. Triage both, prioritize drops.
        - **For the scheduled version**, build `marketing-canary.py` from
          Chapter 11's worked example, save it to `analytics-os/engine/`, and
          wire to Slack/email for nightly alerts. The file is not pre-shipped.
        """
    )
