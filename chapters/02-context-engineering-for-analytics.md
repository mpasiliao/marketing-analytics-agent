# Chapter 02 — Context Engineering for Analytics

> **Status:** full chapter (Phase 2)

## The premise

A coding agent without context is a faster intern. Useful, but you spend more time correcting it than it saves you. Give it the right context — the client's metric definitions, funnel stages, source-system quirks — and it becomes the analyst sitting next to you who already read the playbook.

This chapter is about engineering that context deliberately. By the end of it, your agent will answer "compute MQL→SQL conversion last quarter" using *this client's* MQL definition, not a generic one, and it will *cite the definition file* when it does.

## Why this matters more for analytics than for code

Most "context engineering" tutorials show you how to make an agent write better React components. That problem has a known canonical answer — there's a "right" way to write React, and the agent's training data already knows it.

Marketing analytics is different. There is no canonical MQL definition. There is no universally correct attribution model. The "right answer" is **whatever this client decided is right**, written down. Without that written-down context, the agent reverts to averages — and averages are wrong for every specific client.

The takeaway: in this repo, context engineering isn't about prompting tricks. It's about putting the client's decisions into markdown files the agent can find, then trusting that file structure.

## The three CLAUDE.md files

Open the repo root and search for `CLAUDE.md`. You'll find three (so far):

```
marketing-analytics-coding-agent/
├── CLAUDE.md                            # repo-level — kickoff onboarding
├── analytics-os/CLAUDE.md               # workspace-level — operating instructions
└── starters/.../CLAUDE.md               # starter-level (added in Phase 3)
```

Each does a different job:

| File | Role | Read by |
|---|---|---|
| Root `CLAUDE.md` | Kickoff conversation script for a new client engagement | The agent on first interaction |
| `analytics-os/CLAUDE.md` | Operating instructions for running analyses against this client's workspace | The agent during day-to-day work |
| Starter `CLAUDE.md` | Project-specific instructions (e.g., "this dashboard reads CSVs from `data/raw/`") | The agent inside that starter project |

Claude Code reads the closest `CLAUDE.md` to where you're working. When you cd into `analytics-os/`, the workspace-level file dominates. When you cd into `starters/pipeline-waterfall/`, the starter-level file dominates.

This is **context locality** — and it's the whole reason the per-client clone model works. Acme's `analytics-os/CLAUDE.md` says "Acme defines MQL as score ≥ 75." Northwind's says "Northwind defines MQL as form-fill + ICP fit." Same repo template, different in-clone customization, no leakage.

## The definitions folder is your spec

Open `analytics-os/definitions/`. There are four files:

- `metrics.md` — what MQL, SQL, pipeline, closed-won mean *here*
- `data-dictionary.md` — what every CSV column means
- `funnel.md` — stage names + transition criteria
- `attribution.md` — chosen attribution model + rationale

The agent reads these *before answering any analytical question*. That's the deal. If you've defined MQL in `metrics.md` as `lifecycle_stage = 'marketingqualifiedlead' AND email_domain NOT IN excluded_list`, then the agent will use *that* criterion when you ask for MQL counts.

If you haven't defined MQL anywhere, the agent will guess. The guess will look reasonable. It will also be wrong in ways you won't notice until your CMO asks "wait, why is our MQL number 18% off from what HubSpot reports?"

## A worked example: bad context vs good context

Suppose you ask:

> "Compute weekly MQL counts from `analytics-os/data/samples/contacts.csv`."

### Bad context: nothing in `definitions/metrics.md`

The agent looks at the file, sees a `lifecycle_stage` column with values like `marketingqualifiedlead`, `salesqualifiedlead`, `opportunity`, `customer`. It guesses: "MQL = `lifecycle_stage` is `marketingqualifiedlead`." It runs the count and gives you a number.

What's wrong?
- It counts contacts *currently* at MQL stage — not contacts who *passed through* MQL. A contact who's now a Customer was once an MQL. They're excluded from the count.
- It doesn't exclude internal/competitor domains.
- It uses snapshot semantics, not flow semantics.

The number is plausibly wrong by 30%+.

### Good context: `definitions/metrics.md` has the proper criterion

Your `metrics.md` says:

```sql
WHERE first_mql_date IS NOT NULL
  AND first_mql_date BETWEEN :start AND :end
  AND email_domain NOT IN (SELECT domain FROM excluded_domains)
```

The agent reads this, uses `first_mql_date` (a timestamp column that captures *when* the contact hit MQL), groups by week, and excludes the domains you've flagged.

The number is right. And next time you ask, the answer is reproducible — because the criterion is in a file, not in the agent's head.

## Writing a good metric definition

The skeleton in `analytics-os/definitions/metrics.md` ships with a template. Here's what each field *actually means*:

```markdown
## MQL (Marketing Qualified Lead)

**Question it answers:** ...        ← business question in plain English. One sentence.
**Unit:** ...                       ← count of what? contacts? accounts? ARR sum?
**Qualifying criterion (SQL-like):** ...
**Time grain:** ...                 ← per week? per day? cohort by acquisition month?
**Excludes:** ...                   ← what's filtered out
**Owner:** ...                      ← person who can change this definition
**Depends on / feeds:** ...         ← downstream metrics that move if this changes
**Defined on:** YYYY-MM-DD
**Last changed:** YYYY-MM-DD
```

The two fields most analysts skip: **Owner** and **Depends on / feeds**.

**Owner** matters because metric definitions are political. When the CMO says "I want MQL to also include people who attended a webinar," you need to know who has authority to change the definition. Putting the owner's name in the file prevents you from accepting a definition change in the hallway.

**Depends on / feeds** matters because changing MQL silently breaks MQL→SQL conversion, attribution model outputs, pipeline forecasts, the weekly digest. Writing the downstream dependencies down means you have to think about them before changing the upstream definition.

## The decision log

Open `analytics-os/log.md`. It's mostly empty in a fresh clone.

This file is your auditable history. Every time you change a metric definition, an attribution model, a funnel stage transition criterion, or a signal weight, you add an entry:

```markdown
## 2026-05-22 — MQL definition expanded to include webinar attendees

**Change:** Added `OR attended_webinar_in_last_30_days = TRUE` to the MQL criterion.

**Reasoning:**
- CMO requested this in April; sales pushed back, marketing won the argument
- Backfill against Q1 data showed +12% MQLs, +9% SQLs (not 1:1, so it's adding some real volume)
- Webinar attendance has 22% MQL→SQL rate vs 18% baseline — qualifying signal is real

**Affected files:** `definitions/metrics.md`, `reports/active/q2-forecast.md`

**Approved by:** Maria Chen (CMO), Dan Park (VP Sales) — both in 2026-05-21 sync

**Revisit when:** Q3 board prep, or if MQL→SQL drops below 15%
```

This is the artifact a BI tool can't give you. Six months later, when someone asks "why did MQL volume jump in May?", you point at this entry.

## Token efficiency: what to put where

Claude Code loads `CLAUDE.md` files into context automatically. The cost is your context budget — the more in those files, the less room for the actual question.

Rules of thumb:

- **CLAUDE.md files: ≤ 500 lines combined.** Keep them tight. Move long content to referenced files.
- **definitions/ files: as long as needed.** These get read on demand, not on every turn.
- **status.md and log.md: append-only.** Old entries don't need to be in active memory.
- **Reference, don't inline.** When CLAUDE.md needs to mention attribution rules, say "see `definitions/attribution.md`" rather than pasting them in.

A bloated CLAUDE.md is the most common context-engineering anti-pattern. If yours is approaching 1000 lines, you've put implementation details in the operating manual.

## The kickoff applies this chapter

If you walked through the kickoff in `client-kickoff.md`, you already did context engineering — you just didn't call it that. Days 3-4 of the kickoff are literally writing definitions into `analytics-os/definitions/`. The agent then uses those for the rest of the engagement.

This chapter is the conceptual frame: kickoff is the action. Now you know *why* you fill those files in.

## Try it

Against the committed sample CSVs in `analytics-os/data/samples/`:

1. Open `analytics-os/definitions/metrics.md`. Replace the `<!-- TODO -->` placeholders with proper definitions (for a fictional client — use the sample CSV column names: `lifecycle_stage`, `first_mql_date`, etc.).
2. Open Claude Code from the repo root.
3. Ask: *"Using the definitions in `analytics-os/definitions/metrics.md`, compute weekly MQL counts from `analytics-os/data/samples/contacts.csv`."*
4. Watch the agent read the definitions file, then write a DuckDB or pandas query that respects the criterion you wrote.
5. Modify the definition (e.g., add an exclusion). Re-ask. Watch the answer change correspondingly.

The point of the exercise: you'll feel the moment the agent stops guessing and starts citing your file.

## What's next

Chapter 03 — The CSV-First Stack. With your context engineered, now you need the substrate that lets the agent actually run queries against the CSV exports.
