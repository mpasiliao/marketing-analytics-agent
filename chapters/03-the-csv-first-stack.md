# Chapter 03 — The CSV-First Stack

> **Status:** stub (Phase 1). Full chapter coming in Phase 2.

## The premise

Every B2B marketing tool — HubSpot, Salesforce, Marketo, Pardot, GA4, LinkedIn Ads, 6sense — exports CSVs. That's the universal interchange format. With **pandas** for row-level work, **DuckDB** for SQL-shaped questions, and **Claude** to drive both, you have an analytics stack that runs on your laptop in five minutes.

## What you'll learn

- The setup: `uv` for Python deps, DuckDB as a single binary, why this beats Anaconda
- `pandas` for what pandas is good at: dedupe, melt/pivot, fuzzy join, datetime math
- `duckdb` for what SQL is good at: aggregations, window functions, multi-table joins on CSVs *directly*
- The agent loop: load CSV → describe schema → ask question → agent writes SQL/pandas → run → iterate
- When to graduate (Snowflake, dbt) and when not to (most of the time)

## Prerequisites

- Python 3.10+ installed
- Comfort with `pip` or `uv`

## What's next

Chapter 04 — Cleaning Messy CRM/MA Exports. The unsexy chapter that saves projects.
