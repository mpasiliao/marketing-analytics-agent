# Chapter 07 — Multi-Touch Attribution in Code

> **Status:** stub (Phase 1). Full chapter coming in Phase 2.

## The premise

Attribution tools cost six figures. The underlying math is a few hundred lines of Python. This chapter implements **first-touch, last-touch, linear, U-shaped, W-shaped, and time-decay** attribution against your own touchpoint data, then compares the outputs side-by-side. You'll see why models disagree, what each is good for, and how to pick one you can defend.

## What you'll learn

- Reshaping touchpoints into per-deal journey paths
- Implementing each model in DuckDB SQL (and where pandas is cleaner)
- The 90/10 trap: most models agree on the dominant channel but disagree on the long tail
- How to write `analytics-os/definitions/attribution.md` and *defend* the choice in `log.md`
- Comparing model outputs in a single side-by-side table — the chart that ends attribution arguments

## Prerequisites

- Chapter 05 (touchpoints as a first-class entity)
- Chapter 06 (funnel and stage history mechanics)

## What's next

Chapter 08 — Account Engagement Scoring.
