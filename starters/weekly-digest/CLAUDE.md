# Weekly-Digest — Starter Operating Instructions

You are working inside the `weekly-digest/` starter — a scheduled pipeline that produces a Monday-morning marketing digest for one B2B client.

## Project structure

```
weekly-digest/
├── generate.py                  # orchestrator (top-level entry)
├── compute_metrics.py           # metric table builder (CLI)
├── narrate.py                   # Claude subprocess + validation (CLI)
├── send.py                      # email delivery (CLI)
├── lib/
│   ├── config.py                # ← per-client knobs (paths, voice, threshold, backend)
│   ├── prompt.py                # ← prompt template + voice examples
│   └── validation.py            # number-in-narrative validator
├── tests/
│   ├── test_validation.py
│   └── test_stub_narrator.py
├── pyproject.toml
└── README.md
```

## Where the per-client knobs live

- `lib/config.py`:
  - `DATA_DIR`, `OUTPUT_DIR` — paths
  - `RECIPIENTS`, `SENDER_EMAIL` — who gets the digest
  - `BANNED_PHRASES` — voice control (corporate-speak → suggested replacements)
  - `MAX_NARRATIVE_WORDS` — length cap
  - `EMAIL_BACKEND` — `file` / `resend` / `smtp`
- `lib/prompt.py`:
  - `VOICE_EXAMPLES` — 2-3 sentences modeling the target voice. **The single highest-leverage tuning knob.**
  - The full prompt template — adjust structure or rules per client

Any change to these must also update `analytics-os/log.md` with the reason.

## Common tasks

### Test the pipeline without Claude installed

```bash
python generate.py --stub
```

The stub narrator emits a deterministic template-based narrative that always passes validation. Good for CI and local iteration.

### Generate against fresh client data

```bash
WEEKLY_DIGEST_DATA_DIR=/path/to/data/clean python generate.py
```

Output saved to `analytics-os/reports/active/weekly-digest-YYYY-MM-DD.md`.

### Try email delivery without actually emailing

The default `file` backend writes the digest to disk with email headers as frontmatter. Lets you verify the full pipeline without risk.

```bash
WEEKLY_DIGEST_BACKEND=file python generate.py --send --force
```

### Switch to real email when ready

```bash
WEEKLY_DIGEST_BACKEND=resend RESEND_API_KEY=re_... \
WEEKLY_DIGEST_RECIPIENTS=cmo@client.com \
python generate.py --send --force
```

### Tune the voice

Edit `lib/prompt.py` → `VOICE_EXAMPLES` to model how this client's CMO writes. Two sentences is enough; more is unnecessary and dilutes the signal.

### Run validation tests

```bash
pytest tests/
```

### Debug a narrative that keeps failing validation

1. Run `compute_metrics.py --json /tmp/metrics.json` to see the source table
2. Run `narrate.py --input /tmp/metrics.json --stub` to see a known-good narrative
3. Run `narrate.py --input /tmp/metrics.json` to see Claude's output and unsourced numbers
4. Adjust `lib/prompt.py` rules or `MAX_NARRATIVE_WORDS`

## Rules

- **Default to the `file` backend.** Real email goes out only after manual review confirms multiple weeks of clean output.
- **Read `analytics-os/definitions/` for context.** The narrator does this automatically via `lib/prompt.py`. If you change definitions, the next digest will use the new ones.
- **Never bypass validation** by widening the `is_acceptable` predicate without thinking. False negatives mean wrong numbers shipping.
- **Lock files matter.** Cron can fire overlapping jobs if the prior run took too long; the lock prevents corruption.
- **Don't store API keys in the repo.** Use env vars in the launchd plist or cron environment.

## Maps to chapters

- Chapter 13 — Narrative generation (the narrator)
- Chapter 14 — Automation + scheduling (the orchestrator)
- Chapter 11 — Anomaly detection (feeds anomalies into the digest)
- Chapter 08 — Account engagement (feeds top accounts into the digest)
