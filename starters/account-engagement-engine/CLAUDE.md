# Account-Engagement-Engine — Starter Operating Instructions

You are working inside the `account-engagement-engine/` starter — a CLI + viewer for scoring B2B accounts by engagement signal weight + time decay.

## Project structure

```
account-engagement-engine/
├── score.py                     # CLI: compute and rank scores
├── alerts.py                    # CLI: generate threshold alerts
├── lib/
│   ├── config.py                # ← per-client knobs (weights, half-lives, threshold)
│   ├── signals.py               # ← channel → category mapping
│   └── scoring.py               # the math
├── viewer/
│   └── app.py                   # Streamlit drill-down
├── tests/test_scoring.py
├── pyproject.toml
└── README.md
```

## Where the per-client knobs live

`lib/config.py` is the file you edit per client:

- `DATA_DIR` — where the input CSVs live (override via `ACCOUNT_ENGINE_DATA_DIR`)
- `OUTPUT_DIR` — where ranked CSVs and alerts get written
- `WEIGHTS` — base weight per signal category
- `HALF_LIVES` — time-decay half-life per category
- `CONTACT_CAP_PCT` — anti-domination cap (default 0.6)
- `TIER_MULTIPLIERS` — tier-based score adjustment (set all to 1.0 to disable)
- `HAND_TO_SALES_THRESHOLD` — score at which an account is alerted to sales

`lib/signals.py` is the channel → category classification. Edit the keyword sets and channel mappings to match the client's actual asset/channel taxonomy.

Any change to either file must also be reflected in `analytics-os/signals/definitions.md` and logged in `analytics-os/log.md`.

## Common tasks

### Score against fresh client data

```bash
ACCOUNT_ENGINE_DATA_DIR=/path/to/data/clean python score.py
```

### Compare current run to last week

```bash
python score.py --compare /path/to/last-weeks-scores.csv
```

This adds a `wow_change` column to the output. Use this output as the input to `alerts.py --prior`.

### Tune a weight

1. Edit `WEIGHTS` in `lib/config.py`
2. Re-run `score.py`
3. Compare new top-10 against the prior top-10 — look for unexpected jumps/drops
4. If reasonable, commit. If not, revert.
5. Log the change in `analytics-os/log.md` regardless of outcome

### Add a new signal category

1. Add the key to `CATEGORIES`, `WEIGHTS`, `HALF_LIVES` in `lib/config.py`
2. Update `channel_to_category()` in `lib/signals.py` to route touchpoints to it
3. Add a row to `analytics-os/signals/definitions.md`
4. Re-run scoring

### Calibrate the threshold

The starting threshold (`HAND_TO_SALES_THRESHOLD = 75`) is a guess. After 4-6 weeks of running:

1. Count how many distinct accounts crossed threshold per month
2. Compare to actual SDR capacity (target: ~5 accounts/week per SDR)
3. Adjust threshold up if over-firing, down if under-firing
4. Log the change

## Rules

- **Read `analytics-os/signals/definitions.md` and `analytics-os/log.md`** before changing any weight or threshold.
- **Never alter `lib/scoring.py` to change the math semantics** without updating the test in `tests/test_scoring.py` to match the new contract.
- **Don't commit ranked CSVs or alerts to git.** They contain client data and live in `analytics-os/reports/active/` which is intentionally outside the starter folder so the gitignore picks up data correctly.
- **Run the tests** (`pytest tests/`) after any change to `lib/scoring.py`.
- **The sample CSVs are tiny.** Most accounts will score zero or below threshold against samples. That's expected — real exports populate the leaderboard.

## Maps to chapters

- Chapter 08 — Account engagement scoring (math + calibration)
- Chapter 09 — Intent + signal normalization (upstream)
- Chapter 14 — Automation (scheduling pattern)
