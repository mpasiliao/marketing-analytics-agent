"""
Pipeline Waterfall — home page.

Run from the repo root:
    streamlit run starters/pipeline-waterfall/app.py

Or from inside this directory:
    cd starters/pipeline-waterfall && streamlit run app.py

Reads CSVs from analytics-os/data/samples/ by default. Override via env var:
    PIPELINE_WATERFALL_DATA_DIR=/path/to/client/data/clean streamlit run app.py
"""
from __future__ import annotations

import sys
from pathlib import Path

# Allow `import lib.data` regardless of working directory
sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st
from lib.data import DATA_DIR, FUNNEL_STAGES, ATTRIBUTION_MODEL, kpi_overview


st.set_page_config(
    page_title="Marketing Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Marketing Analytics Workspace")
st.caption(
    "Per-client pipeline + funnel + attribution dashboard. "
    "Reads from `analytics-os/data/`."
)

# KPI strip
st.subheader("At a glance")
stats = kpi_overview()

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric("MQLs (lifetime)", f"{int(stats['mqls_total']):,}")
col2.metric("SQLs (lifetime)", f"{int(stats['sqls_total']):,}")
col3.metric("Accounts tracked", f"{int(stats['accounts_count']):,}")
col4.metric("Closed-Won deals", f"{int(stats['won_count']):,}")
col5.metric("Closed-Won ARR", f"${int(stats['won_arr']):,}")

st.divider()

st.subheader("How to use this dashboard")
st.markdown(
    """
    Use the sidebar to navigate:

    - **Funnel** — stage waterfall and MQL→SQL cohort table
    - **Attribution** — six attribution models compared side-by-side
    - **Velocity** — days-in-stage and conversion timing by cohort
    - **Anomalies** — current anomaly canary findings and history

    Configuration lives in `lib/data.py` — funnel stage names,
    primary attribution model, and data directory all live there.
    Edit per client engagement.
    """
)

st.divider()

with st.expander("Current configuration"):
    st.markdown(f"**Data directory:** `{DATA_DIR}`")
    st.markdown(f"**Primary attribution model:** `{ATTRIBUTION_MODEL}`")
    st.markdown("**Funnel stages (in order):**")
    for stage in FUNNEL_STAGES:
        st.markdown(f"- `{stage}`")
