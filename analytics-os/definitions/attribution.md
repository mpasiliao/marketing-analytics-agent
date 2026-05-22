# Attribution Model

> **Purpose:** record the company's current attribution model choice and the reasoning. This is the file the agent reads when computing channel ROI or any "what drove this deal?" question.

Use `prompts/attribution-model-chooser.md` to revisit this decision.

---

## Chosen model

**Current model:** <!-- TODO: e.g. U-shaped (40/40/20) -->

**Date chosen:** <!-- TODO: YYYY-MM-DD -->

**Rationale:**
- <!-- TODO: why this model fits our motion -->
- <!-- TODO: why we rejected the alternative we considered -->
- <!-- TODO: who agreed (e.g. CMO + VP Sales aligned on YYYY-MM-DD) -->

**When to revisit:** <!-- TODO: e.g. "Q4 board prep" or "if we add outbound motion" -->

---

## Definitions used by the model

- **Opener touch:** First touchpoint in a deal's journey before opp creation
- **Closer touch:** Last touchpoint before opp creation
- **Middle touches:** Everything between opener and closer
- **Post-opp touches:** Excluded from attribution (these are sales touches, not marketing)

---

## Multi-touch handling

| Model | Opener weight | Middle weight | Closer weight |
|---|---|---|---|
| First-touch | 100% | 0% | 0% |
| Last-touch | 0% | 0% | 100% |
| Linear | 1/n per touch | 1/n per touch | 1/n per touch |
| U-shaped (default) | 40% | 20% / n | 40% |
| W-shaped (with opp touch) | 30% | 10% / n | 30% (+ 30% opp-creation touch) |
| Time-decay | exp half-life | exp half-life | exp half-life |

If you choose U or W, document the n-weighting rule for middle touches and stick with it.

---

## What's *excluded* from attribution

- Internal touches (employees visiting the site)
- Direct visits with no UTM and a known account
- Refunds, demos that didn't qualify, sales touches
- <!-- TODO: anything else specific to your motion -->

---

## Output dimensions

The attribution model attributes credit to:

- **Channel** (organic, paid, email, content, event, outbound)
- **Source** (specific source within channel — e.g. "google-cpc" within paid)
- **Campaign** (specific campaign name)
- **Asset** (specific content piece or ad creative)

Default reporting grain: **channel**. Drill-downs available to source/campaign/asset.

---

## Audit history

Log every change to the model in `analytics-os/log.md`, including:
- Date of change
- Previous model
- New model
- Reasoning
- Who approved
