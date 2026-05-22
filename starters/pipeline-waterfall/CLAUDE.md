# Pipeline-Waterfall — Starter Operating Instructions

You are working inside the `pipeline-waterfall/` starter — a Streamlit + DuckDB dashboard that reads CSV exports from the workspace `analytics-os/data/` and renders funnel, attribution, velocity, and anomaly views.

## Project structure

```
pipeline-waterfall/
├── app.py                       # home page with KPI strip
├── lib/
│   ├── data.py                  # cached queries + per-client constants  ← edit me per client
│   ├── attribution.py           # six attribution models
│   └── viz.py                   # Plotly chart helpers
├── pages/
│   ├── 1_funnel.py
│   ├── 2_attribution.py
│   ├── 3_velocity.py
│   └── 4_anomalies.py
├── .streamlit/config.toml
├── pyproject.toml
└── README.md
```

## Where the per-client knobs live

Everything client-specific is in `lib/data.py` at the top:

- `DATA_DIR` — defaults to `analytics-os/data/samples/`. Override via env var `PIPELINE_WATERFALL_DATA_DIR` for real client data.
- `FUNNEL_STAGES` — list of lifecycle_stage values, top-of-funnel to bottom. Must match what's in this client's `analytics-os/definitions/funnel.md`.
- `FUNNEL_STAGE_LABELS` — display names for the stages.
- `ATTRIBUTION_MODEL` — which model the attribution page highlights. Must match `analytics-os/definitions/attribution.md`.
- `TIME_DECAY_HALF_LIFE_DAYS` — only used if the model is time-decay.

When the analyst changes any of these, also update the matching definition file in `analytics-os/definitions/` and log the change in `analytics-os/log.md`.

## Common tasks

### Adding a new page

1. Create `pages/N_name.py` (number prefix sets sidebar order)
2. Top of file: `sys.path.insert(0, str(Path(__file__).resolve().parents[1]))` then `from lib.data import ...`
3. Use `@st.cache_data` on new query functions and add them to `lib/data.py`
4. Use existing chart helpers from `lib/viz.py` for visual consistency

### Adding a new attribution model

1. Add the function to `lib/attribution.py` following the existing signatures
2. Register it in the `MODELS` dict at the bottom of that file
3. The side-by-side comparison and the picker on `pages/2_attribution.py` will pick it up automatically

### Switching to real client data

Set the env var before launching:

```bash
PIPELINE_WATERFALL_DATA_DIR=/path/to/client/analytics-os/data/clean \
    streamlit run starters/pipeline-waterfall/app.py
```

Make sure the CSVs match the schema in `analytics-os/definitions/data-dictionary.md`:
- `contacts.csv`, `accounts.csv`, `opportunities.csv`, `touchpoints.csv`, `stage_history.csv`

## Rules

- **Read `analytics-os/definitions/` before changing any chart logic.** The dashboard must reflect the client's actual definitions.
- **Never hardcode client data values** (specific account names, employee counts, ARR figures) in this code. Those live in CSVs.
- **Keep `lib/data.py` cacheable.** Adding non-cached queries in pages forces re-execution on every interaction.
- **Don't add real client data to the repo's sample folder.** Real exports live in `data/raw/` and `data/clean/`, both gitignored.
- **Sample CSVs are tiny** — some charts will look sparse against them. That's expected. Real exports populate the views.

## Maps to chapters

- Funnel logic → Chapter 06
- Attribution models → Chapter 07
- Velocity analysis → Chapter 10
- Anomaly detection → Chapter 11
- Streamlit patterns → Chapter 12
