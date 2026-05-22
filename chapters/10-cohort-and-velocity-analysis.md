# Chapter 10 — Cohort & Velocity Analysis for B2B

> **Status:** full chapter (Phase 2)

## The premise

Top-line numbers lie. "Pipeline is up 15% this quarter" can mean three different things:
- The Q3 acquisition cohort is genuinely outperforming
- Q2 leads are converting faster than expected (and you're pulling forward Q3 outcomes)
- A single big-deal anomaly is dominating the average

Cohort analysis separates these. It's the technique that turns "the funnel feels off" into "the Aug-cohort MQL→SQL rate dropped 8 points, but the deal-size average is up because two enterprise deals closed in Sep — so net pipeline is flat per-deal but trending down per-cohort."

By the end of this chapter you'll be able to build cohort tables, read velocity shifts, and detect drift early.

## The cohort table pattern

A cohort table is a 2D grid:

- **Rows:** the cohort key (e.g., MQL acquisition month)
- **Columns:** "months since" — time elapsed from cohort entry
- **Cells:** the metric value (count, %, ARR)

Example: MQL→SQL conversion by cohort month:

```
MQL Month  | M0  | M1  | M2  | M3  | M4  | M5  | M6
-----------+-----+-----+-----+-----+-----+-----+----
2025-09    |  0% | 15% | 22% | 25% | 25% | 26% | 26%
2025-10    |  0% | 12% | 18% | 22% | 23% | 23% | 24%
2025-11    |  0% | 18% | 24% | 27% | 28% | 28% |
2025-12    |  0% |  8% | 14% | 18% |     |     |
2026-01    |  0% | 14% | 19% |     |     |     |
2026-02    |  0% | 11% |     |     |     |     |
2026-03    |  0% |     |     |     |     |     |
```

Reading it:
- **Each row is a cohort's lifetime.** Read left-to-right to see how this cohort matured.
- **Each column is a "time-since" snapshot.** Read top-to-bottom to compare cohorts at the same age.
- **The diagonal is "as-of-today" reporting.** All recent cohorts hit "now" on the diagonal.

The Dec-2025 cohort dropped (M1=8% vs ~14% baseline). That's the early signal. By Jan it's "only" 14% at M2 — would have been ~22% in healthier cohorts. Diagnostic question: what changed in December acquisition?

## Building a cohort table

```python
import duckdb

duckdb.sql("""
    WITH first_mql AS (
        SELECT entity_id, MIN(changed_at) AS mql_at
        FROM 'analytics-os/data/samples/stage_history.csv'
        WHERE to_stage = 'marketingqualifiedlead'
        GROUP BY entity_id
    ),
    first_sql AS (
        SELECT entity_id, MIN(changed_at) AS sql_at
        FROM 'analytics-os/data/samples/stage_history.csv'
        WHERE to_stage = 'salesqualifiedlead'
        GROUP BY entity_id
    ),
    pairs AS (
        SELECT
            DATE_TRUNC('month', m.mql_at) AS cohort_month,
            DATE_DIFF('month', m.mql_at, s.sql_at) AS months_to_sql
        FROM first_mql m
        LEFT JOIN first_sql s USING (entity_id)
    ),
    cohort_sizes AS (
        SELECT cohort_month, COUNT(*) AS mql_count
        FROM pairs GROUP BY cohort_month
    ),
    converted_at AS (
        SELECT cohort_month, months_to_sql, COUNT(*) AS converted
        FROM pairs WHERE months_to_sql IS NOT NULL AND months_to_sql <= 6
        GROUP BY cohort_month, months_to_sql
    )
    SELECT
        c.cohort_month,
        c.mql_count,
        SUM(CASE WHEN v.months_to_sql <= 0 THEN v.converted ELSE 0 END) AS m0,
        SUM(CASE WHEN v.months_to_sql <= 1 THEN v.converted ELSE 0 END) AS m1,
        SUM(CASE WHEN v.months_to_sql <= 2 THEN v.converted ELSE 0 END) AS m2,
        SUM(CASE WHEN v.months_to_sql <= 3 THEN v.converted ELSE 0 END) AS m3
    FROM cohort_sizes c
    LEFT JOIN converted_at v USING (cohort_month)
    GROUP BY c.cohort_month, c.mql_count
    ORDER BY c.cohort_month
""").df()
```

The pattern is cumulative — `m3` = converted by month 3 *inclusive*, not "in month 3 alone." Cumulative is easier to read (the row is non-decreasing).

Then convert counts to percentages by dividing each `m*` column by `mql_count`.

## Heat-map visualization

Streamlit + a simple heat-map renders this clearly:

```python
import streamlit as st
import pandas as pd

cohort_df = ...  # the result from the query above, as percentages
st.dataframe(cohort_df.style.background_gradient(cmap="Blues", axis=None))
```

For board-readable reports, prefer the *table* (with conditional cell coloring) over a chart. The grid layout is the point.

## Velocity comparisons

Beyond conversion rate, the *speed* of conversion matters. Two cohorts can have identical 90-day conversion rates while one converts in 30 days and the other in 80.

```python
duckdb.sql("""
    SELECT
        DATE_TRUNC('month', m.changed_at) AS mql_month,
        MEDIAN(DATE_DIFF('day', m.changed_at, s.changed_at)) AS median_days_to_sql,
        COUNT(*) AS converted_count
    FROM (
        SELECT entity_id, MIN(changed_at) AS changed_at FROM 'analytics-os/data/samples/stage_history.csv'
        WHERE to_stage = 'marketingqualifiedlead' GROUP BY entity_id
    ) m
    JOIN (
        SELECT entity_id, MIN(changed_at) AS changed_at FROM 'analytics-os/data/samples/stage_history.csv'
        WHERE to_stage = 'salesqualifiedlead' GROUP BY entity_id
    ) s USING (entity_id)
    GROUP BY mql_month
    ORDER BY mql_month
""").df()
```

Median, not mean (Chapter 06 reminder). A few outlier journeys destroy the mean.

What to watch for:
- **Velocity accelerating:** good news IF conversion rate isn't dropping (you're closing faster with same rate)
- **Velocity accelerating + rate dropping:** sales is rushing — being too quick to mark MQLs as SQLs without proper qualification
- **Velocity slowing + rate stable:** sales cycle lengthening — usually a product/market shift, not a marketing problem
- **Velocity slowing + rate dropping:** the worst case — usually means qualification bar shifted or market deteriorated

Diagnose with `prompts/funnel-diagnosis.md`.

## Slice by source / segment / channel

A single cohort table aggregates everything. Real insight comes from slicing:

```python
duckdb.sql("""
    SELECT
        c.cohort_month, c.source,
        ROUND(100.0 * SUM(CASE WHEN converted_within_90 THEN 1 ELSE 0 END) / COUNT(*), 1) AS conv_rate_90d
    FROM cohorts c
    GROUP BY c.cohort_month, c.source
    ORDER BY cohort_month, source
""").df()
```

Common slices for B2B:
- **By source** (organic vs paid vs outbound vs referral)
- **By account tier** (tier-1 vs tier-2 vs untiered)
- **By industry** (if your client has clear vertical buckets)
- **By deal size band** (small / mid / enterprise)

The point: a 5% drop in overall conversion is rarely uniform. It's almost always a 20% drop concentrated in one slice and zero change in others. Slicing finds the slice.

## Drift detection

Cohort drift is when newer cohorts behave meaningfully differently from older ones. Quantify with a simple comparison:

```python
# Baseline: last 4 fully-aged cohorts (each 90+ days old)
# Current: 2 most recent cohorts that are at least 30 days aged
# Compare M1 (after 1 month) conversion rates
baseline_m1 = cohort_df.tail(8).head(4)["m1"].mean()   # the 4 cohorts before the last 4
current_m1 = cohort_df.tail(2)["m1"].mean()             # most recent 2
drift_pp = current_m1 - baseline_m1
print(f"Drift: {drift_pp:+.1f} percentage points")
```

Threshold for action:
- **|drift| < 2pp:** noise, ignore
- **|drift| 2-5pp:** worth investigating, not yet alarming
- **|drift| > 5pp:** alert. Open `prompts/funnel-diagnosis.md`.

## Deal-size cohort analysis

Not just about conversion rates — cohorts of deal sizes matter too:

```python
duckdb.sql("""
    SELECT
        DATE_TRUNC('month', created_date) AS opp_month,
        COUNT(*) AS opp_count,
        ROUND(AVG(arr), 0) AS avg_arr,
        ROUND(MEDIAN(arr), 0) AS median_arr,
        SUM(CASE WHEN is_closed_won THEN arr ELSE 0 END) AS won_arr
    FROM 'analytics-os/data/samples/opportunities.csv'
    WHERE NOT is_renewal
    GROUP BY opp_month
    ORDER BY opp_month
""").df()
```

What this surfaces:
- **Deal-size shift:** if avg ARR is rising while count is flat, marketing is bringing in larger deals (better targeting)
- **Concentration risk:** if median ARR is unchanged but average is rising, a few big deals are masking weakness in the middle

Always report median alongside mean. Average alone can disguise both improvement and deterioration.

## Retention / closed-won cohorts

For SaaS, the closed-won cohort itself matters — do deals signed in Q1 still exist in Q4?

This is technically post-sale data and may not be in scope for marketing analytics. But if churn is a marketing-influenced metric (the client believes "marketing should bring in better customers"), include it:

```python
# Pseudo: closed-won cohorts, with renewal/churn tracking
duckdb.sql("""
    -- Requires churn data not in the samples
    -- See definitions/data-dictionary.md to add a renewal table per client
""")
```

## The "rolling cohort" alternative

Instead of monthly cohorts (12-cell rows), some teams use rolling weekly:

```
Week starting | Volume | Conv@30d | Conv@60d | Conv@90d
--------------+--------+----------+----------+---------
2026-04-21    |    158 |   18.4%  |   22.1%  |   24.0%
2026-04-14    |    142 |   16.2%  |   20.5%  |   23.8%
...
```

Higher resolution, less smoothing. Better for short cycles (under 30 days). For B2B with 60-90 day cycles, monthly is usually right.

## Anti-patterns

### Comparing M3 against M1 cohorts

Apples to oranges. A cohort at month 3 has had more time to convert than one at month 1. **Always compare cohorts at the same "months since."**

### Reporting "in progress" cohorts as final

The most recent cohort is always partial. If you show 22% conversion for the 2-month-old cohort without flagging it, stakeholders will compare it to fully-aged cohorts (28%) and conclude conversion dropped. **Flag in-progress cohorts.**

### Using means without medians

A few outlier 200-day conversions destroy mean velocity. The median tells the real story. Show both, default to median for narrative.

### Slicing too many dimensions

A 4-dim slice (cohort × source × segment × tier) gives you sparse data per cell. The cells lie because the cohort size is too small. Slice on 1–2 dimensions, max.

## Try it

Against the sample data:

1. Build the MQL→SQL cohort table (months as rows, months-since-MQL as columns)
2. Compute median time-to-SQL by cohort month
3. Slice the cohort by `source` from `contacts.csv` — which sources converted fastest?
4. Pick a hypothetical "drift moment" — modify one row's `first_mql_date` to be earlier — and watch how the cohort math shifts

## What's next

Chapter 11 — Anomaly Detection for Marketing Metrics. Cohort analysis helps you spot drift *over time*. Anomaly detection catches the *single broken thing* — a paused campaign, a dead form, a stage history that stopped firing — within 24 hours of it happening.
