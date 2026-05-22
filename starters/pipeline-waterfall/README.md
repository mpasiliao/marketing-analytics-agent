# Pipeline Waterfall Starter

> Streamlit + DuckDB dashboard for per-client funnel, attribution, velocity, and anomaly views. Reads CSV exports — no warehouse required.

## What it does

Four pages:

| Page | Shows |
|---|---|
| **Home** | KPI strip + workspace overview |
| **Funnel** | Stage waterfall + MQL→SQL cohort table + transition rates |
| **Attribution** | Five attribution models compared side-by-side + per-channel bar chart for the primary model + per-opp journey explorer |
| **Velocity** | Median days MQL→SQL by cohort month + days-in-stage stats |
| **Anomalies** | Rolling z-score canary on key metrics with interactive threshold/window |

Built on:
- **Streamlit** — UI
- **DuckDB** — SQL on CSVs, no warehouse
- **pandas** — last-mile transformations
- **Plotly** — interactive charts

## Quick start

From the repo root:

```bash
# Install (uv or pip)
uv add streamlit duckdb pandas plotly
# or: pip install streamlit duckdb pandas plotly

# Run
streamlit run starters/pipeline-waterfall/app.py
```

Opens at `http://localhost:8501`. Reads the committed sample CSVs in `analytics-os/data/samples/` out of the box — no setup beyond install.

## Pointing at real client data

The sample CSVs are tiny (12 contacts, 6 opps, 20 touchpoints) — useful for confirming the app runs, not for actual analysis. Point at the client's cleaned exports via env var:

```bash
PIPELINE_WATERFALL_DATA_DIR=/path/to/analytics-os/data/clean \
    streamlit run starters/pipeline-waterfall/app.py
```

Expected files in that directory (schema in `analytics-os/definitions/data-dictionary.md`):

- `contacts.csv`
- `accounts.csv`
- `opportunities.csv`
- `touchpoints.csv`
- `stage_history.csv`

## Per-client configuration

Open `lib/data.py`. The top of the file has four constants you customize per client:

```python
FUNNEL_STAGES = [
    "subscriber", "lead", "marketingqualifiedlead",
    "salesqualifiedlead", "opportunity", "customer",
]
FUNNEL_STAGE_LABELS = {...}
ATTRIBUTION_MODEL = "u_shape"       # or "first_touch", "last_touch", "linear", "time_decay"
TIME_DECAY_HALF_LIFE_DAYS = 14.0
```

These must match the client's `analytics-os/definitions/funnel.md` and `attribution.md`.

## Project structure

```
pipeline-waterfall/
├── app.py                       # home page
├── lib/
│   ├── data.py                  # cached queries + per-client constants
│   ├── attribution.py           # 5 attribution model implementations
│   └── viz.py                   # Plotly chart helpers
├── pages/
│   ├── 1_funnel.py
│   ├── 2_attribution.py
│   ├── 3_velocity.py
│   └── 4_anomalies.py
├── .streamlit/config.toml       # theme + server config
├── CLAUDE.md                    # operating instructions for the agent inside this starter
├── pyproject.toml
└── README.md
```

## Deployment

For client-facing access, three options:

1. **Local + Tailscale Funnel / ngrok** — fastest, good for demos
2. **Streamlit Community Cloud** — push to GitHub, click deploy at streamlit.io. Free for public repos. Needs CSVs accessible (commit a non-sensitive subset or read from cloud storage).
3. **VPS + Docker** — most control, most setup

For an embedded analyst engagement, options 1 or 2 cover 90% of needs.

## Customization paths

| You want to... | Where to look |
|---|---|
| Change funnel stages | `lib/data.py` → `FUNNEL_STAGES` |
| Pick a different attribution model | `lib/data.py` → `ATTRIBUTION_MODEL` |
| Add a W-shaped attribution model | `lib/attribution.py` → add function + register in `MODELS` |
| Add a new page | `pages/N_name.py` — number prefix sets sidebar order |
| Change theme | `.streamlit/config.toml` |
| Add new charts | Use helpers from `lib/viz.py`; add new ones there |
| Filter to a date range / segment | Add sidebar widgets per page (see Chapter 12 pattern) |

## Maps to chapters

- Chapter 06 — Funnel mechanics (powers the funnel page)
- Chapter 07 — Attribution math (the five models on the attribution page)
- Chapter 10 — Cohort/velocity (the velocity page)
- Chapter 11 — Anomaly detection (the anomalies page, interactive z-score)
- Chapter 12 — Streamlit patterns (overall architecture)

## What this starter doesn't do (intentional)

- **No real-time updates.** Streamlit polls on file change; for sub-minute freshness, graduate to a different framework.
- **No multi-tenancy.** This dashboard is for *one client*. Per the embedded-analyst model, each client gets their own clone.
- **No user authentication.** Add via Streamlit's experimental auth, or run behind a tunnel/VPN. Don't bolt on home-rolled auth.
- **No write-back to source systems.** Read-only by design.

When you need any of these, you've outgrown Streamlit — see "When Streamlit stops being the right tool" in Chapter 12.

## License

Inherits MIT from the parent repo.
