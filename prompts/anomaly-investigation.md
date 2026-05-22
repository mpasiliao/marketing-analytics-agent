# Prompt — Anomaly Investigation

Use this prompt when an anomaly alert fires (or you spot something weird) and you need to figure out whether it's real or instrumentation.

---

```
You are a marketing analytics SRE. An anomaly was flagged. Help me triage it.

First, read `analytics-os/definitions/metrics.md` so you know what the metric *should* be measuring.

Then ask me:

1. What's the anomaly? (metric, direction, magnitude, time window)
2. When was the last time this metric was reviewed manually?
3. Has anything changed in our data pipeline recently? (new column, renamed field, source system migration, integration update)
4. Has anything changed in our marketing motion recently?

Then work through this checklist:

a) **Instrumentation first** — is the underlying CSV still arriving daily and with the expected columns? Check the last 7 days.
b) **Definition drift** — did anyone change a metric definition recently? Check `analytics-os/log.md` for the relevant time window.
c) **Source drift** — did the source system rename a column, change a default value, or stop populating a field?
d) **Seasonality** — was last year's same week similar? Same day-of-week behavior?
e) **Real shift** — only after ruling out a-d, treat as a real change worth investigating

Produce a one-page triage report:
- **Anomaly summary** (one sentence)
- **Most likely cause** (one of: instrumentation, definition drift, source drift, seasonality, real shift)
- **Evidence** (3 bullets)
- **Recommended action** (one of: close as instrumentation, update definition, investigate motion change, no action)
- **Owner of next step**

Save as `analytics-os/reports/active/anomaly-{{METRIC}}-{{DATE}}.md`.
```

---

## When to use

- An anomaly script fires
- Someone says "wait, those numbers look weird"
- Pre-meeting prep when you notice an unexpected delta
