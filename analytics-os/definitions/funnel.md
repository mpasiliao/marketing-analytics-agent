# Funnel Definition

> **Purpose:** define your funnel stages, transition criteria, ownership, and time conventions in one place. Every funnel-shaped report reads from this file.

---

## Stages (in order)

| Order | Stage | Definition | Transition criterion | Owner |
|---|---|---|---|---|
| 1 | **Visitor** | Anyone on the website | Pageview event | Marketing |
| 2 | **Lead** | Has provided contact info | Form fill, demo request, or content gate | Marketing |
| 3 | **MQL** | Hit marketing's qualification bar | <!-- TODO: e.g. fits ICP + has engagement signal --> | Marketing |
| 4 | **SQL** | Sales has accepted the lead | <!-- TODO: e.g. SDR sets meeting --> | Sales (SDR) |
| 5 | **Opp** | Active sales opportunity | <!-- TODO: e.g. discovery call completed --> | Sales (AE) |
| 6 | **Closed-Won** | Deal signed | Contract signed, billing started | Sales (AE) |
| 6b | **Closed-Lost** | Deal disqualified or lost | Opp marked lost in CRM | Sales (AE) |

> Customize this for your funnel. Add/remove stages. Rename to match your CRM.

---

## Transition windows

- **Visitor → Lead:** instant (single session)
- **Lead → MQL:** up to <!-- TODO: e.g. 30 days --> of nurture before qualifying
- **MQL → SQL:** up to <!-- TODO: e.g. 14 days --> SLA for SDR acceptance
- **SQL → Opp:** up to <!-- TODO: e.g. 14 days --> for discovery completion
- **Opp → Closed:** typical sales cycle: <!-- TODO: e.g. 60 days median -->

---

## Cohort conventions

- **Cohort key:** First time the entity entered the *upstream* stage. (For "MQL→SQL conversion this quarter", cohort = MQLs created this quarter.)
- **Conversion window:** 90 days from cohort entry, unless documented otherwise per-metric in `metrics.md`.
- **Open cohort handling:** Cohorts younger than the conversion window are reported with an "in-progress" flag, not as a real conversion rate.

---

## Stage skips

Some entities skip stages. Document how to handle:

| Skip pattern | How to count |
|---|---|
| Visitor → Lead → SQL (skipped MQL) | Count as both an MQL and an SQL in the same week |
| Lead → Opp (skipped MQL + SQL) | <!-- TODO: your rule — usually count up the chain --> |
| MQL → Closed-Lost (no SQL) | Counts as MQL exit; does not count as SQL |

---

## Re-entry

If an entity re-enters the funnel (lost deal that comes back), default rule:
- Treat as a new cohort entry at the highest stage they re-enter
- Original cohort retains the original close-lost outcome
- Log the re-entry rule choice and any per-company adjustments
