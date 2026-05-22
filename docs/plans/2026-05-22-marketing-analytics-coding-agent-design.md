# Marketing Analytics Coding Agent — Design Doc

**Date:** 2026-05-22
**Status:** Approved (Phase 1 scaffold) — pivoted to embedded-analyst-per-client model mid-scaffold
**Inspiration:** [gtm-coding-agent](https://github.com/shawnla90/gtm-coding-agent)

---

## Why this repo exists

B2B marketing analytics today means waiting on a BI team, paying for another dashboard tool, or duct-taping spreadsheets. None of those produce understanding — they produce slides. And for an **embedded marketing analyst** working with multiple clients, none of them produce something the client owns when the engagement ends.

This repo is an opinionated starter kit for **embedded marketing analysts, marketing-ops consultants, and fractional analytics leads** who want to use **coding agents + Python + CSV exports** to deliver per-client B2B marketing analytics — locally, transparently, and as a clean handoff artifact.

It mirrors the shape of [gtm-coding-agent](https://github.com/shawnla90/gtm-coding-agent), but anchored on analytics instead of outbound, and with a **per-client clone model** as the primary distribution shape.

---

## The anchor (updated)

> An embedded marketing analyst engaged by a B2B client. They clone this repo into `~/clients/<client-slug>/`, run a structured week-one kickoff that fills in the client's definitions/funnel/attribution/accounts/signals in `analytics-os/`, then run weekly analytics from inside that workspace. When the engagement ends, the workspace is handed back to the client as a deliverable.
>
> **One clone per client. No cross-contamination of definitions or data.**

Every file in this repo assumes that worldview.

## What changed from the original anchor

The original draft anchored on a generic "B2B marketing analyst" — solo, in-house, agency, or ABM. After Phase 1 scaffold, the audience was tightened to **embedded analysts who clone per client**. The four modes (solo-marketer, in-house-analyst, agency, abm-analyst) were collapsed into one (`embedded-analyst.md`) with sub-modes for engagement intensity (retainer / project / audit / fractional). A new `client-kickoff.md` was added at root as the week-one workflow.

---

## The three pillars

| Pillar | Folder | Role |
|---|---|---|
| **Educational chapters** | `chapters/` | 15 chapters teaching CSV-first marketing analytics with coding agents |
| **Analytics-OS skeleton** | `analytics-os/` | Markdown workspace where the agent reads metric definitions, funnel stages, target accounts, attribution model, and active reports |
| **Starter projects** | `starters/` | 3 deployable starters: pipeline-waterfall dashboard, account-engagement engine, weekly-digest generator |

---

## Opinionated tooling

Mirror of the original's opinions about Apollo/Apify/Claude:

- **Python + pandas + DuckDB** — the analysis substrate. DuckDB queries CSVs directly, no warehouse setup.
- **Streamlit** — analyst-facing dashboards. Faster than Next.js for analytics-shaped UIs.
- **Claude subprocess** — narrative generation (digest writing, anomaly explanation, report copy).
- **Markdown** — every definition, every decision. Version-controlled, auditable.

---

## Chapter list

| # | Chapter | What you learn to do |
|---|---|---|
| 01 | Why coding agents beat BI tools for B2B marketing analytics | Choose between dashboards-you-rent vs. notebooks-you-own |
| 02 | Context engineering for analytics — CLAUDE.md, metric definitions, data dictionary | Make the agent answer "what's an MQL here?" correctly every time |
| 03 | The CSV-first stack — pandas + DuckDB + Claude | Query CSVs with SQL, no warehouse needed |
| 04 | Cleaning messy CRM/MA exports — dedupes, stage histories, joins | Turn raw HubSpot/SFDC exports into analysis-ready tables |
| 05 | The B2B marketing data model — leads, contacts, accounts, opps, touchpoints | Build a mental + file model every chapter reuses |
| 06 | Funnel analytics & pipeline waterfalls — conversion, velocity, leakage | Compute MQL→SQL→Opp→CW rates from CSV exports |
| 07 | Multi-touch attribution in code — first/last/linear/U/W | Implement attribution models without buying an attribution tool |
| 08 | Account engagement scoring — target-account-aware models | Score accounts from web visits, content, intent, form fills |
| 09 | Intent & signal data — normalize, dedupe, score, surface | Combine 6sense/G2/web signals into one ranked feed |
| 10 | Cohort & velocity analysis for B2B | Compare cohorts by source/segment/quarter; spot drift early |
| 11 | Anomaly detection for marketing metrics | Catch a broken form or paid-channel collapse the day it happens |
| 12 | Analyst dashboards with Streamlit (CSV-driven) | Ship a shareable dashboard in an afternoon |
| 13 | Narrative generation with Claude subprocess | Turn metric tables into executive-readable prose |
| 14 | Automating weekly board-ready digests | A cron job emails a marketing recap every Monday |
| 15 | Putting it together — the analytics workspace in practice | A worked end-to-end example using the `analytics-os/` skeleton |

---

## `analytics-os/` skeleton

```
analytics-os/
├── CLAUDE.md                    # operating instructions for the agent
├── status.md                    # current analytics priorities
├── log.md                       # decision log
│
├── definitions/                 # ← the source of truth
│   ├── metrics.md               #   MQL, SQL, pipeline, velocity, etc.
│   ├── data-dictionary.md       #   every CSV column explained
│   ├── funnel.md                #   stages + transition criteria
│   └── attribution.md           #   chosen model + rationale
│
├── accounts/                    # ABM context
│   ├── tier-1.md
│   ├── tier-2.md
│   └── segmentation.md
│
├── signals/                     # what counts as engagement
│   └── definitions.md
│
├── sources/                     # where CSVs come from
│   ├── hubspot.md
│   ├── salesforce.md
│   ├── ga4.md
│   └── _source-template.md
│
├── reports/
│   ├── active/
│   └── archive/
│
├── data/                        # local CSV staging
│   ├── raw/                     #   (gitignored) fresh exports
│   ├── clean/                   #   (gitignored) processed
│   └── samples/                 #   tiny sample CSVs committed for examples
│
└── engine/
    └── prompts/                 #   company-customized analytics prompts
```

**The heart of the system is `definitions/`.** Every chapter and every starter project reads from these files. When the user asks "compute MQL→SQL conversion last quarter," the agent first reads `definitions/metrics.md` and `definitions/funnel.md` so it uses *this company's* definitions.

---

## Starters

| Starter | Maps to | What it is |
|---|---|---|
| `pipeline-waterfall/` | Ch 06–07, 12 | Streamlit + DuckDB. Drop HubSpot/SFDC CSVs → waterfall, funnel, velocity, attribution |
| `account-engagement-engine/` | Ch 08–09 | Python + DuckDB. Weighted account engagement score + threshold alerts |
| `weekly-digest/` | Ch 13–14 | Python + Claude subprocess. Board-readable markdown digest, optionally emailed |

---

## Modes (single persona)

- `embedded-analyst.md` — the only mode. Sub-modes inside for engagement intensity: weekly retainer, fixed-scope project, audit-and-handoff, fractional analytics lead.

## Root-level workflows (added during pivot)

- `client-kickoff.md` — checklist version of the week-one workflow that the conversational `CLAUDE.md` walks through

---

## Prompts (root)

- `metric-definition.md`
- `attribution-model-chooser.md`
- `funnel-diagnosis.md`
- `account-scoring-design.md`
- `anomaly-investigation.md`
- `report-narrative.md`

---

## Phased implementation plan

**Phase 1 — Scaffold (this session)**
- Create all folders
- Write full `CLAUDE.md` + `README.md`
- Write all 4 modes
- Write all 6 prompts
- Build `analytics-os/` skeleton with templated definition files (with TODO markers for company-specific values the user fills in)
- Commit sample CSVs in `analytics-os/data/samples/`
- Write 15 chapter stubs (title + 1-paragraph summary)
- `.gitignore`, `LICENSE`, initial commit

**Phase 2 — Expand chapters (later sessions, one per session)**
- Each chapter gets runnable code, sample CSVs, exercises

**Phase 3 — Build starters (later sessions, one per starter)**
- `pipeline-waterfall/` first (highest-leverage)
- `account-engagement-engine/` second
- `weekly-digest/` third

---

## Design decisions worth recording

- **CSV-first, not OAuth-first.** Lowers friction to zero. DuckDB makes it ergonomic.
- **Markdown definitions, not YAML configs.** Humans read and edit these; agents read them too.
- **Streamlit over Next.js for starters.** Analyst audience prefers Python; faster iteration.
- **Sibling repo, not subfolder.** Lets it evolve independently of `gtm-coding-agent`.
- **Phase 1 is breadth, not depth.** A coherent shell is more valuable than a half-finished feature.
