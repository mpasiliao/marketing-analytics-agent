# Chapter 06 — Funnel Analytics & Pipeline Waterfalls

> **Status:** stub (Phase 1). Full chapter coming in Phase 2.

## The premise

"What's our MQL→SQL conversion rate?" is a deceptively hard question. It depends on cohort, time window, attribution snapshot, and which definition of MQL you're using. This chapter shows how to compute funnel conversion, velocity, and leakage *correctly* from stage-history data — and how to build the waterfall view that boards actually want to see.

## What you'll learn

- The difference between **flow** (cohort-based conversion through time) and **snapshot** (current stage distribution) — and why mixing them lies to you
- Computing MQL→SQL→Opp→Closed-Won rates with stage histories
- Velocity metrics: days-in-stage, time-to-close, stage-to-stage transit
- The waterfall chart pattern (Sankey or stacked bar) — DuckDB SQL → matplotlib/plotly
- Diagnosing leakage: where the funnel narrows unexpectedly and why

## Prerequisites

- Chapter 04 (cleaning stage histories)
- Chapter 05 (data model)

## What's next

Chapter 07 — Multi-Touch Attribution in code.
