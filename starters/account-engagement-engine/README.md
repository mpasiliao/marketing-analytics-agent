# Account Engagement Engine Starter

> **Status:** stub (Phase 1). Full project coming in Phase 3.

A Python + DuckDB engine that:
- Reads contact/account/touchpoint/intent CSVs from `analytics-os/data/`
- Applies signal weights and time-decay per `analytics-os/signals/definitions.md`
- Rolls up contact-level engagement to account-level scores
- Outputs a ranked CSV of accounts by current score
- Fires threshold alerts when any account crosses the hand-to-sales line
- Ships a Streamlit drill-down view for individual accounts

## When it lands (Phase 3)

```
starters/account-engagement-engine/
├── score.py                     # main scoring entry point
├── alerts.py                    # threshold notification logic
├── viewer/                      # Streamlit drill-down
├── tests/                       # tests against analytics-os/data/samples/
├── pyproject.toml
└── README.md (full)
```

Maps to Chapters 08 and 09.
