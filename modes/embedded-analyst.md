# Mode — Embedded Marketing Analyst

**Profile:** You're an embedded marketing analyst, marketing-ops consultant, or fractional analytics lead. You take on B2B clients one at a time. For each client, you clone this repo into `~/clients/<client-slug>/`, customize it during a structured kickoff (see `client-kickoff.md`), and run analytics from inside that customized workspace.

You are the only persona this repo supports. Other variants (solo founder, in-house analyst, agency-with-shared-prompts) have been deliberately removed to keep the workspace coherent.

---

## What this mode optimizes for

- **One clone per client.** No cross-contamination of definitions or data.
- **A defensible handoff artifact.** When the engagement ends, the markdown workspace IS the deliverable.
- **A fast, structured week-one kickoff.** See `client-kickoff.md` for the day-by-day.
- **Per-client agent context.** Every analysis the agent runs uses *this client's* definitions, not generic ones or another client's.

---

## Engagement intensity (sub-mode within embedded analyst)

How much of the workspace to fill in depends on the engagement shape:

### A. Weekly retainer (3+ months)

Use the **full** `analytics-os/` skeleton.

- All four `definitions/` files filled in week 1
- `accounts/` and `signals/` if ABM is in scope
- All relevant `sources/` documented
- Ongoing reports archived weekly to `reports/archive/`
- `log.md` updated every time a definition changes

### B. Fixed-scope project (4-8 weeks)

Use a **focused** subset — only the analytics-os pieces relevant to the project deliverable.

- `definitions/metrics.md` for the metrics involved
- `definitions/funnel.md` if the project is funnel-shaped
- `definitions/attribution.md` if the project is attribution-shaped
- Skip `accounts/` and `signals/` unless ABM-relevant
- Heavier weight on one starter project (`pipeline-waterfall`, `account-engagement-engine`, or `weekly-digest`)

### C. Audit & handoff (2-3 weeks)

Use the workspace as a **documentation tool** more than an active analytics environment.

- Document the client's *current* metric definitions in `definitions/metrics.md` (as they exist today, not as you'd redesign them)
- Document the *current* attribution model — flag concerns in `log.md` but don't change it
- Output is usually one big `reports/active/audit-report.md` plus the documented workspace
- The workspace itself is the value — the audit is a snapshot, the workspace continues

### D. Fractional analytics lead (multi-month, multi-touchpoint)

Like A but with more time horizon for building.

- Full workspace from week 1
- One starter project per quarter (waterfall in Q1, scoring engine in Q2, digest in Q3)
- `log.md` becomes a strategic artifact — definition changes mapped to business outcomes

---

## Per-client workspace conventions

Adopt these so each client's repo feels familiar even though contents differ:

- **Repo name = client slug** (e.g. `~/clients/acme-corp/`)
- **First commit message:** `"initial scaffold from marketing-analytics-coding-agent template"`
- **Client identity** lives at the top of `analytics-os/CLAUDE.md`
- **The anchor question** (the one deliverable the client asked for) lives at the top of `analytics-os/status.md`
- **Branch convention:** `main` for stable, `analysis/<topic>` for ad-hoc exploration, `report/<name>` for deliverables in progress

---

## What NOT to do in embedded-analyst mode

- **Don't share metric definitions across clients.** Acme's MQL is not Northwind's MQL. The repos are isolated for a reason.
- **Don't store raw client data in remotes you control.** `data/raw/` and `data/clean/` are gitignored. If you push the repo to a remote, push to the client's remote (their GitHub org, their GitLab), not yours.
- **Don't override a client's existing definitions silently.** If you'd define MQL differently, document the alternative in `log.md` as a recommendation — let the client decide.
- **Don't write your portfolio-level patterns into the client repo.** If you have a personal playbook across clients, keep it separately (out of scope for this repo).

---

## When to graduate the client past this repo

This repo's design ceiling is roughly:

- ✓ Up to ~10M rows per CSV (DuckDB handles fine)
- ✓ Up to ~50 metric definitions in `metrics.md`
- ✓ Up to ~5 source systems
- ✓ Weekly-or-slower reporting cadence

Past that, the client probably needs:
- A real warehouse (Snowflake, BigQuery, Postgres)
- dbt or similar for transformations
- A BI tool for stakeholder-facing dashboards

When that day comes, the markdown definitions in `analytics-os/definitions/` translate cleanly to dbt model docs and a metric layer. The workspace doesn't die — it becomes the spec for the next layer.
