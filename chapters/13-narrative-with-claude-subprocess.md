# Chapter 13 — Narrative Generation with Claude Subprocess

> **Status:** stub (Phase 1). Full chapter coming in Phase 2.

## The premise

Numbers don't move executives. Stories do. Most analysts burn 3 hours per week translating their own metrics tables into board-readable prose. This chapter teaches you to invoke the Claude CLI as a Python subprocess that reads `analytics-os/definitions/` for context, takes a metric table as input, and emits a one-page narrative — in your company's voice — every Monday morning.

## What you'll learn

- The Claude-as-subprocess pattern (vs. API SDK) — when to pick which
- Prompt scaffolding: pass definitions + table + audience persona, get prose
- Voice control: how to keep the agent from defaulting to corporate-speak
- Anti-hallucination guardrails: enforce that numbers in the prose match the table exactly
- The `prompts/report-narrative.md` template — your reusable starting point

## Prerequisites

- Chapter 06 (you have a funnel table to narrate)
- Chapter 11 (anomaly outputs are great narrative input)

## What's next

Chapter 14 — Automating Weekly Board-Ready Digests.
