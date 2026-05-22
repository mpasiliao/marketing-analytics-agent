# Chapter 12 — Streamlit Dashboards (CSV-Driven)

> **Status:** stub (Phase 1). Full chapter coming in Phase 2.

## The premise

Streamlit is the fastest way to put an analyst-facing dashboard in front of teammates. Point it at a folder of CSVs, write a few hundred lines, and you have a real-time funnel/attribution/account view that updates when a new export drops. No Looker license, no Tableau viewer seats, no warehouse credentials to manage.

## What you'll learn

- The Streamlit + DuckDB pattern: app reads CSVs from a known path, runs SQL, renders
- Pages: pipeline waterfall, attribution view, account engagement, anomaly log
- Hot-reload + file-watcher: drop a new CSV → dashboard refreshes
- Deploying: Streamlit Community Cloud, Tailscale Funnel, or a tiny VPS
- The trap: when your "quick dashboard" wants to become a product (and what to do then)

This chapter pairs with the `starters/pipeline-waterfall/` project.

## Prerequisites

- Chapter 06 (funnel mechanics)
- Chapter 07 (attribution)

## What's next

Chapter 13 — Narrative Generation with Claude Subprocess.
