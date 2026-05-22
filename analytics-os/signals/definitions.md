# Signal Definitions

> **Purpose:** define every engagement signal, its weight in the account score, and its time-decay. The `account-engagement-engine/` starter reads this file directly.
>
> Use `prompts/account-scoring-design.md` for guided design.

---

## Signal categories

| Category | Examples | Base weight | Decay (half-life days) |
|---|---|---|---|
| **Demo request** | Demo form filled | <!-- TODO: e.g. 50 --> | <!-- TODO: e.g. 30 --> |
| **High-intent content** | Pricing page visit, comparison content, product docs | <!-- TODO: e.g. 20 --> | <!-- TODO: e.g. 14 --> |
| **Mid-intent content** | Use-case content, customer stories, blog posts | <!-- TODO: e.g. 8 --> | <!-- TODO: e.g. 14 --> |
| **Top-of-funnel content** | Awareness-stage content, social referrals | <!-- TODO: e.g. 2 --> | <!-- TODO: e.g. 7 --> |
| **Email engagement** | Click on nurture email (not opens) | <!-- TODO: e.g. 3 --> | <!-- TODO: e.g. 14 --> |
| **Third-party intent** | 6sense / Bombora / G2 surge | <!-- TODO: e.g. 15 --> | <!-- TODO: e.g. 14 --> |
| **Sales touch** | SDR call, email reply, meeting set | <!-- TODO: e.g. 25 --> | <!-- TODO: e.g. 30 --> |

> These are starting weights. **Calibrate them against closed-won data** after running the system for 4-6 weeks. Use `prompts/account-scoring-design.md`.

---

## What we explicitly *don't* count

- **Email opens** (too noisy — image proxies, Apple MPP)
- **Internal employee traffic** (excluded via IP/email domain match)
- **Robot/bot traffic** (excluded via user-agent and behavior filters)
- **Repeat views of the same asset within a session** (counted once per session)

---

## Time-decay function

Exponential decay: `weight_today = base_weight * 0.5 ^ (days_since_event / half_life_days)`

Signals older than 90 days drop to zero regardless of half-life (sanity cap).

---

## Roll-up rule (contact → account)

**Default:** Sum of contact signal scores within an account, with these adjustments:
- Multiple contacts at the same account: sum, but cap any single contact's contribution at <!-- TODO: e.g. 60% --> of the account total (prevents one champion from dominating the score)
- Tier-1 accounts: multiply by <!-- TODO: e.g. 1.0 --> (no adjustment — tier already filtered)
- Tier-2 accounts: multiply by <!-- TODO: e.g. 0.85 --> (slight discount to bias surface to strategic accounts)

---

## Hand-to-sales threshold

**Current threshold:** <!-- TODO: e.g. account engagement score ≥ 75 -->

**Reasoning:** <!-- TODO: e.g. "Calibrated to ~5 accounts/week to match SDR capacity" -->

**Last calibrated:** <!-- TODO: YYYY-MM-DD -->

**False positive rate (last 30 days):** <!-- TODO: e.g. "12% of flagged accounts disqualified by SDR" -->

---

## Calibration history

| Date | Change | Reasoning |
|---|---|---|
| <!-- TODO --> | Initial weights | Starter values from `signals/definitions.md` template |
| | | |
