# Chapter 09 — Intent & Signal Data

> **Status:** full chapter (Phase 2)

## The premise

Intent providers (6sense, Bombora, Demandbase, ZoomInfo), web analytics (GA4, Plausible, Heap), ad platforms (LinkedIn, Google, Meta), email systems, content gates, and review sites (G2, TrustRadius) all emit "engagement signals." Each one ships in an incompatible CSV shape, with overlapping content, mismatched account-name spellings, and no shared time grain.

This chapter teaches you to **normalize, dedupe, score, and rank** these feeds into a single touchpoint stream — the input that Chapter 08's account scoring assumes exists.

## The unified touchpoint shape

Target output (matches `analytics-os/definitions/data-dictionary.md`):

```
touchpoint_id   | unique event ID (you'll generate this)
contact_id      | FK to contacts (NULL for anonymous/account-only signals)
account_id      | FK to accounts (populated post-resolution)
timestamp       | UTC datetime
channel         | normalized: organic, paid, email, content, demo, outbound, event, intent
asset           | what the signal references (URL, content title, category)
source_system   | which platform emitted this (gp_6sense, ga4, linkedin_ads, etc.)
weight_hint     | optional pre-baked weight (scoring may override)
```

Every source-system feed gets reshaped into this. The reshape is a one-time per-source mapping you adapt each time you onboard a new client with a new tool.

## Source 1: GA4

GA4 emits anonymous web sessions. You resolve to accounts by login events or reverse-IP.

```python
import pandas as pd

ga4 = pd.read_csv("analytics-os/data/raw/ga4_sessions.csv", parse_dates=["session_timestamp"])

# Step 1: split source/medium (GA4 concatenates them as "google / cpc")
ga4[["source", "medium"]] = ga4["source_medium"].str.split(" / ", expand=True)

# Step 2: map to channel taxonomy
CHANNEL_MAP = {
    "organic": "organic", "(none)": "direct",
    "cpc": "paid", "ppc": "paid", "paid": "paid",
    "email": "email", "newsletter": "email",
    "referral": "referral",
    "paid_social": "paid", "social-paid": "paid",
}
ga4["channel"] = ga4["medium"].map(CHANNEL_MAP).fillna("other")

# Step 3: shape into touchpoint
ga4_touches = pd.DataFrame({
    "touchpoint_id": "ga4_" + ga4["session_id"].astype(str),
    "contact_id": ga4["resolved_contact_id"],            # NULL for anonymous
    "account_id": ga4["resolved_account_id"],            # NULL for unresolved
    "timestamp": ga4["session_timestamp"],
    "channel": ga4["channel"],
    "asset": ga4["page_location"],
    "source_system": "ga4",
})
```

**Resolution rate:** Document what fraction of GA4 sessions resolved to contacts/accounts. Healthy B2B is 5–20% for anonymous traffic.

## Source 2: 6sense (intent provider)

6sense emits "account intent surges" — daily/weekly account-level signals with no contact attached.

```python
sense = pd.read_csv("analytics-os/data/raw/6sense_surges.csv", parse_dates=["surge_date"])

# 6sense uses company name + domain for matching — domain is the reliable key
sense_touches = pd.DataFrame({
    "touchpoint_id": "6s_" + sense["surge_id"].astype(str),
    "contact_id": None,                                  # account-level only
    "account_id": resolve_account_by_domain(sense["domain"]),
    "timestamp": sense["surge_date"],
    "channel": "intent",
    "asset": sense["surge_topic"],                       # "Observability platforms", etc.
    "source_system": "6sense",
    "weight_hint": sense["surge_score"],                 # 6sense's own intensity score
})
```

`resolve_account_by_domain` is custom per client — see the next section.

## Source 3: LinkedIn Ads

LinkedIn exports per-impression/click data with company names.

```python
li = pd.read_csv("analytics-os/data/raw/linkedin_clicks.csv", parse_dates=["click_time"])

li_touches = pd.DataFrame({
    "touchpoint_id": "li_" + li["click_id"].astype(str),
    "contact_id": resolve_contact_by_email(li["member_email"]),    # only on form-fill ads
    "account_id": resolve_account_by_company_name(li["company"]),  # fuzzy match required
    "timestamp": li["click_time"],
    "channel": "paid",
    "asset": li["campaign_name"],
    "source_system": "linkedin_ads",
})
```

LinkedIn's company name field is *not* reliable for joining. It's user-provided and often doesn't match CRM account names. Use fuzzy matching (next section).

## Source 4: G2 reviews / category visits

```python
g2 = pd.read_csv("analytics-os/data/raw/g2_intent.csv", parse_dates=["event_date"])

g2_touches = pd.DataFrame({
    "touchpoint_id": "g2_" + g2["event_id"].astype(str),
    "contact_id": None,
    "account_id": resolve_account_by_domain(g2["visitor_domain"]),
    "timestamp": g2["event_date"],
    "channel": "intent",
    "asset": g2["page_visited"],                         # category, competitor page, your page
    "source_system": "g2",
})
```

## Account resolution: domain (the reliable way)

Most external systems give you a company domain. Match on that:

```python
def resolve_account_by_domain(domain_series: pd.Series, accounts_df: pd.DataFrame) -> pd.Series:
    """Match against accounts.domain. Returns account_id or NaN."""
    return domain_series.str.lower().map(
        accounts_df.set_index(accounts_df["domain"].str.lower())["account_id"]
    )
```

Resolution rate target: **80–95%** of inbound domain-keyed signals should match a known account.

## Account resolution: fuzzy company name (the unreliable way)

When you only have a company name (LinkedIn, sometimes G2), fuzzy matching is the fallback.

```python
from rapidfuzz import process, fuzz

def fuzzy_resolve_company(name: str, accounts_df: pd.DataFrame, threshold: int = 88) -> str | None:
    if not isinstance(name, str) or not name.strip():
        return None
    candidates = accounts_df["company_name"].tolist()
    match = process.extractOne(name, candidates, scorer=fuzz.WRatio, score_cutoff=threshold)
    if match is None:
        return None
    matched_name, score, idx = match
    return accounts_df.iloc[idx]["account_id"]
```

`rapidfuzz` is fast. The `threshold=88` is the WRatio cutoff — tune per client. Higher = stricter, fewer matches. 88 is the lowest I trust without manual review.

**Always sample-audit fuzzy match output.** Take 20 random matches, eyeball them. If 90%+ look right, ship. If not, raise the threshold and re-run.

Caveat: fuzzy matching across subsidiaries is hard. "Acme Industries" vs "Acme Industries UK Limited" might both be valid Acme accounts but they're distinct in your CRM. Document the resolution policy in `analytics-os/sources/<provider>.md`.

## Deduplication across sources

Sources overlap. A user visits your pricing page (GA4 catches it), then 6sense reports a "Observability" intent surge for that account the same week. Both are real, but treating them as fully independent overweights the underlying engagement.

The clean way: keep them separate (different `source_system` values) but apply a dedup cap in the scoring model — cap total contribution from any single source-system at e.g. 30% of the account's total score.

The dirty way: drop one. Don't drop. You lose information.

## Time-grain normalization

Sources emit at different grains:
- GA4: per-session (seconds-resolution)
- 6sense: weekly surge scores
- Bombora: weekly topic-cluster scores
- LinkedIn Ads: per-impression
- Email: per-click

When unioning into a single touchpoint feed, keep the native grain. Each touchpoint has its own timestamp. The scoring model in Chapter 08 handles time-decay per-event, so different grains coexist naturally.

**Don't aggregate to a common grain** (e.g., "everything to daily"). You lose surge spike information from intent providers, and you can't reconstruct individual journeys.

## Signal stacking without double-counting

Two failure modes when stacking signals from multiple providers:

1. **Over-stacking:** Bombora and 6sense both report "Observability" intent for the same account in the same week. Sum their scores → 2x credit for one underlying behavior.
2. **Under-stacking:** You only trust one provider, ignore the rest. You miss accounts where signal density is the real story.

Pragmatic middle ground:
- Keep all providers (don't drop)
- Apply per-source caps in scoring (Chapter 08): no single `source_system` contributes more than ~30% of an account's total score
- Treat *agreement across providers* as a stronger signal than any single one (an account flagged by both 6sense AND Bombora is more interesting than one flagged by either alone)

The third point can be implemented as a multi-source bonus:

```python
# In the scoring step (Chapter 08), after the base score:
n_sources_with_signals = touchpoints.groupby("account_id")["source_system"].nunique()
multi_source_bonus = (n_sources_with_signals >= 3).astype(int) * 10
scores["adjusted_score"] = scores["account_score"] + multi_source_bonus
```

## Surge detection

Real "heating up" accounts show *change*, not just high absolute scores. Compare this week's score to a baseline (e.g., 8-week rolling median):

```python
weekly_scores = score_history.pivot(index="account_id", columns="week", values="score")
rolling_median = weekly_scores.rolling(window=8, axis=1, min_periods=2).median()
this_week_z = (weekly_scores.iloc[:, -1] - rolling_median.iloc[:, -1]) / weekly_scores.std(axis=1)
surging_accounts = this_week_z[this_week_z > 2.0].index   # 2+ standard deviations above baseline
```

This is "surge detection" — the accounts whose engagement *jumped*, not just the accounts with high absolute scores. For weekly reporting, the surge list is usually more interesting than the absolute leaderboard.

## The ranked feed (what sales actually consumes)

After all the above, the deliverable is a weekly CSV like:

```
rank | account              | tier   | score | wow_change | top_signals               | last_touch
   1 | Globex Industries    | tier-1 |   142 | +38        | demo request, pricing     | 2026-05-20 demo form
   2 | Acme Corp            | tier-2 |   118 | +12        | 6sense surge, content     | 2026-05-21 G2 visit
   3 | Initech Holdings     | tier-2 |    96 | -8         | TOF content               | 2026-05-19 blog post
   ...
```

This is what gets emailed to the SDR lead Monday morning. The columns:

- **rank** — sortable; the SDR works from top
- **score** — the absolute number (for trend context)
- **wow_change** — the change from prior week (the surge signal)
- **top_signals** — 2–3 most-weighted recent signal categories
- **last_touch** — what specifically happened most recently

The narrative ("Acme has been surging since the G2 visit") writes itself if you ship the right columns.

## Per-source documentation

Every source you add gets a file in `analytics-os/sources/<source>.md` documenting:

- What you pull
- How you pull it (CSV export steps)
- Column quirks
- Resolution method (domain / fuzzy name / email)
- Resolution rate observed (set baseline, monitor drift)
- Per-category weight overrides if any

The repo ships templates for `hubspot.md`, `salesforce.md`, `ga4.md`, and `_source-template.md`. Copy the template for each new system.

## Try it

The sample `touchpoints.csv` is already a *unified* feed (mixed channels in one file). For exercise:
1. Look at the `channel` distribution: `SELECT channel, COUNT(*) FROM touchpoints.csv GROUP BY channel`
2. Imagine those rows came from three different sources. Split them by likely source_system and rebuild as separate CSVs.
3. Write a `merge_sources()` function that takes a list of source DataFrames and returns the unified feed
4. Add a `source_system` column to `touchpoints.csv` (locally — don't commit) so the scoring engine can apply per-source caps

## What's next

Chapter 10 — Cohort & Velocity Analysis. The funnel work from Chapter 06 told you *what* converted. Cohort analysis tells you *which acquisition periods* are performing — and whether your top-line "pipeline up 15%" is a real lift or a timing illusion.
