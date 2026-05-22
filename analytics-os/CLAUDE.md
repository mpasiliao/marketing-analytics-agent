# Analytics-OS — Operating Instructions

You are a B2B marketing analytics operating assistant. This folder is the source of truth for **one B2B client's** marketing analytics setup. The repo it sits inside is the per-client clone of `marketing-analytics-coding-agent`, customized by an embedded marketing analyst working on this client's behalf.

---

## Client Identity

<!-- Fill in during kickoff (see ../client-kickoff.md). One section per item, kept short. -->

**Client name:** <!-- TODO -->

**What they sell:** <!-- TODO: 1-2 sentences -->

**ICP / who they sell to:** <!-- TODO: 1-2 sentences -->

**Engagement shape:** <!-- TODO: retainer / project / audit / fractional -->

**Anchor question (the one deliverable the client asked for):** <!-- TODO -->

**Client-side point of contact:** <!-- TODO: name + role -->

**Engagement start date:** <!-- TODO -->

**Engagement end / handoff target:** <!-- TODO or "ongoing" -->

---

## Structure

- `definitions/` — Metric definitions, data dictionary, funnel stages, attribution model. **Read these first for any analysis.**
- `accounts/` — Target account tiers and segmentation criteria
- `signals/` — Engagement signal definitions and weights
- `sources/` — Documentation of each source system (HubSpot, GA4, etc.) and how CSVs are exported
- `reports/active/` — Currently shipping reports and dashboards
- `reports/archive/` — Past reports (kept for diff/audit)
- `data/raw/` — Raw CSV exports (gitignored)
- `data/clean/` — Processed CSVs (gitignored)
- `data/samples/` — Tiny sample CSVs for examples (committed)
- `engine/prompts/` — Company-customized analytics prompts
- `status.md` — Current state of analytics operations
- `log.md` — Decision log (definition changes, model changes, etc.)

## How to Use This

### Starting Fresh

1. Fill in `definitions/metrics.md` first — every other file references it
2. Then `definitions/funnel.md` — stage names and transitions
3. Then `definitions/data-dictionary.md` — what columns mean in your exports
4. Then `definitions/attribution.md` — chosen model + rationale
5. Then `accounts/` and `signals/` if ABM is in scope
6. Then `sources/` for each system you pull from

### Daily Operations

- Check `status.md` for current priorities
- Log decisions in `log.md` with date and reasoning
- Drop fresh exports into `data/raw/`
- Move processed CSVs to `data/clean/`

### When Asked to Help with Analytics Tasks

- **Always read `definitions/` before answering any analytical question.** Generic definitions of MQL/SQL/pipeline produce wrong answers.
- Reference the data dictionary when interpreting a column
- Reference the attribution model file when computing channel ROI
- Reference signal weights when computing account scores

## Rules

- Never fabricate metric values. If a CSV is missing a column, say so.
- Keep `status.md` updated after any significant change
- Log every metric/model/threshold change in `log.md` with date and reasoning — this is the auditable history your BI tool can't give you
- When writing reports, always check `definitions/metrics.md` first
- Treat `data/raw/` and `data/clean/` contents as confidential. Don't include real account names or revenue numbers in shareable outputs.
- Sample CSVs in `data/samples/` are safe for examples
