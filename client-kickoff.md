# Client Kickoff Checklist

> Week-one workflow for an embedded marketing analyst starting with a new B2B client. Work through this in order. Most analysts finish a thorough kickoff in 3–5 working days.

The conversational version of this lives in `CLAUDE.md`. This file is the checklist you can print, share with the client, or hand back at the end of the engagement.

---

## Pre-kickoff (before day 1)

- [ ] Clone this repo to `~/clients/<client-slug>/`
- [ ] Detach git history (`rm -rf .git && git init -b main`)
- [ ] Make the first commit ("initial scaffold from marketing-analytics-coding-agent template")
- [ ] Confirm Claude Code is running in the client repo

---

## Day 1 — Client Identity & Engagement Shape

- [ ] Write 1-2 sentences on the client in the *Client Identity* section of `analytics-os/CLAUDE.md` (who they are, what they sell, who they sell to)
- [ ] Document the engagement shape (retainer / project / fractional / audit) and end date if known
- [ ] Capture the **anchor question** — the one deliverable the client has actually asked for. Put it in `analytics-os/status.md` under "Current priorities"
- [ ] Identify the client-side point of contact (name, role, decision authority)

---

## Day 2 — Stack Discovery

- [ ] List every source system in the client's stack (CRM, MA, web analytics, ad platforms, intent, review sites)
- [ ] For each system, create a `sources/<system>.md` file based on `analytics-os/sources/_source-template.md`
- [ ] Verify CSV export access for each system. Flag any that require API/connector workarounds.
- [ ] Pull one fresh export from the primary CRM and drop in `analytics-os/data/raw/` to confirm format
- [ ] Document the client's current reporting cadence + audience in `analytics-os/status.md`

---

## Days 3–4 — Definitions (the hard part)

This is usually where the kickoff slows down. Definitions are political. Push through them anyway — they're the deliverable that compounds.

### Funnel

- [ ] Use `prompts/metric-definition.md` (and ask the client) to lock down funnel stage names
- [ ] Document transition criteria for each stage in `analytics-os/definitions/funnel.md`
- [ ] Confirm who owns each transition (marketing → SDR → AE)
- [ ] Cross-reference against the CRM's actual stage values — they often differ from what people say in meetings

### Metrics

- [ ] Walk through `prompts/metric-definition.md` for at least: **MQL, SQL, Pipeline, Closed-Won**
- [ ] Capture each definition in `analytics-os/definitions/metrics.md` with the SQL-like criterion
- [ ] List explicit exclusions (test domains, competitors, internal employees)
- [ ] Identify the owner of each metric definition on the client side
- [ ] Log every definition you've captured in `analytics-os/log.md`

### Attribution

- [ ] Find out what attribution model the client currently uses
- [ ] Use `prompts/attribution-model-chooser.md` to either confirm or propose a change
- [ ] Document the chosen model + rationale in `analytics-os/definitions/attribution.md`
- [ ] Log the choice (and any change-from-prior-model) in `analytics-os/log.md`

### Data dictionary

- [ ] Open the CRM export you pulled on day 2
- [ ] Fill out `analytics-os/definitions/data-dictionary.md` with the columns you'll actually use
- [ ] Document any column quirks (mixed-case emails, picklist values, null encoding)

---

## Day 4 (if ABM is in scope)

- [ ] List the client's named tier-1 accounts in `analytics-os/accounts/tier-1.md`
- [ ] Document tier-2 generation method in `analytics-os/accounts/tier-2.md`
- [ ] Write tiering criteria in `analytics-os/accounts/segmentation.md`
- [ ] Use `prompts/account-scoring-design.md` to draft starting signal weights in `analytics-os/signals/definitions.md`

---

## Day 5 — Ship Something

By end of week 1, **ship one visible deliverable** so the client sees value before the kickoff fully finishes.

Pick based on their anchor question (see `CLAUDE.md` Step 4 table):

- [ ] Pipeline waterfall — Chapter 04 + 06 → static markdown report or screenshot
- [ ] Attribution comparison — Chapter 07 → side-by-side table
- [ ] Account engagement v1 — Chapter 08 → ranked CSV of top 20 accounts
- [ ] Weekly digest v1 — Chapter 13 → one-page narrative for the most recent week

Save the deliverable to `analytics-os/reports/active/` with a dated filename.

---

## End of week 1 — Handoff brief

Create `analytics-os/reports/active/kickoff-week-1-summary.md`:

- What's been documented (definitions, sources, accounts)
- What was shipped (the first deliverable)
- What's still open (definitions not nailed, sources without access, decisions pending)
- The proposed week-2 plan

Share this with the client point of contact. It's the proof that the engagement is structured, not just exploratory.

---

## Ongoing weekly cadence (after kickoff)

| Day | Activity |
|---|---|
| Monday | Pull weekly CSV exports → `data/raw/` → run cleaning → run digest |
| Tuesday | Ship the weekly digest. Update `status.md`. |
| Wed-Thu | Ad-hoc client requests, deeper analyses, dashboard work |
| Friday | Review `log.md` for the week. Commit. Push to client-owned remote if applicable. |

---

## Engagement end / handoff

When the engagement wraps:

- [ ] `log.md` is up to date with every definition decision
- [ ] `status.md` reflects current state, not three months ago
- [ ] Hand over the repo (push to client-controlled remote, or zip + deliver)
- [ ] Walk the client through `analytics-os/CLAUDE.md` so they can continue with another analyst
- [ ] Confirm raw exports in `data/raw/` are gitignored — don't leak the client's data in your delivery

This is the artifact the client owns when you leave. Make it good.
