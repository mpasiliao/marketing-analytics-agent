# Weekly Digest Starter

> **Status:** stub (Phase 1). Full project coming in Phase 3.

A Python pipeline that:
- Pulls the week's CSV exports from `analytics-os/data/raw/`
- Computes funnel + attribution + anomaly tables using the company's definitions
- Generates a board-readable markdown digest via Claude subprocess (using `prompts/report-narrative.md`)
- Optionally emails the digest via SMTP/Postmark/Resend
- Includes a "preview mode" — write to disk first, send only on confirm

## When it lands (Phase 3)

```
starters/weekly-digest/
├── generate.py                  # main pipeline
├── compute_metrics.py           # funnel + attribution + anomaly tables
├── narrate.py                   # Claude subprocess invocation
├── send.py                      # email delivery
├── templates/
│   └── digest.md.j2             # markdown template
├── .claude/commands/
│   └── weekly-digest.md         # slash command
├── pyproject.toml
└── README.md (full)
```

Maps to Chapters 13 and 14.

## Future cadence

Once shipped, schedule via `launchd` (macOS) or `cron` (Linux) for Monday-morning generation.
