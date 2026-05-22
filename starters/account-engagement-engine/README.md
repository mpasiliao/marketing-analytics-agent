# Account Engagement Engine Starter

> Weighted account engagement scoring engine for one B2B client. CLI-first (for scheduling) plus an optional Streamlit viewer for analyst drill-down.

## What it does

Takes a unified touchpoint CSV plus an accounts CSV and produces:

1. **A ranked CSV** of all accounts by current engagement score (account-scores-YYYY-MM-DD.csv)
2. **Threshold alerts** — accounts that just crossed the hand-to-sales threshold (account-alerts-YYYY-MM-DD.md)
3. **A drill-down viewer** — Streamlit app rendering the ranked CSV with filters, distribution chart, and per-account inspection

Scoring math (per Chapter 08):
- Classify each touchpoint into a signal category (demo_request, high_intent_content, etc.)
- Apply time decay (exponential, configurable half-life per category)
- Sum to contact-level scores
- Roll up to account with a per-contact cap (no single champion dominates)
- Apply tier multiplier (optional bias toward tier-1)

## Quick start

From the repo root:

```bash
# Install
uv add duckdb pandas numpy
# Optional: viewer + tests
uv add --optional viewer test

# Or with pip:
pip install duckdb pandas numpy
pip install streamlit plotly pytest   # for viewer + tests

# Run the scoring CLI (uses sample CSVs)
python starters/account-engagement-engine/score.py

# Run the viewer
streamlit run starters/account-engagement-engine/viewer/app.py
```

The CLI prints the top-10 to stdout and writes the full ranked CSV to `analytics-os/reports/active/`.

## CLI usage

### `score.py` — compute scores

```bash
# Default: as-of now, sample CSVs
python score.py

# Specific as-of date for time decay
python score.py --as-of 2026-05-22

# Print top 25 to stdout
python score.py --top 25

# Compare to prior week (adds wow_change column)
python score.py --compare /path/to/prior/account-scores.csv

# Custom output location
python score.py --output /tmp/scores.csv
```

### `alerts.py` — generate hand-to-sales alerts

```bash
# Alerts on newly-above-threshold (requires --prior)
python alerts.py --current ANALYTICS_OS/reports/active/account-scores-2026-05-22.csv \
                 --prior   ANALYTICS_OS/reports/active/account-scores-2026-05-15.csv

# If no --prior given, alerts on ALL above-threshold accounts (use for first run)
python alerts.py --current account-scores-2026-05-22.csv
```

Writes a markdown alert file to `analytics-os/reports/active/account-alerts-YYYY-MM-DD.md`.

## Pointing at real client data

Override the input directory via env var:

```bash
ACCOUNT_ENGINE_DATA_DIR=/path/to/analytics-os/data/clean \
    python starters/account-engagement-engine/score.py
```

Expected input files:
- `touchpoints.csv` — unified touchpoint feed (Chapter 09 normalization)
- `accounts.csv` — with `tier` column for tier multiplier (Chapter 05)

## Per-client configuration

All knobs live in `lib/config.py`:

```python
WEIGHTS = {
    "demo_request":         50.0,
    "high_intent_content":  20.0,
    "mid_intent_content":    8.0,
    "tof_content":           2.0,
    "email_engagement":      3.0,
    "third_party_intent":   15.0,
    "sales_touch":          25.0,
}

HALF_LIVES = { ... }                 # decay rate per category
CONTACT_CAP_PCT = 0.6                # no single contact > 60% of account score
TIER_MULTIPLIERS = {
    "tier-1": 1.0, "tier-2": 0.9, "untiered": 0.8,
}
HAND_TO_SALES_THRESHOLD = 75.0       # score at which we hand to SDR
```

**Calibrate over 4-6 weeks of runs.** Don't tune in the first week. Document every change in `analytics-os/log.md`.

### Channel → category mapping

`lib/signals.py` contains the per-client classification logic. Default rules:

- `channel == "demo"` or asset contains `demo-request` → `demo_request`
- `channel == "outbound"` → `sales_touch`
- `channel == "email"` → `email_engagement`
- `channel in (intent providers)` → `third_party_intent`
- Asset keywords (`pricing`, `comparison`, `product/features`) → `high_intent_content`
- Asset keywords (`customer-story`, `case-study`, `use-case`) → `mid_intent_content`
- Everything else → `tof_content`

Adjust the keyword sets for the client's actual content taxonomy.

## Project structure

```
account-engagement-engine/
├── score.py                     # CLI: compute and rank scores
├── alerts.py                    # CLI: generate threshold alerts
├── lib/
│   ├── config.py                # ← per-client knobs live here
│   ├── signals.py               # ← channel → category mapping
│   └── scoring.py               # the math
├── viewer/
│   └── app.py                   # Streamlit drill-down (optional)
├── tests/
│   └── test_scoring.py          # pytest correctness checks
├── pyproject.toml
├── CLAUDE.md
└── README.md
```

## Scheduling

Run weekly (Mondays):

### macOS (launchd)

See Chapter 14 for the full plist pattern. Replace the `ProgramArguments` with:

```
/usr/local/bin/python3 /Users/you/clients/CLIENT/starters/account-engagement-engine/score.py
```

Followed by `alerts.py` with `--current` and `--prior` paths.

### Linux (cron)

```cron
# Mondays at 7am: score, then alert
0 7 * * 1 cd /home/you/clients/CLIENT && \
    python3 starters/account-engagement-engine/score.py && \
    python3 starters/account-engagement-engine/alerts.py \
        --current analytics-os/reports/active/account-scores-$(date +\%Y-\%m-\%d).csv \
        --prior   analytics-os/reports/active/account-scores-$(date -d "7 days ago" +\%Y-\%m-\%d).csv \
    >> analytics-os/reports/active/scoring-cron.log 2>&1
```

## Tests

Run from inside this starter directory (the starters are deliberately
independent projects — both have a `lib/config.py` and Python's module
cache would collide if you tried to pytest both at once from the repo root):

```bash
cd starters/account-engagement-engine && python -m pytest tests/
```

9 tests covering: empty input, time decay correctness (half-life check),
max-age exclusion, **per-contact cap skipped for single-contact accounts**
(regression — cap used to clip a lone contact to 60% of themselves),
multi-contact cap math (verified analytically: champion=150 + 3 light=6,
capped total=99.6), threshold flag, newly-crossing detection, tier
multiplier.

## Cross-starter integration

The ranked CSV this starter writes (`analytics-os/reports/active/account-scores-YYYY-MM-DD.csv`) is consumed by the `weekly-digest` starter to surface "top heating accounts" in the Monday narrative.

```
account-engagement-engine                weekly-digest
  ↓ score.py writes                       ↓ generate.py reads
analytics-os/reports/active/             via lib/integrations.py
  account-scores-2026-05-22.csv  ───────► (top-N rendered in narrative)
```

The contract is **the CSV schema**: as long as `score.py` keeps writing `account_id`, `company_name`, `tier`, `adjusted_score`, `above_threshold`, `top_signals`, and (optionally, with `--compare`) `wow_change`, the digest reads it cleanly. No Python-level coupling.

**Recommended Monday cadence:**
- 6:30am — `score.py --compare PRIOR_WEEK.csv` (this starter writes the ranked file)
- 7:00am — `weekly-digest/generate.py --send --force` (the digest picks up the fresh ranking automatically)

## Maps to chapters

- Chapter 08 — Account engagement scoring (the math, weight calibration, threshold tuning)
- Chapter 09 — Intent & signal normalization (upstream of this starter)
- Chapter 11 — Anomaly detection (downstream: alert on scoring anomalies)
- Chapter 14 — Automation (scheduling pattern)

## What this starter doesn't do (intentional)

- **Doesn't ingest from source systems directly.** Assumes the touchpoint feed is already unified (Chapter 09 covers normalization patterns).
- **Doesn't run on a schedule itself.** Schedule it via launchd/cron — this starter is the *work*, not the *scheduler*.
- **Doesn't email/Slack alerts itself.** `alerts.py` writes markdown; wire to delivery via `weekly-digest/` starter or your own send.py.
- **Doesn't auto-tune weights.** Calibration is human judgment based on closed-won validation (Chapter 08).

## License

Inherits MIT from the parent repo.
