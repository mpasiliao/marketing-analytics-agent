# Chapter 15 — Putting It Together

> **Status:** full chapter (Phase 2)

## The premise

The previous 14 chapters taught individual techniques. This chapter walks through a complete embedded engagement from the analyst's perspective, using a fictional client (**Northwind Telemetry**) to show how the pieces compose into a working analytics function.

Read this chapter when you've done a couple of real client kickoffs and want to see how a mature workspace looks, or when you're about to take on your first one and want a complete reference.

## Meet the client: Northwind Telemetry

**Company:** Northwind Telemetry, Inc.
**What they sell:** Observability platform (logs, metrics, traces) for engineering teams at mid-market B2B SaaS companies.
**Buyer:** Heads of Engineering / Platform / DevOps at companies with 200-2000 employees.
**Pricing:** Annual subscriptions, $30K–$200K ARR.
**GTM motion:** Product-led growth with sales-assist. Free tier → paid conversion is the primary funnel.

**Engagement:** 6-month fractional analytics retainer. CMO Maria wants:
1. A weekly digest she can forward to the CEO
2. Honest attribution analysis (currently using last-touch in HubSpot — she doesn't trust it)
3. A way to surface accounts that are heating up so SDRs prioritize them

**Stack:**
- CRM: HubSpot
- Marketing automation: HubSpot
- Web analytics: GA4 + Plausible
- Ad platforms: Google Ads, LinkedIn Ads
- No intent provider yet (CMO wants to evaluate one)
- No BI tool (the data team has Snowflake but no Looker license)

That's the brief. Now let's spin up the workspace.

## Week 1: Kickoff

### Day 1 — clone + identity

```bash
mkdir -p ~/clients
cd ~/clients
git clone https://github.com/your-org/marketing-analytics-coding-agent northwind-telemetry
cd northwind-telemetry
rm -rf .git && git init -b main
git add . && git commit -m "initial scaffold from marketing-analytics-coding-agent template"
claude  # open Claude Code
> help me kick off this client
```

In `analytics-os/CLAUDE.md`, fill in:

```markdown
## Client Identity

**Client name:** Northwind Telemetry
**What they sell:** Observability platform for B2B SaaS engineering teams
**ICP / who they sell to:** Heads of Engineering at B2B SaaS, 200-2000 employees, US/EU
**Engagement shape:** 6-month fractional analytics retainer
**Anchor question:** Weekly digest the CMO can forward + honest attribution + account-heat surfacing
**Client-side point of contact:** Maria Chen, CMO
**Engagement start date:** 2026-05-22
**Engagement end / handoff target:** 2026-11-22
```

Add the first entry to `analytics-os/log.md`:

```markdown
## 2026-05-22 — Engagement kickoff

**Change:** Started 6-month fractional retainer with Northwind.
**Reasoning:** CMO wants weekly digest, attribution clarity, account heat surfacing.
**Initial setup:** Workspace cloned. Identity recorded. Beginning definitions work day 2.
```

### Day 2 — stack discovery

Create `analytics-os/sources/hubspot.md` (already a template — fill in Northwind-specifics):
- Pull contacts, deals, deal pipelines, form subs, engagements
- Weekly export, Monday morning
- Quirks: `vid` is the contact ID; lifecycle stage uses snake-case in exports

Create `analytics-os/sources/ga4.md`:
- BigQuery export to CSV via scheduled job
- `user_id` parameter sent on login (resolution works for logged-in users only)
- Anonymous resolution rate observed: 8%

Create `analytics-os/sources/linkedin-ads.md` and `google-ads.md` from `_source-template.md`.

Pull a first HubSpot contacts export. Drop in `analytics-os/data/raw/hs_contacts.csv`. Verify the column shape matches the dictionary template.

### Day 3-4 — definitions

This is the work. With Maria on a call, walk through `prompts/metric-definition.md` for each metric. Final state of `analytics-os/definitions/metrics.md`:

```markdown
## MQL

**Question:** How many contacts hit Northwind's qualification bar this week?
**Unit:** Count of contacts
**Qualifying criterion (SQL-like):**
```sql
WHERE lifecycle_stage = 'marketingqualifiedlead'
  AND first_mql_date BETWEEN :start AND :end
  AND email_domain NOT IN ('northwind.com', 'gmail.com', 'outlook.com')
```
**Time grain:** Per week (cohort by first_mql_date)
**Excludes:** Internal Northwind employees, personal email providers (B2B-only)
**Owner:** Maria Chen (CMO)
**Depends on / feeds:** Feeds SQL conversion, attribution, weekly digest
**Defined on:** 2026-05-24
```

Repeat for SQL, Opp, Closed-Won.

Funnel stages locked in `analytics-os/definitions/funnel.md`. Northwind uses standard HubSpot lifecycle.

For attribution, walk through `prompts/attribution-model-chooser.md`. Maria reveals: long sales cycles (90-day median), clear opener (organic search drives most first touches), clear closer (demo request). Recommend U-shaped. Document in `analytics-os/definitions/attribution.md` and log the choice.

### Day 5 — ship something

Maria's anchor question was "weekly digest" — so the first ship is a manual weekly digest. Use the sample touchpoints + their first real export.

```bash
# In Claude Code:
> read analytics-os/definitions/, then compute funnel conversion last 8 weeks from data/clean/contacts.csv

> using prompts/report-narrative.md, generate a narrative for that table
```

Edit the narrative for voice. Send via email. Maria responds within an hour: "*This is the kind of thing I've been wanting. Three small edits..."*

End of week 1, ship the kickoff brief at `analytics-os/reports/active/kickoff-week-1-summary.md`. Push the repo to a remote you and Northwind both have access to (their GitHub org, with you as a collaborator).

## Weeks 2-4: Build the rhythm

### Weekly cadence locks in

Each Monday:
1. **6am** — Northwind's scheduled HubSpot export runs, lands a CSV in their S3 bucket
2. **6:30am** — Your sync job pulls the CSV into `data/raw/`
3. **7am** — `generate.py` runs (Chapter 14), produces the digest, saves to `reports/active/`
4. **8am** — You review the digest (still in preview mode for the first 4 weeks)
5. **9am** — You send the approved digest to Maria

### Iteration on the digest

Week 2 you notice the narrative defaults to corporate-speak. Add bans to the prompt template (Chapter 13). Week 3 you realize cohort drift detection (Chapter 10) is showing a real drop — the digest now leads with it. Week 4, the digest format crystallizes; Maria forwards every one to the CEO unmodified.

### `log.md` accumulates

```markdown
## 2026-06-12 — Adjusted MQL exclusion list

**Change:** Added competitor domains (datadog.com, splunk.com, etc.) to MQL exclusion.
**Reasoning:** SDRs flagged that 3-4 MQLs/week were competitors evaluating product. Excluding cleans the volume metric.
**Affected:** definitions/metrics.md, weekly-digest output
**Approved by:** Maria Chen

## 2026-06-26 — Switched to U-shape attribution (formal change)

**Change:** Stopped using HubSpot's last-touch reports in any board-facing material. All attribution now from this workspace using U-shape.
**Reasoning:** Side-by-side comparison (Chapter 07 method) showed last-touch was crediting paid search with 60% of pipeline; U-shape gave 35% with organic + content sharing more. CMO and VP Sales aligned on the change in 2026-06-24 sync.
**Affected:** definitions/attribution.md, all reports going forward.
**Approved by:** Maria Chen (CMO), Dan Park (VP Sales)
```

## Weeks 5-8: Build the ABM scoring engine

Maria wants the account-heat surfacing now. Time for the `account-engagement-engine` starter (Phase 3 in this repo; conceptually Chapter 08).

### Define signal taxonomy

`analytics-os/signals/definitions.md`:

| Signal | Source | Weight | Half-life |
|---|---|---|---|
| Demo request | HubSpot form fill | 50 | 30 days |
| Pricing page visit | GA4 | 20 | 14 days |
| Comparison content | GA4 | 20 | 14 days |
| Customer story / use case | GA4 | 8 | 14 days |
| LinkedIn ad click | LinkedIn Ads | 5 | 14 days |
| Email click | HubSpot | 3 | 14 days |
| SDR meeting | HubSpot engagement | 25 | 30 days |

### Define tier-1 list

`analytics-os/accounts/tier-1.md` — 35 named accounts from Maria + the VP Sales:

```markdown
| Account | Domain | Industry | Employee Band | Added | Champion | Notes |
|---|---|---|---|---|---|---|
| Hooli | hooli.com | SaaS | 1000-5000 | 2026-06-30 | TBD | Strategic logo |
| Globex Industries | globex.io | Manufacturing | 5000+ | 2026-06-30 | Lisa @ Globex | Active conversation |
| ...
```

### Compute scores

Adapt Chapter 08's `compute_account_scores()` to read Northwind's actual data. Run weekly. Output: ranked CSV of all known accounts by score.

### Add to the digest

The Monday digest now includes a "Top 5 heating accounts" section. The narrative narrator (Chapter 13) reads the top-5 list from disk and weaves it into the prose.

## Weeks 9-12: Anomaly detection lands

Week 9, a LinkedIn campaign auto-pauses due to a billing-card update Northwind didn't see. MQL volume drops 22% Monday-to-Thursday. The Monday digest catches it — anomaly detection (Chapter 11) flags it before the analyst eyeballs the numbers.

```markdown
## 2026-08-12 — LinkedIn campaign auto-paused (silent breakage)

**Detection:** Paid-social MQL count dropped to 4 (baseline 18, z=-3.4) for 5 days.
**Investigation:** LinkedIn billing card needed update; campaigns paused.
**Resolution:** Northwind ops fixed billing same day. Campaigns restored.
**Time saved:** Without anomaly canary, would have been caught ~10 days later in the next digest review.
```

This is the moment the system pays for itself.

## Weeks 13-20: Stable operations

The rhythm is set:
- Monday digest auto-generated, eyeballed, sent
- Account scoring runs weekly, surfacing top-5 heating
- Anomaly canary runs nightly
- `log.md` gets 1-2 new entries per month (definition refinements, threshold tuning)

Maria's behavior shifts. Instead of pinging Slack at 4pm asking "what was MQL last week?", she has the digest in her inbox Monday morning. Instead of monthly attribution debates, the attribution model is documented and re-litigated only when something material changes.

## Weeks 21-26: Wind-down + handoff

### Week 21 — handoff prep

Schedule a transition call with Maria. Topics:
- Where everything lives in the repo
- How to read `definitions/`, `log.md`, `signals/definitions.md`
- How to run the weekly digest themselves (manually for now; automated for them later)
- What to monitor for drift

### Week 23 — knowledge transfer

Two-hour walkthrough with Maria + their senior data engineer:
- Tour of the workspace structure
- Live run of `generate.py`
- Walk through the past 6 months of `log.md` entries to show decision history
- Q&A

Their data engineer takes over the Monday cron job. The workspace lives on Northwind's GitHub.

### Week 26 — final week

Write the handoff brief at `analytics-os/reports/active/handoff-brief.md`:

```markdown
# Engagement Handoff — Northwind Telemetry × Maria Chen
## 6 months: 2026-05-22 to 2026-11-22

## What was built
- Full analytics-os workspace with 14 metric definitions, U-shape attribution, account-scoring engine, weekly digest pipeline
- 22 weekly digests shipped, 1 anomaly caught (LinkedIn billing — saved ~10 days)
- 35 tier-1 accounts tracked; sales hand-off threshold calibrated to 5 accounts/week

## Top decisions logged
- Switched from last-touch to U-shape attribution (2026-06-26) — ARR attribution shifted ~25 points across channels
- Excluded competitor domains from MQL count (2026-06-12)
- Tier-1 list refreshed twice; reasons logged

## What we're handing back
- This repository (forked to Northwind's GitHub)
- Documentation: README, CLAUDE.md, client-kickoff.md still applicable
- 6 months of log.md as the audit trail

## What we'd recommend next
- Q1 2027: evaluate intent provider (6sense / Bombora) — workspace is ready to ingest, Chapter 09 covers the integration
- If volume grows past 5M rows per CSV, evaluate moving to Snowflake + dbt — the definitions in this workspace translate cleanly
- Weekly digest cadence should hold; monthly board summary is a separate workflow worth building
```

Push the final commit. Hand the repo to the data engineer. End engagement.

## What changed for you

After 6 months running this for Northwind, you have:

- **A reusable kickoff playbook** that gets faster each time
- **Battle-tested signal weights and exclusion lists** that you adapt (not copy) per client
- **Prompt templates** (`narrate_with_validation`, `attribution-model-chooser`) tuned to your voice
- **Real numbers on what works** — anomaly false-positive rates, scoring calibration cycles, attribution model debate triggers

The next client engagement starts faster. By the third one, kickoff is 3 days instead of 5. By the fifth, you have intuition for which clients are good fits for this stack vs. which need a real BI tool.

## What's beyond this repo

The repo's design ceiling is roughly:
- ≤ 10M-row CSVs (DuckDB handles fine)
- ≤ 50 metric definitions
- ≤ 5 source systems
- Weekly-or-slower cadence

Past that, graduate to:
- **dbt + Snowflake/BigQuery** for transformations and storage
- **Hex/Mode** for analyst-facing workspaces
- **Looker/Tableau** for stakeholder self-service
- **Causal inference / MMM** when attribution stops being enough

The markdown definitions in `analytics-os/definitions/` translate cleanly to dbt model docs and a semantic layer. The workspace doesn't die — it becomes the *spec* for the next layer.

## What's next

You finished the chapters. Build something for a real client. Star the repo on the way out. Send a PR with what you learned.

---

> *"Most marketing analytics tools sell you a dashboard. This gives you a workspace. The dashboard is what stakeholders see. The workspace is what you hand back."*
