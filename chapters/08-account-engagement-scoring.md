# Chapter 08 — Account Engagement Scoring

> **Status:** full chapter (Phase 2)

## The premise

Vendors charge $80k–$200k/year for an "account engagement score." Under the hood it's a weighted sum of signals with time decay, rolled up from contacts to accounts. This chapter teaches you to build one that *you understand*, that you can tune to your client's buyer journey, and that you can defend in front of their sales team.

By the end you'll have a working scoring function you can run weekly against your client's touchpoint data.

## What the score is for

Account engagement scoring answers one question: **which accounts should a sales rep call this week?**

It's not a forecast. It's not "this account will close." It's a *priority signal* — a ranking that gets the SDR's attention where the heat is.

The score has three jobs:
1. **Rank accounts** so the top of the list is what sales works
2. **Surface change** — accounts whose score jumped this week deserve a look
3. **Flag thresholds** — when an account crosses a defined threshold, fire a hand-to-sales notification

A good score does all three. A bad score gets ignored after week two because sales doesn't trust it.

## The recipe

```
account_score(account) =
  sum_over_signals(
    signal_weight × time_decay(days_since) × signal_count
  ),
  rolled up across all contacts at the account
  with optional per-contact cap and tier-based multiplier
```

Four pieces:
1. **Signal categories** — what kinds of events count
2. **Weights** — how much each category contributes
3. **Time decay** — how fast old signals fade
4. **Roll-up rule** — how contact scores combine into account score

Each piece is configurable. Each piece is documented in `analytics-os/signals/definitions.md`. Each weight change goes in `analytics-os/log.md`.

## Step 1: Signal categories

Group raw events into 5–10 semantic categories. Too few = lossy. Too many = unstable weights.

A reasonable starting taxonomy:

| Category | What's in it | Why it's its own category |
|---|---|---|
| **Demo request** | Demo form fills | Highest-intent single signal |
| **High-intent content** | Pricing page, comparison content, product docs | Late-stage research |
| **Mid-intent content** | Use-case content, customer stories | Mid-funnel education |
| **Top-of-funnel content** | Blog posts, awareness content | Early signal, noisy |
| **Email engagement** | Link clicks (not opens — see anti-patterns) | Sustained interest |
| **Third-party intent** | 6sense/Bombora/G2 surges | Off-site signal |
| **Sales touches** | Meetings booked, replies, completed calls | Bidirectional signal |

The starter signals file (`analytics-os/signals/definitions.md`) ships with this taxonomy as a template. Adjust per client based on which sources they actually have.

## Step 2: Starting weights

Don't optimize. Start with prior beliefs, then calibrate against closed-won.

A defensible starting weight set:

```python
WEIGHTS = {
    "demo_request":           50,
    "high_intent_content":    20,
    "mid_intent_content":      8,
    "tof_content":             2,
    "email_engagement":        3,
    "third_party_intent":     15,
    "sales_touch":            25,
}
```

Why these numbers and not others? Because they reflect the order-of-magnitude relative importance an experienced sales rep would assign. A demo request is roughly 25× more meaningful than a blog post. That's the intuition; the numbers encode it.

**Don't try to be precise.** A score of 50 vs 52 doesn't matter. Order-of-magnitude differences do.

## Step 3: Time decay

A demo request from yesterday matters more than a demo request from 60 days ago. Exponential decay:

```
weight_today = base_weight × 0.5 ^ (days_since / half_life)
```

Reasonable half-lives:

| Signal category | Half-life (days) |
|---|---|
| Demo request | 30 |
| High-intent content | 14 |
| Mid-intent content | 14 |
| TOF content | 7 |
| Email engagement | 14 |
| Third-party intent | 14 |
| Sales touch | 30 |

Tune to the sales cycle: half-lives should be roughly *half the median cycle*. Long cycle → longer half-life.

**Cap at 90 days.** Anything older than 90 days drops to zero regardless of half-life. Sanity guard against very old engagement noise.

## Step 4: Roll-up

Contact scores → account score. The naive sum has a failure mode: one super-active champion dominates the account score. A 60% cap fixes it:

```python
def account_score(contact_scores):
    total = sum(contact_scores)
    max_allowed_per_contact = 0.6 * total
    capped = [min(s, max_allowed_per_contact) for s in contact_scores]
    return sum(capped)
```

The exact cap (60%) is a tuning knob. Higher = more champion influence. Lower = more "broad engagement required."

## A full implementation

```python
import pandas as pd
from datetime import datetime, timezone

WEIGHTS = {
    "demo_request": 50, "high_intent_content": 20, "mid_intent_content": 8,
    "tof_content": 2, "email_engagement": 3, "third_party_intent": 15,
    "sales_touch": 25,
}
HALF_LIVES = {
    "demo_request": 30, "high_intent_content": 14, "mid_intent_content": 14,
    "tof_content": 7, "email_engagement": 14, "third_party_intent": 14,
    "sales_touch": 30,
}
MAX_AGE_DAYS = 90
CONTACT_CAP_PCT = 0.6


def channel_to_category(channel: str, asset: str) -> str:
    """Map a touchpoint's channel + asset into a signal category."""
    if channel == "demo":
        return "demo_request"
    if channel in ("paid", "organic") and asset and ("pricing" in asset or "comparison" in asset):
        return "high_intent_content"
    if channel in ("content", "organic", "paid"):
        return "mid_intent_content"
    if channel == "email":
        return "email_engagement"
    if channel == "outbound":
        return "sales_touch"
    return "tof_content"


def compute_account_scores(touchpoints_path: str, as_of: datetime | None = None) -> pd.DataFrame:
    as_of = as_of or datetime.now(timezone.utc)
    df = pd.read_csv(touchpoints_path, parse_dates=["timestamp"])
    df = df[df["account_id"].notna()].copy()

    df["days_since"] = (as_of - df["timestamp"]).dt.total_seconds() / 86400
    df = df[df["days_since"] <= MAX_AGE_DAYS]

    df["category"] = df.apply(lambda r: channel_to_category(r["channel"], r.get("asset", "")), axis=1)
    df["base_weight"] = df["category"].map(WEIGHTS).fillna(0)
    df["half_life"] = df["category"].map(HALF_LIVES).fillna(14)
    df["weight_today"] = df["base_weight"] * (0.5 ** (df["days_since"] / df["half_life"]))

    # contact-level score
    contact_scores = (
        df.groupby(["account_id", "contact_id"])["weight_today"]
          .sum()
          .reset_index(name="contact_score")
    )

    # apply per-contact cap then sum to account
    def cap_and_sum(group: pd.DataFrame) -> float:
        scores = group["contact_score"].values
        total = scores.sum()
        if total == 0:
            return 0.0
        cap = CONTACT_CAP_PCT * total
        return sum(min(s, cap) for s in scores)

    account_scores = (
        contact_scores.groupby("account_id")
                      .apply(cap_and_sum)
                      .reset_index(name="account_score")
    )

    return account_scores.sort_values("account_score", ascending=False)


if __name__ == "__main__":
    scores = compute_account_scores("analytics-os/data/samples/touchpoints.csv")
    print(scores)
```

Save as `analytics-os/engine/score.py` (or, in Phase 3, inside `starters/account-engagement-engine/`).

## Tier-based adjustment

Tier-1 strategic accounts often deserve a slight bias to surface them in rankings — even with similar raw scores, you want sales hand-off on a tier-1 to happen before an untiered. After the cap-and-sum step, multiply by a tier factor:

```python
TIER_MULTIPLIERS = {"tier-1": 1.0, "tier-2": 0.9, "untiered": 0.8}

scores = scores.merge(
    pd.read_csv("analytics-os/data/samples/accounts.csv")[["account_id", "tier"]],
    on="account_id", how="left"
)
scores["tier_factor"] = scores["tier"].map(TIER_MULTIPLIERS).fillna(0.7)
scores["adjusted_score"] = scores["account_score"] * scores["tier_factor"]
```

Some teams skip this — tier is already a separate filter, so applying it again to the score double-counts. Discuss with the client; document the choice.

## Calibration: how to set the threshold

The hand-to-sales threshold should match SDR capacity. Math:

- 1 SDR can meaningfully follow up on ~5 accounts per week
- 3 SDRs = 15 accounts/week = ~60 accounts/month

Set the threshold so that ~60 distinct accounts cross it per month. Compute historically:

```python
# How many accounts crossed a given threshold over the last 90 days?
duckdb.sql("""
    -- Pseudo: this would aggregate from a saved score history table
""")
```

After 4–6 weeks of running, look at:
- **False positive rate:** flagged accounts that SDR disqualified within a week. > 25% → threshold too low.
- **False negative rate:** accounts that became closed-won opps without ever crossing threshold. > 15% → threshold too high or signals missing.

Tune slowly. One change per month, max. Log every threshold change in `log.md`.

## Anti-patterns

### Including email opens

Apple Mail Privacy Protection inflates email opens by ~80%. Image-proxy prefetching does similar damage on other clients. **Email opens are noise.** Use clicks instead.

### Overweighting third-party intent

Intent providers oversell. A "surge" signal often means "this account viewed two relevant articles on the internet" — not "this account is buying." Cap third-party intent at ~25% of total category weights to keep them honest.

### Treating the score as a forecast

"Account engagement score = 78" is not "this account has a 78% chance to close." It's a ranking value. Don't promise forecast accuracy from it.

### Re-tuning weekly

Every weight change creates instability. Pick a starting set, run for 4–6 weeks, then make ONE change at a time. Document each in `log.md` with the reason.

### Sharing scores across clients

Each client's scoring model is theirs. Don't copy weights from Acme to Northwind without re-calibration — buyer behavior differs by category, deal size, and product type.

## Try it

1. Run `compute_account_scores("analytics-os/data/samples/touchpoints.csv")` and inspect the output
2. Modify a weight (e.g., set `demo_request` to 100) and re-run. See the ranking shift.
3. Add a fictional touchpoint to `touchpoints.csv` (or copy + modify locally) representing a demo request on a tier-2 account. Re-run. Watch that account jump.
4. Compute the score as of 30 days ago by passing `as_of=datetime(2026, 4, 22, tzinfo=timezone.utc)` — observe how time decay changes the ranking
5. Use `prompts/account-scoring-design.md` to draft a calibration plan for a hypothetical client

## What's next

Chapter 09 — Intent & Signal Data. The scoring model above assumes you have clean touchpoint data. Reality: intent providers, web analytics, ad platforms, and email systems all emit incompatible event streams. Next chapter teaches you to normalize them into the unified touchpoint feed this chapter assumes.
