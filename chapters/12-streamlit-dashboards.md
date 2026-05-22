# Chapter 12 — Streamlit Dashboards (CSV-Driven)

> **Status:** full chapter (Phase 2)

## The premise

You have a funnel calculation (Chapter 06), an attribution model (Chapter 07), an engagement scoring engine (Chapter 08), and an anomaly canary (Chapter 11). The client's CMO wants to *click around* — not read a Python script. Streamlit is the fastest path from Python analytics to a clickable dashboard a non-technical stakeholder can use.

By the end of this chapter, you'll ship a multi-page Streamlit app reading directly from the client's CSV exports, with funnel + attribution + scoring views, in under 300 lines of code.

## Why Streamlit for this use case

Streamlit isn't the best general-purpose web framework. It's not even the best Python web framework (FastAPI + React beats it everywhere except *speed of analyst iteration*). What Streamlit *is* best at: turning a Python script into a clickable interface in 10x less code than the alternatives.

For embedded analysts shipping per-client dashboards, that 10x ratio matters more than UI polish.

Comparison:

| Tool | Time to first dashboard | Stakeholder polish | Customization ceiling |
|---|---|---|---|
| Streamlit | 1 afternoon | OK | Medium |
| Looker / Tableau | 2-4 weeks | High | High |
| Custom Next.js + React | 2-4 weeks | High | Very high |
| Hex / Mode | 1-2 days | High | Medium |

For most embedded engagements at companies under 200 employees, Streamlit is the right tool. Hex/Mode is the upgrade path when the client wants something polished without you building it.

## Install

If you set up the stack in Chapter 03, you already have it:

```bash
uv add streamlit
# or
pip install streamlit
```

Verify:
```bash
streamlit hello
```

That opens a sample app in your browser at `http://localhost:8501`. Close it, then start building.

## The minimal pattern

```python
# app.py
import streamlit as st
import duckdb
import pandas as pd

st.set_page_config(page_title="Marketing Analytics", layout="wide")
st.title("Marketing Analytics — Acme Corp")

# Load and cache
@st.cache_data(ttl=3600)
def load_funnel():
    return duckdb.sql("""
        SELECT
            DATE_TRUNC('week', first_mql_date) AS week,
            COUNT(*) AS mqls
        FROM 'analytics-os/data/samples/contacts.csv'
        WHERE first_mql_date IS NOT NULL
        GROUP BY 1 ORDER BY 1
    """).df()

df = load_funnel()
st.line_chart(df.set_index("week"))
st.dataframe(df)
```

Run:

```bash
streamlit run app.py
```

That's a one-file dashboard. ~15 lines. Open the browser, see the chart.

## The multi-page pattern

For real client deliverables, organize by page. Streamlit's auto-discovery looks for files in a `pages/` directory:

```
starters/pipeline-waterfall/
├── app.py                       # main entry — typically a home/overview page
├── pages/
│   ├── 1_funnel.py
│   ├── 2_attribution.py
│   ├── 3_accounts.py
│   └── 4_anomalies.py
├── lib/
│   ├── data.py                  # shared loaders + cached queries
│   └── viz.py                   # shared chart helpers
└── pyproject.toml
```

Streamlit automatically lists each `pages/*.py` file in a sidebar nav. Number prefixes set order. Underscores become spaces in the displayed name.

## Caching that doesn't bite you

```python
@st.cache_data(ttl=3600)   # cache for 1 hour
def load_contacts():
    return pd.read_csv("analytics-os/data/clean/contacts.csv")
```

Three things to know:

1. **`@st.cache_data`** caches by argument hash. Calling with different args = different cache entries.
2. **`ttl=3600`** invalidates after an hour. Set lower (e.g., 60) when you're iterating; higher (e.g., 86400) for stable client demos.
3. **`@st.cache_resource`** is different — used for objects like DuckDB connections. Don't use `cache_data` for connection objects.

For DuckDB:

```python
@st.cache_resource
def get_duckdb_connection():
    return duckdb.connect("analytics-os/local.duckdb", read_only=True)
```

The connection persists across reruns. Queries against it can use `@st.cache_data` for the result.

## Filters and inputs

Sidebar filters drive the dashboard:

```python
with st.sidebar:
    st.header("Filters")
    date_range = st.date_input("Date range",
                               value=(pd.Timestamp("2025-09-01"), pd.Timestamp("2026-05-22")))
    tier = st.multiselect("Account tier",
                          options=["tier-1", "tier-2", "untiered"],
                          default=["tier-1", "tier-2"])
    sources = st.multiselect("Source",
                             options=["organic", "paid", "email", "outbound", "content", "event"])
```

Then parametrize the query:

```python
@st.cache_data
def load_filtered(date_range, tier, sources):
    start, end = date_range
    placeholders = ", ".join(["?"] * len(tier))
    return duckdb.sql(f"""
        SELECT c.*, a.tier
        FROM 'analytics-os/data/clean/contacts.csv' c
        JOIN 'analytics-os/data/clean/accounts.csv' a USING (account_id)
        WHERE c.first_mql_date BETWEEN ? AND ?
          AND a.tier IN ({placeholders})
    """, params=[start, end, *tier]).df()
```

(DuckDB parameter substitution differs slightly across versions — use simple string interpolation only on values you control, never on user input.)

## Charts: pick one and stick with it

Streamlit ships native chart helpers, plus integrates with matplotlib, plotly, altair, vega, bokeh. The choice paralyzes new users.

The recommendation:

| Use case | Pick |
|---|---|
| Quick scratch line/bar/area | `st.line_chart`, `st.bar_chart` |
| Anything with hover tooltips | Plotly (`st.plotly_chart`) |
| Anything you want to make beautiful | Altair (`st.altair_chart`) |
| Mathematical/scientific | Matplotlib (`st.pyplot`) |

For client-facing dashboards, **Plotly is the right default**. Hover tooltips make tables interactive without effort. Use Altair only when you need declarative-grammar power (faceting, layering).

Example funnel waterfall with Plotly:

```python
import plotly.graph_objects as go

fig = go.Figure(go.Waterfall(
    name="Funnel",
    orientation="v",
    measure=["absolute", "relative", "relative", "relative", "relative"],
    x=["Visitors", "Leads", "MQLs", "SQLs", "Opps", "CW"],
    y=[100000, -99000, -720, -182, -29, -54],
    textposition="outside",
    text=["100K", "1K", "280", "98", "69", "15"],
))
fig.update_layout(title="Q2 Funnel Conversion", showlegend=False)
st.plotly_chart(fig, use_container_width=True)
```

## A 4-page reference app

Here's the skeleton for `starters/pipeline-waterfall/`:

### `app.py` — home / overview

```python
import streamlit as st
import duckdb

st.set_page_config(page_title="Marketing Analytics", layout="wide")
st.title("Marketing Analytics Workspace")

st.markdown("""
This dashboard reads CSV exports from `analytics-os/data/clean/`.
Use the sidebar to navigate between pages.
""")

# Top-level KPI strip
col1, col2, col3, col4 = st.columns(4)

stats = duckdb.sql("""
    SELECT
        COUNT(*) FILTER (WHERE first_mql_date IS NOT NULL) AS mqls_total,
        COUNT(*) FILTER (WHERE first_sql_date IS NOT NULL) AS sqls_total,
        COUNT(DISTINCT account_id) AS accounts,
        (SELECT COUNT(*) FROM 'analytics-os/data/samples/opportunities.csv' WHERE is_closed_won) AS won
    FROM 'analytics-os/data/samples/contacts.csv'
""").df().iloc[0]

col1.metric("MQLs (lifetime)", f"{stats['mqls_total']:,}")
col2.metric("SQLs (lifetime)", f"{stats['sqls_total']:,}")
col3.metric("Accounts", f"{stats['accounts']:,}")
col4.metric("Closed Won", f"{stats['won']:,}")
```

### `pages/1_funnel.py` — funnel + cohort

Use queries from Chapter 06. Render funnel waterfall + cohort heat-map.

### `pages/2_attribution.py` — attribution side-by-side

Use queries from Chapter 07. Render the six-model comparison table + a per-channel bar chart for the selected model.

### `pages/3_accounts.py` — account engagement leaderboard

Use the scoring function from Chapter 08. Render a sortable table with: account name, tier, score, week-over-week change, top signals.

### `pages/4_anomalies.py` — anomaly log

Read `analytics-os/reports/active/anomaly-log.md` and render. Optionally re-run the canary inline.

## Sharing the dashboard

Three deployment options, ranked by simplicity:

### 1. Local + Tailscale Funnel / ngrok

Run Streamlit locally (`streamlit run app.py`), then expose to the client via a Tailscale Funnel or ngrok tunnel. Five minutes of setup. Good for one-off demos.

### 2. Streamlit Community Cloud

Push the repo to GitHub, click "deploy" at streamlit.io. Free for public repos; paid for private. Auto-deploys on push. Best for client deliverables you want to give a URL.

**Watch the data:** Streamlit Community Cloud needs your CSVs accessible. If `data/raw/` is gitignored, the deployed app can't see them. Either:
- Mount a cloud bucket (S3, GCS) and read from there
- Commit a non-sensitive subset for demos
- Use a different deployment

### 3. Small VPS / Docker

`streamlit run` inside a Docker container behind a reverse proxy on a $10/mo VPS. Most control, most setup time. Use for engagements where data sensitivity prevents Community Cloud.

For embedded analyst work, **option 1 or 2** covers 90% of needs.

## Performance pitfalls

### Reloading huge CSVs on every interaction

If a 50MB CSV reloads each time a user clicks a filter, the dashboard feels broken. Cache aggressively:

```python
@st.cache_data(ttl=3600)
def load_clean():
    return pd.read_csv("analytics-os/data/clean/contacts.csv")
```

The first load takes time. All subsequent ones hit cache.

### Computing the universe per page

Each page shouldn't re-compute the full table. Compute once in `lib/data.py`, import into each page:

```python
# lib/data.py
@st.cache_data
def all_contacts():
    return pd.read_csv("analytics-os/data/clean/contacts.csv")

# pages/1_funnel.py
from lib.data import all_contacts
df = all_contacts()
```

### Not using DuckDB for filters

Filtering 1M rows in pandas is fine. Joining + aggregating + filtering 1M rows in pandas is slow. Use DuckDB for the multi-table work and pandas for last-mile transformation.

## When Streamlit stops being the right tool

Streamlit is great until it isn't. Signs you've outgrown it:

- More than 4–5 pages
- Multiple stakeholders needing different permissions
- Mobile users (Streamlit is desktop-first)
- Embedding inside another product
- Real-time push updates (Streamlit polls)

At that point, the upgrade path is:
- **Hex / Mode** — keeps the analyst-friendly notebook feel
- **Next.js + Recharts/D3** — more code, much more control (the original `gtm-coding-agent` signals-dashboard goes this route)
- **A real BI tool** — if the audience grew beyond analyst-shipped dashboards

## Try it

1. Create `starters/pipeline-waterfall/app.py` with the minimal pattern from above
2. Run `streamlit run starters/pipeline-waterfall/app.py`
3. Add a sidebar date filter
4. Add a second page (`pages/1_funnel.py`) computing MQL-month cohorts from Chapter 10
5. Add a Plotly waterfall chart on the funnel page
6. Deploy to Streamlit Community Cloud (use the sample CSVs — they're safe to publish)

## What's next

Chapter 13 — Narrative Generation with Claude Subprocess. Dashboards are great for browsing, but executives want a one-page narrative emailed Monday morning. Next chapter teaches you to invoke Claude as a Python subprocess and turn your metric tables into board-readable prose — with anti-hallucination guardrails.
