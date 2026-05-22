# Pipeline Waterfall Starter

> **Status:** stub (Phase 1). Full project coming in Phase 3.

A Streamlit + DuckDB dashboard that reads HubSpot/SFDC CSV exports and renders:
- **Pipeline waterfall** (sum of opps created → progressed → won/lost over a period)
- **Funnel conversion** (MQL → SQL → Opp → CW rates with cohort window)
- **Velocity view** (days-in-stage by segment)
- **Attribution view** (channel contribution per the model defined in `analytics-os/definitions/attribution.md`)

## When it lands (Phase 3)

```
starters/pipeline-waterfall/
├── app.py                       # Streamlit entry point
├── pages/
│   ├── 1_waterfall.py
│   ├── 2_conversion.py
│   ├── 3_velocity.py
│   └── 4_attribution.py
├── queries/                     # DuckDB SQL parametrized by analytics-os/ definitions
├── pyproject.toml
└── README.md (full)
```

Maps to Chapters 06, 07, and 12.
