# Chapter 11 — Anomaly Detection for Marketing Metrics

> **Status:** stub (Phase 1). Full chapter coming in Phase 2.

## The premise

Marketing breakage is silent. A form integration dies, paid spend gets paused without a notification, GA4 starts mis-attributing — and you find out three weeks later in a review. This chapter teaches you to detect anomalies *the day they happen* using lightweight statistical methods that don't require ML.

## What you'll learn

- Rolling baseline + z-score: the 80% solution
- Seasonal-aware methods: when day-of-week and month-of-quarter matter
- When to flag a "miss" vs. a "spike" — directionality matters
- Email/Slack/Discord alerts via Python — wire to your existing notification stack
- A `marketing-canary.py` pattern: nightly run, alert on N-sigma deviations

## Prerequisites

- Chapter 03 (CSV-first stack)

## What's next

Chapter 12 — Streamlit Dashboards.
