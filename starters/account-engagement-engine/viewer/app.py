"""
Streamlit viewer for the account engagement engine.

Renders the latest ranked CSV with a sortable leaderboard, per-account drill-down,
and threshold/surge visualization. Read-only — does not re-compute scores
(use `score.py` for that).

Run from the repo root:
    streamlit run starters/account-engagement-engine/viewer/app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow `import lib.config`
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
import pandas as pd
import plotly.graph_objects as go

from lib.config import (
    OUTPUT_DIR, HAND_TO_SALES_THRESHOLD,
    CATEGORIES, WEIGHTS, HALF_LIVES,
)


st.set_page_config(
    page_title="Account Engagement",
    page_icon="🎯",
    layout="wide",
)

st.title("Account Engagement Engine")
st.caption(
    "Drill-down viewer for ranked account scores. "
    "Run `score.py` first to populate the latest CSV."
)


# --- Find the latest scored CSV ---
@st.cache_data(ttl=60)
def find_latest_scores() -> Path | None:
    candidates = sorted(OUTPUT_DIR.glob("account-scores-*.csv"), reverse=True)
    return candidates[0] if candidates else None


latest = find_latest_scores()
if latest is None:
    st.warning(
        f"No `account-scores-*.csv` found in `{OUTPUT_DIR}`.\n\n"
        f"Run `python score.py` from the starter root first."
    )
    st.stop()

st.caption(f"Reading: `{latest}`")

scores = pd.read_csv(latest)

# --- KPI strip ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Accounts scored", len(scores))
col2.metric("Above threshold", int(scores["above_threshold"].sum()))
col3.metric("Threshold", f"{HAND_TO_SALES_THRESHOLD:.0f}")
top_score = float(scores["adjusted_score"].max()) if not scores.empty else 0
col4.metric("Top score", f"{top_score:.1f}")

st.divider()

# --- Leaderboard ---
st.subheader("Ranked leaderboard")

display_cols = ["rank", "account_id"]
if "company_name" in scores.columns:
    display_cols.append("company_name")
if "tier" in scores.columns:
    display_cols.append("tier")
display_cols.extend(["adjusted_score", "n_signals", "n_contacts", "above_threshold", "top_signals"])
if "wow_change" in scores.columns:
    display_cols.append("wow_change")

# Filter controls
filter_col1, filter_col2 = st.columns(2)
with filter_col1:
    only_above = st.checkbox(
        f"Only show above-threshold accounts (≥ {HAND_TO_SALES_THRESHOLD:.0f})",
        value=False,
    )
with filter_col2:
    if "tier" in scores.columns:
        tier_options = scores["tier"].dropna().unique().tolist()
        selected_tiers = st.multiselect("Filter by tier", options=tier_options, default=tier_options)
    else:
        selected_tiers = None

filtered = scores
if only_above:
    filtered = filtered[filtered["above_threshold"]]
if selected_tiers is not None and "tier" in filtered.columns:
    filtered = filtered[filtered["tier"].isin(selected_tiers)]

# Highlight above-threshold rows
def highlight_above(row):
    if row.get("above_threshold"):
        return ["background-color: #FFF3CD"] * len(row)
    return [""] * len(row)


st.dataframe(
    filtered[display_cols].style.apply(highlight_above, axis=1),
    use_container_width=True,
    hide_index=True,
)

st.divider()

# --- Per-account drill-down ---
st.subheader("Account drill-down")

account_options = []
if "company_name" in scores.columns:
    account_options = [
        f"{row['company_name']} ({row['account_id']})"
        for _, row in scores.iterrows()
    ]
else:
    account_options = scores["account_id"].tolist()

selected = st.selectbox("Pick an account to inspect", account_options)
if selected:
    selected_id = selected.split("(")[-1].rstrip(")")
    row = scores[scores["account_id"] == selected_id].iloc[0]

    info_col1, info_col2, info_col3 = st.columns(3)
    info_col1.metric("Rank", int(row["rank"]))
    info_col2.metric("Adjusted score", f"{row['adjusted_score']:.1f}")
    info_col3.metric(
        "Above threshold",
        "Yes" if row["above_threshold"] else "No",
    )

    st.markdown(f"**Top signals:** {row.get('top_signals', '—')}")
    st.markdown(f"**Signal count:** {int(row.get('n_signals', 0))}  ")
    st.markdown(f"**Engaged contacts:** {int(row.get('n_contacts', 0))}")
    if "tier" in row.index:
        st.markdown(f"**Tier:** {row.get('tier', '—')}")
    if "wow_change" in row.index and pd.notna(row.get("wow_change")):
        direction = "▲" if row["wow_change"] > 0 else "▼"
        st.markdown(f"**Week-over-week change:** {direction} {row['wow_change']:+.1f}")

st.divider()

# --- Configuration view ---
st.subheader("Active scoring configuration")
st.caption("From `lib/config.py`. To change, edit the file and re-run `score.py`.")

config_df = pd.DataFrame({
    "Category": CATEGORIES,
    "Weight": [WEIGHTS.get(c, 0) for c in CATEGORIES],
    "Half-life (days)": [HALF_LIVES.get(c, 0) for c in CATEGORIES],
})
st.dataframe(config_df, use_container_width=True, hide_index=True)

# --- Distribution chart ---
st.subheader("Score distribution")
fig = go.Figure()
fig.add_trace(go.Histogram(
    x=scores["adjusted_score"],
    nbinsx=20,
    marker={"color": "#1F77B4"},
))
fig.add_vline(
    x=HAND_TO_SALES_THRESHOLD,
    line={"color": "#FF4B4B", "dash": "dash"},
    annotation_text=f"Threshold ({HAND_TO_SALES_THRESHOLD:.0f})",
)
fig.update_layout(
    height=320, margin=dict(l=40, r=20, t=20, b=40),
    xaxis_title="Adjusted score", yaxis_title="Account count",
)
st.plotly_chart(fig, use_container_width=True)
