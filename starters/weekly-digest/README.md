# Weekly Digest Starter

> Scheduled pipeline that produces a Monday-morning marketing analytics digest for one B2B client. CSV → metric table → Claude-generated narrative → email delivery, with anti-hallucination validation.

## What it does

```
   Monday 7am
       ↓
1. Health-check inputs
2. Compute weekly metrics    (compute_metrics.py)
3. Generate narrative        (narrate.py — Claude subprocess + validation + retry)
4. Save to reports/active/   (always)
5. Preview + optional send   (send.py — file / Resend / SMTP)
```

Three independent CLIs (each runnable alone for debugging) composed by a single orchestrator (`generate.py`):

| Script | What it does | Runs alone |
|---|---|---|
| `compute_metrics.py` | Builds the weekly metric DataFrame (MQLs, SQLs, pipeline, closed-won) | ✓ — prints markdown table to stdout |
| `narrate.py` | Invokes Claude CLI with a structured prompt, validates output against the source table, retries on hallucination | ✓ — accepts metric JSON via stdin or `--input` |
| `send.py` | Delivers via file / Resend / SMTP backend | ✓ — `--subject` + `--body-file` |
| `generate.py` | Composes the above with health-checks, lock files, and preview-confirm flow | Top-level entry point |

## Quick start

From the repo root:

```bash
# Install
uv add duckdb pandas
# Optional: Resend backend + pytest
uv add requests pytest

# OR: pip install duckdb pandas requests pytest

# Stub mode — no Claude required (deterministic template narrator)
python starters/weekly-digest/generate.py --stub

# Full mode — needs Claude CLI in PATH
python starters/weekly-digest/generate.py

# Preview-and-send mode (manual confirmation)
python starters/weekly-digest/generate.py --send

# Production scheduled mode (no confirmation prompt)
python starters/weekly-digest/generate.py --send --force
```

Default behaviors:
- Reads CSVs from `analytics-os/data/samples/`
- Writes digest to `analytics-os/reports/active/weekly-digest-YYYY-MM-DD.md`
- Email backend defaults to `file` (writes to disk, doesn't email) — switch via env var when ready

## Environment variables

| Variable | Purpose | Default |
|---|---|---|
| `WEEKLY_DIGEST_DATA_DIR` | Where input CSVs live | `analytics-os/data/samples/` |
| `WEEKLY_DIGEST_OUTPUT_DIR` | Where digests get written | `analytics-os/reports/active/` |
| `WEEKLY_DIGEST_SENDER` | "From" email address | `analytics@example.com` |
| `WEEKLY_DIGEST_RECIPIENTS` | Comma-separated "to" list | (empty) |
| `WEEKLY_DIGEST_BACKEND` | `file`, `resend`, or `smtp` | `file` |
| `RESEND_API_KEY` | Resend backend API key | — |
| `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | SMTP backend creds | — |
| `CLAUDE_CLI` | Path to Claude CLI executable | `claude` (from PATH) |

## Module guide

### `compute_metrics.py`

Outputs a DataFrame with columns: `metric`, `this_week`, `prior_week`.

Default metrics (edit the function to add more):
- MQLs (count of `first_mql_date` in the 7-day window)
- SQLs (count of `first_sql_date`)
- Pipeline created (sum of `arr` from opps `created_date`)
- Closed-Won ARR (sum of `arr` from opps `close_date` where `is_closed_won`)
- Opportunities created (count)

```bash
python compute_metrics.py --as-of 2026-05-22 --json metrics.json
```

### `narrate.py`

Subprocess wrapper around Claude CLI. Three-layer prompt (per Chapter 13):
1. Definitions from `analytics-os/definitions/`
2. Recent decision log entries from `analytics-os/log.md`
3. Voice rules + the metric table

Anti-hallucination validation: every number in the narrative must come from the source table (or be on the always-OK list: years, small counts). On validation failure, re-prompts up to `NARRATIVE_MAX_RETRIES` times.

```bash
# Real Claude
python narrate.py --input metrics.json

# Stub mode (no Claude needed)
python narrate.py --input metrics.json --stub

# Strict mode (exit non-zero if validation still fails after retries)
python narrate.py --input metrics.json --strict
```

### `send.py`

Three backends:

- **`file`** (default) — Writes the digest to `OUTPUT_DIR` with email headers as frontmatter. No external dependencies, no risk of accidentally emailing the CMO during testing.
- **`resend`** — HTTP API. Requires `requests` package + `RESEND_API_KEY`.
- **`smtp`** — Standard library `smtplib`. Requires `SMTP_*` env vars.

```bash
# Test the file backend
python send.py --subject "Test" --body "Hello" --backend file
```

### `generate.py`

The orchestrator. Adds:
- **Health-check** — fails fast if input CSVs are missing or stale (>14 days old)
- **Lock file** — prevents overlapping cron firings
- **Preview pause** — by default, shows the narrative and asks before sending (skip with `--force`)
- **Structured logging** — every step logged, errors caught and reported

Exit codes:
- 0 — success
- 2 — lock file present (another instance running)
- 3 — narrative generation failed
- 4 — strict mode: unsourced numbers remain
- 5 — send failed
- 99 — unexpected error (logged with traceback)

## Cross-starter integration

The digest can include a **Top heating accounts** section pulled from the latest output of `starters/account-engagement-engine/`. The integration is filesystem-mediated — no Python imports between starters.

```
account-engagement-engine                weekly-digest
  ↓ score.py writes                       ↓ generate.py reads
analytics-os/reports/active/             analytics-os/reports/active/
  account-scores-2026-05-22.csv  ───────►  (loaded via lib/integrations.py)
                                          ↓ passed to narrate()
                                          ↓ rendered in narrative
                                         weekly-digest-2026-05-22.md
```

### How it works

1. `generate.py` calls `lib.integrations.load_top_heating_accounts()` after computing metrics
2. The helper looks for the most-recent `account-scores-*.csv` in `OUTPUT_DIR`
3. If found, it applies the configured selector and returns the top-N rows
4. If not found, it returns an empty DataFrame — the digest continues without a top-accounts section (graceful degradation)
5. The selected accounts are passed to `narrate()` and rendered in the narrative

### Configuration

In `lib/config.py`:

```python
TOP_ACCOUNTS_N = 5              # 0 to disable; 3-5 is the sweet spot for digests
TOP_ACCOUNTS_SELECTOR = "by_score"
# Options:
#   "by_score"                  — top-N by adjusted_score (default, simplest)
#   "by_wow_change"             — top-N by WoW change (surge signal — needs score.py --compare)
#   "above_threshold_by_score"  — only hand-to-sales-ready accounts
#   "above_threshold_by_wow"    — only above-threshold, ranked by surge
```

### Recommended pairing

```bash
# 6:30am Monday: score
python starters/account-engagement-engine/score.py \
    --compare analytics-os/reports/active/account-scores-2026-05-15.csv

# 7:00am Monday: digest (picks up the fresh scores automatically)
python starters/weekly-digest/generate.py --send --force
```

When `--compare` is used in scoring, switch the selector to `by_wow_change` to highlight accounts whose engagement *just jumped* — typically more newsworthy than the absolute leaderboard.

## Per-client configuration

Edit `lib/config.py` for the per-client knobs:

- **`BANNED_PHRASES`** — Map of corporate-speak to suggested replacements. The agent is told to avoid these. Adjust to the client's voice.
- **`MAX_NARRATIVE_WORDS`** — Length cap. 350 is a good default for executive readers.
- **`PRIOR_WEEKS_TO_COMPARE`** — How many weeks back the metric table compares (default 1)
- **`RECENT_LOG_ENTRIES`** — How much decision-log context to inject (default 5 latest)

Edit `lib/prompt.py` for the prompt template + voice examples (the most impactful tuning).

## Tests

Run from inside this starter directory (the starters are deliberately
independent projects — both have a `lib/config.py` and Python's module
cache would collide if you tried to pytest both at once from the repo root):

```bash
cd starters/weekly-digest && python -m pytest tests/
```

36 tests covering:
- `extract_numbers` regex robustness (signed numbers, embedded digits in
  identifiers like `tier-1`/`Q4`/`COVID-19`, trailing sentence periods)
- `table_numbers` includes raw values + computed WoW deltas
- `is_acceptable` strictly limited to years (no broad 0-31 fallback)
- `validate` end-to-end: clean narratives pass, hallucinated small
  percentages get caught (regression — `12%` used to slip through)
- Stub narrator: never produces unsourced numbers, picks largest delta
- Integration: graceful when no account-scores artifact exists, four
  selector modes work correctly, stub narrator with top accounts validates

## Scheduling

### macOS (launchd)

Create `~/Library/LaunchAgents/com.analytics.weekly-digest.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>                  <string>com.analytics.weekly-digest</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/local/bin/python3</string>
        <string>/Users/you/clients/CLIENT/starters/weekly-digest/generate.py</string>
        <string>--send</string>
        <string>--force</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Weekday</key><integer>1</integer>
        <key>Hour</key><integer>7</integer>
        <key>Minute</key><integer>0</integer>
    </dict>
    <key>WorkingDirectory</key>       <string>/Users/you/clients/CLIENT</string>
    <key>StandardErrorPath</key>      <string>/Users/you/clients/CLIENT/analytics-os/reports/active/digest-err.log</string>
    <key>StandardOutPath</key>        <string>/Users/you/clients/CLIENT/analytics-os/reports/active/digest-out.log</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>WEEKLY_DIGEST_BACKEND</key>     <string>resend</string>
        <key>RESEND_API_KEY</key>            <string>re_...</string>
        <key>WEEKLY_DIGEST_RECIPIENTS</key>  <string>cmo@client.com</string>
    </dict>
</dict>
</plist>
```

Load: `launchctl load ~/Library/LaunchAgents/com.analytics.weekly-digest.plist`

### Linux (cron)

```cron
0 7 * * 1 cd /home/you/clients/CLIENT && \
    WEEKLY_DIGEST_BACKEND=resend RESEND_API_KEY=re_... \
    /usr/bin/python3 starters/weekly-digest/generate.py --send --force \
    >> analytics-os/reports/active/digest-cron.log 2>&1
```

## The "preview week" rollout

Don't switch from `file` backend to real email on day one. Recommended progression (per Chapter 14):

| Week | Mode | Purpose |
|---|---|---|
| 1 | `generate.py` (no `--send`) | Get the prompt + voice right |
| 2 | `--send` with `file` backend | Confirm pipeline works end-to-end |
| 3 | `--send` with `resend`/`smtp` backend, interactive confirm | Build confidence, no scheduled fire yet |
| 4-5 | Same as week 3 but with cron scheduled fire still off | Run for two more weeks to catch edge cases |
| 6+ | `--send --force` via scheduled cron/launchd | Trust the system |

If at any point a narrative produces something you wouldn't have sent, roll back to manual.

## Project structure

```
weekly-digest/
├── generate.py                  # orchestrator
├── compute_metrics.py           # metric table builder
├── narrate.py                   # Claude subprocess + validation
├── send.py                      # email backends
├── lib/
│   ├── config.py                # ← per-client knobs
│   ├── prompt.py                # ← prompt template + voice examples
│   └── validation.py            # number-source validator
├── tests/
│   ├── test_validation.py
│   └── test_stub_narrator.py
├── pyproject.toml
├── CLAUDE.md
└── README.md
```

## Maps to chapters

- Chapter 13 — Narrative generation with Claude subprocess (the narrator)
- Chapter 14 — Automating weekly digests (the orchestrator + scheduling)
- Chapter 11 — Anomaly detection (can feed anomaly findings into the narrative via `narrate.narrate(table, anomalies=...)`)
- Chapter 08 — Account engagement scoring (top accounts can be added to the narrative)

## What this starter doesn't do (intentional)

- **Doesn't run the canary itself.** Anomaly findings come from `marketing-canary.py` (Chapter 11) — pass them in.
- **Doesn't score accounts itself.** Top accounts come from `account-engagement-engine` — pass them in.
- **Doesn't clean raw CSVs.** Assumes inputs are already cleaned (Chapter 04 patterns applied upstream).
- **Doesn't manage Claude API keys.** Uses the Claude CLI subprocess, so auth is whatever your Claude Code session uses.

## License

Inherits MIT from the parent repo.
