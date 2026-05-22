"""
Funnel page — stage waterfall, cohort table, and conversion rates.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
import pandas as pd
from lib.data import (
    FUNNEL_STAGES,
    FUNNEL_STAGE_LABELS,
    funnel_counts,
    cohort_mql_to_sql,
)
from lib.viz import funnel_bar, cohort_heatmap


st.set_page_config(page_title="Funnel", layout="wide")
st.title("Funnel")
st.caption("Stage waterfall + MQL→SQL cohort + conversion rates")

# --- Stage waterfall ---
st.subheader("Stage waterfall: contacts who ever reached each stage")

raw_counts = funnel_counts()

# Ensure all configured stages appear, even with zero counts
counts_map = dict(zip(raw_counts["stage"], raw_counts["contact_count"]))
ordered_counts = [counts_map.get(s, 0) for s in FUNNEL_STAGES]
ordered_labels = [FUNNEL_STAGE_LABELS.get(s, s) for s in FUNNEL_STAGES]

st.plotly_chart(
    funnel_bar(FUNNEL_STAGES, ordered_counts, ordered_labels),
    use_container_width=True,
)

# Transition rates table
transition_rows = []
for i in range(1, len(FUNNEL_STAGES)):
    upstream = ordered_counts[i - 1]
    downstream = ordered_counts[i]
    rate_pct = (100.0 * downstream / upstream) if upstream > 0 else None
    transition_rows.append(
        {
            "Transition": f"{FUNNEL_STAGE_LABELS[FUNNEL_STAGES[i-1]]} → {FUNNEL_STAGE_LABELS[FUNNEL_STAGES[i]]}",
            "Upstream count": upstream,
            "Downstream count": downstream,
            "Conversion rate (%)": round(rate_pct, 1) if rate_pct is not None else None,
        }
    )
st.subheader("Stage transitions")
st.dataframe(
    pd.DataFrame(transition_rows),
    use_container_width=True,
    hide_index=True,
)

st.divider()

# --- Cohort table ---
st.subheader("MQL → SQL cohort table")
st.caption("Cohort = first MQL month. Cells show SQL conversions within N days of MQL.")

cohort_df = cohort_mql_to_sql(cohort_grain="month")

if cohort_df.empty:
    st.info("No MQL data found in the loaded CSVs.")
else:
    # Pretty-print the cohort table
    pretty = cohort_df.copy()
    pretty["cohort_period"] = pretty["cohort_period"].astype(str)
    pretty.columns = [
        "Cohort month",
        "MQLs",
        "Converted ≤30d",
        "Converted ≤60d",
        "Converted ≤90d",
        "90d conv rate (%)",
    ]
    st.dataframe(pretty, use_container_width=True, hide_index=True)

    st.subheader("Conversion heatmap")
    st.plotly_chart(
        cohort_heatmap(
            cohort_df,
            value_cols=["sql_count_in_30d", "sql_count_in_60d", "sql_count_in_90d"],
            title="Cumulative SQL conversions by cohort month",
        ),
        use_container_width=True,
    )

st.divider()

with st.expander("Methodology"):
    st.markdown(
        """
        - **"Ever-reached" counts** use the stage_history table — each contact is
          counted in every stage they passed through. A current Customer is counted
          in Lead, MQL, SQL, Opp, and Customer.
        - **Cohort cells are cumulative.** "Converted ≤60d" includes everyone in
          "Converted ≤30d".
        - **In-progress cohorts** (younger than 90 days) report partial conversion.
          Treat their 90d conversion rate as a lower bound, not a final number.
        - **See Chapter 06** for the math and the flow-vs-snapshot trade-off.
        """
    )
