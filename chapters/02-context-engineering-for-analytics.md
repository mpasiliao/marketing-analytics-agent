# Chapter 02 — Context Engineering for Analytics

> **Status:** stub (Phase 1). Full chapter coming in Phase 2.

## The premise

Generic agents give generic analytics. The difference between "compute MQL→SQL conversion" returning a useful answer and a wrong one is whether the agent knows *your* MQL definition. That knowledge lives in `analytics-os/definitions/` — and this chapter teaches you to write those files correctly.

## What you'll learn

- The three CLAUDE.md files in this repo (root, `analytics-os/`, and starters) — what each one does
- How to write `definitions/metrics.md` so the agent uses your MQL definition, not a generic one
- The `data-dictionary.md` pattern — making CSV columns self-describing
- Why a `log.md` of definition changes is auditable history your BI tool can't give you
- Token-efficient context: how to scope what the agent reads when

## Prerequisites

- Chapter 01 (helpful, not required)

## What's next

Chapter 03 — The CSV-First Stack. Pandas + DuckDB + Claude.
