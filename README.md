# Marketing Analytics Coding Agent — Embedded Analyst Edition

**A per-client B2B marketing analytics workspace for embedded analysts.** Clone once per client engagement. Each clone becomes that client's source of truth for metric definitions, funnel stages, attribution model, target accounts, signals, and reports.

You bring the skill set. The repo gives you a structured workspace, opinionated tooling, and 15 chapters of how-to so each new client engagement starts from the same playbook.

> Inspired by and built as a sibling to [gtm-coding-agent](https://github.com/shawnla90/gtm-coding-agent). Same shape, different anchor: analytics instead of outbound.

---

## Who this is for

You are an embedded marketing analyst, marketing-ops consultant, or fractional analytics lead working with **multiple B2B clients**. Each client has different funnel definitions, different stacks, different reporting needs. You want:

- A repeatable workspace structure you set up once per client
- Definitions in markdown that you can hand to the next analyst (or back to the client) cleanly
- Coding-agent-driven analysis on CSV exports, without standing up a warehouse
- Auditable history of every definition change you make on the client's behalf

---

## The per-client model

```
~/clients/
├── acme-corp/                          ← clone of this repo, customized for Acme
│   ├── CLAUDE.md
│   ├── analytics-os/                   ← Acme's metric defs, funnel, accounts...
│   └── ...
├── northwind/                          ← clone of this repo, customized for Northwind
│   ├── CLAUDE.md
│   ├── analytics-os/                   ← Northwind's metric defs (different from Acme!)
│   └── ...
└── globex/
    └── ...
```

**One clone per client. No cross-contamination.** Acme's MQL definition lives in Acme's `analytics-os/definitions/metrics.md`. Northwind's lives in Northwind's. Two different files, two different repos.

---

## Anatomy of this repo

```
marketing-analytics-coding-agent/
│
├── CLAUDE.md                              # interactive client-kickoff onboarding   ← START HERE
├── client-kickoff.md                      # week-one workflow checklist
├── README.md                              # you are here
│
├── chapters/                              # 15 educational chapters
│   ├── 01-coding-agents-vs-bi-tools.md
│   ├── 02-context-engineering-for-analytics.md
│   ├── 03-the-csv-first-stack.md
│   ├── 04-cleaning-crm-exports.md
│   ├── 05-the-b2b-marketing-data-model.md
│   ├── 06-funnel-analytics-and-waterfalls.md
│   ├── 07-multi-touch-attribution.md
│   ├── 08-account-engagement-scoring.md
│   ├── 09-intent-and-signal-data.md
│   ├── 10-cohort-and-velocity-analysis.md
│   ├── 11-anomaly-detection.md
│   ├── 12-streamlit-dashboards.md
│   ├── 13-narrative-with-claude-subprocess.md
│   ├── 14-automating-weekly-digests.md
│   └── 15-putting-it-together.md
│
├── engine/                                # tool documentation
│   ├── duckdb.md
│   ├── pandas.md
│   ├── claude-subprocess.md
│   └── _tool-template.md
│
├── analytics-os/                          # THE CLIENT WORKSPACE (customize per client)
│   ├── CLAUDE.md
│   ├── definitions/                       #   client's metrics, funnel, attribution, dict
│   ├── accounts/                          #   client's target account tiers
│   ├── signals/                           #   client's engagement signal weights
│   ├── sources/                           #   client's source-system export docs
│   ├── reports/                           #   reports you've shipped for this client
│   ├── data/                              #   client's CSV staging (gitignored)
│   ├── engine/prompts/                    #   client-specific prompts
│   ├── status.md
│   └── log.md
│
├── modes/                                 # operating modes
│   └── embedded-analyst.md                #   the one mode this repo supports
│
├── templates/                             # reusable templates (Phase 2)
├── examples/                              # worked examples (Phase 2)
│
├── prompts/                               # ready-to-use AI prompts
│   ├── metric-definition.md
│   ├── attribution-model-chooser.md
│   ├── funnel-diagnosis.md
│   ├── account-scoring-design.md
│   ├── anomaly-investigation.md
│   └── report-narrative.md
│
└── starters/                              # deployable starter projects (Phase 3)
    ├── pipeline-waterfall/
    ├── account-engagement-engine/
    └── weekly-digest/
```

---

## Quick start (new client engagement)

```bash
# 1. From your ~/clients/ directory:
git clone <this-repo-url> acme-corp
cd acme-corp

# 2. Optional but recommended: detach from the template's git history
rm -rf .git && git init -b main
# Now this client's repo has its own clean history

# 3. Open in Claude Code
claude

# 4. Type this
> help me kick off this client
```

Claude reads `CLAUDE.md`, walks you through the kickoff (see `client-kickoff.md` for the full checklist), and helps you fill in the client's `analytics-os/definitions/metrics.md` as the first deliverable.

---

## What the kickoff covers (week one)

See `client-kickoff.md` for the full version. The short list:

1. Document the client's source systems in `analytics-os/sources/`
2. Nail down their funnel stages in `analytics-os/definitions/funnel.md`
3. Lock metric definitions (MQL, SQL, Pipeline, CW) in `analytics-os/definitions/metrics.md`
4. Choose an attribution model and document it in `analytics-os/definitions/attribution.md`
5. If ABM is in scope: build tier-1 list in `analytics-os/accounts/tier-1.md` and signal weights in `analytics-os/signals/definitions.md`
6. Pull one CSV export, run it through Chapter 04 (cleaning) and Chapter 06 (funnel) — ship something visible by end of week 1

---

## Philosophy

Most marketing analytics tools sell you a dashboard. This gives you a workspace.

**For an embedded analyst,** the workspace is what you actually leave behind. A dashboard can be cancelled. A markdown workspace with versioned metric definitions, a decision log, and reproducible scripts is something the client owns when you hand it back.

That's the deliverable. The dashboards and digests are just the visible output.

---

## Built with

- [Claude Code](https://claude.ai/code) — AI coding agent (primary)
- Python 3.10+ — scripting and analysis
- [pandas](https://pandas.pydata.org) — row-level transformations
- [DuckDB](https://duckdb.org) — SQL on CSVs without a warehouse
- [Streamlit](https://streamlit.io) — analyst-facing dashboards
- Markdown — every definition, every decision

---

## License

MIT — use it, fork it, customize per client.

---

<p align="center">
  <em>One clone per client. Hand the workspace back when the engagement ends.</em>
</p>
