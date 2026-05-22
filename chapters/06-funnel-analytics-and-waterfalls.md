# Chapter 06 — Funnel Analytics & Pipeline Waterfalls

> **Status:** full chapter (Phase 2)

## The premise

"What's our MQL→SQL conversion rate?" is a deceptively hard question. Three different methods give you three different numbers, all defensible, all measuring different things. This chapter teaches the math, the trade-offs, and the chart that ends most funnel arguments.

By the end of it you'll be able to ship a waterfall report from any well-shaped CRM export and answer the next-level question: "Why did conversion drop?"

## The big idea: flow vs snapshot

Two ways to compute "MQL→SQL conversion this quarter":

### Snapshot

> "Of all contacts currently at SQL or beyond, what fraction passed through MQL?"

**Pros:** Easy to compute (`COUNT(WHERE stage >= SQL) / COUNT(WHERE stage >= MQL)`). Updates daily.

**Cons:** Lies. Includes pre-quarter cohorts that are still in transit. Excludes recent MQLs that haven't had time to convert. Mixes acquisition periods.

### Flow (cohort-based)

> "Of contacts who became MQL in Q2, what fraction had become SQL by quarter end (or by their cohort+90 days)?"

**Pros:** Causally meaningful — answers "did our Q2 MQLs convert?"

**Cons:** Conversion-window dependent. Recent cohorts are "in progress" — not comparable until they age.

**Use flow for performance reporting. Use snapshot for "current state of the funnel."** They're different tools.

## Stage history is the source of truth

The contacts table tells you where each contact *is now*. The stage history table tells you *every transition they made*. For flow-based funnel math, you need history.

Walk through the sample:

```python
import duckdb

# How many contacts ever reached MQL?
duckdb.sql("""
    SELECT COUNT(DISTINCT entity_id) AS ever_mql
    FROM 'analytics-os/data/samples/stage_history.csv'
    WHERE to_stage = 'marketingqualifiedlead'
""").df()
```

This is more reliable than `COUNT(WHERE lifecycle_stage = 'marketingqualifiedlead')` on the contacts table, which only catches contacts *currently* at MQL.

## Cohort-based conversion: the canonical query

```python
import duckdb

duckdb.sql("""
    -- Step 1: each contact's first MQL transition
    WITH first_mql AS (
        SELECT entity_id AS contact_id,
               MIN(changed_at) AS first_mql_at
        FROM 'analytics-os/data/samples/stage_history.csv'
        WHERE to_stage = 'marketingqualifiedlead'
        GROUP BY entity_id
    ),
    -- Step 2: each contact's first SQL transition
    first_sql AS (
        SELECT entity_id AS contact_id,
               MIN(changed_at) AS first_sql_at
        FROM 'analytics-os/data/samples/stage_history.csv'
        WHERE to_stage = 'salesqualifiedlead'
        GROUP BY entity_id
    ),
    -- Step 3: cohort by MQL month, count conversions within 90-day window
    cohorts AS (
        SELECT
            DATE_TRUNC('month', m.first_mql_at) AS mql_cohort_month,
            COUNT(*) AS mql_count,
            SUM(CASE
                WHEN s.first_sql_at IS NOT NULL
                 AND s.first_sql_at <= m.first_mql_at + INTERVAL 90 DAY
                THEN 1 ELSE 0 END
            ) AS sql_count_in_90d
        FROM first_mql m
        LEFT JOIN first_sql s USING (contact_id)
        GROUP BY 1
    )
    SELECT
        mql_cohort_month,
        mql_count,
        sql_count_in_90d,
        ROUND(100.0 * sql_count_in_90d / NULLIF(mql_count, 0), 1) AS conv_rate_pct
    FROM cohorts
    ORDER BY mql_cohort_month
""").df()
```

Run that against the samples. You'll get a table like:

```
  mql_cohort_month  mql_count  sql_count_in_90d  conv_rate_pct
0       2025-09-01          2                 2          100.0
1       2025-11-01          1                 1          100.0
2       2025-12-01          1                 0            0.0
3       2026-01-01          1                 1          100.0
4       2026-02-01          1                 0            0.0
5       2026-04-01          1                 0            0.0
6       2026-05-01          1                 0            0.0
```

(Numbers will be small because samples are small. But the *shape* is what matters.)

Notice: the most recent cohorts have 0 SQLs not necessarily because they're bad cohorts, but because **they haven't aged into their conversion window**. Always flag in-progress cohorts in your output.

## In-progress cohort handling

A cohort younger than your conversion window can't be reported as a final conversion rate. Three options:

1. **Hide it.** Show only fully-aged cohorts.
2. **Mark it "in progress."** Show the current value with a flag.
3. **Show projected.** Use the historical pace to project final value.

Option 2 is the analyst default. Option 3 only if you have stable seasonality.

Add a flag column:

```sql
SELECT
    mql_cohort_month,
    mql_count,
    sql_count_in_90d,
    ROUND(100.0 * sql_count_in_90d / NULLIF(mql_count, 0), 1) AS conv_rate_pct,
    CASE
        WHEN mql_cohort_month > CURRENT_DATE - INTERVAL 90 DAY THEN 'in progress'
        ELSE 'final'
    END AS cohort_status
FROM cohorts
```

## Velocity: how fast are they moving?

Velocity matters as much as conversion. A cohort that converts 25% in 30 days is different from one that converts 25% in 90 days — same rate, very different pipeline timing.

```python
duckdb.sql("""
    WITH mql_and_sql AS (
        SELECT
            mql.entity_id,
            mql.changed_at AS mql_at,
            sql_t.changed_at AS sql_at
        FROM 'analytics-os/data/samples/stage_history.csv' mql
        LEFT JOIN 'analytics-os/data/samples/stage_history.csv' sql_t
            ON mql.entity_id = sql_t.entity_id
           AND sql_t.to_stage = 'salesqualifiedlead'
        WHERE mql.to_stage = 'marketingqualifiedlead'
    )
    SELECT
        ROUND(AVG(DATE_DIFF('day', mql_at, sql_at)), 1) AS avg_days_mql_to_sql,
        ROUND(MEDIAN(DATE_DIFF('day', mql_at, sql_at)), 1) AS median_days_mql_to_sql,
        COUNT(*) FILTER (WHERE sql_at IS NOT NULL) AS converted_count
    FROM mql_and_sql
    WHERE sql_at IS NOT NULL
""").df()
```

**Median beats mean for velocity.** A few outlier 200-day conversions destroy the mean but don't shift the median. Sales cycle reporting almost always uses median.

## The waterfall view

The pipeline waterfall is the chart most CMOs actually want. Format:

```
Open pipeline (start of period)   $1,200,000
+ Net new opps created            +  $600,000
+ Opp expansion (uplift)          +   $50,000
- Closed-Won                      -  $300,000
- Closed-Lost                     -  $150,000
- Opp deletion (cleanup)          -   $25,000
= Open pipeline (end of period)   $1,375,000
```

Compute with DuckDB:

```python
duckdb.sql("""
    WITH bounds AS (
        SELECT DATE '2026-04-01' AS period_start, DATE '2026-04-30' AS period_end
    ),
    snapshots AS (
        SELECT
            (SELECT SUM(arr) FROM 'analytics-os/data/samples/opportunities.csv'
                WHERE created_date < (SELECT period_start FROM bounds)
                  AND (close_date >= (SELECT period_start FROM bounds) OR close_date IS NULL)
                  AND opp_stage NOT IN ('Closed Won', 'Closed Lost')) AS open_start,
            (SELECT SUM(arr) FROM 'analytics-os/data/samples/opportunities.csv'
                WHERE created_date BETWEEN (SELECT period_start FROM bounds) AND (SELECT period_end FROM bounds)) AS new_created,
            (SELECT SUM(arr) FROM 'analytics-os/data/samples/opportunities.csv'
                WHERE is_closed_won AND close_date BETWEEN (SELECT period_start FROM bounds) AND (SELECT period_end FROM bounds)) AS won,
            (SELECT SUM(arr) FROM 'analytics-os/data/samples/opportunities.csv'
                WHERE opp_stage = 'Closed Lost' AND close_date BETWEEN (SELECT period_start FROM bounds) AND (SELECT period_end FROM bounds)) AS lost
    )
    SELECT * FROM snapshots
""").df()
```

The samples are sparse so most numbers will be null — that's fine for demonstration. Against a real CRM export with hundreds of opps, the same SQL gives you a real waterfall.

Visualize: use matplotlib's waterfall chart, or render in Streamlit (Chapter 12). For embedded analyst weekly reporting, a markdown table is usually enough — the CMO doesn't need a fancy chart, they need the numbers.

## Funnel waterfall (the other waterfall)

Distinct from the *pipeline* waterfall: the **funnel waterfall** counts contacts moving stage to stage.

```
Visitors             100,000
↓ 1.0% conversion
Leads                  1,000
↓ 28% qualify
MQLs                     280
↓ 35% accept
SQLs                      98
↓ 70% advance
Opps                      69
↓ 22% close
Closed Won                15
```

Compute from stage history:

```python
duckdb.sql("""
    WITH stage_counts AS (
        SELECT
            SUM(CASE WHEN to_stage = 'lead' THEN 1 ELSE 0 END) AS leads,
            SUM(CASE WHEN to_stage = 'marketingqualifiedlead' THEN 1 ELSE 0 END) AS mqls,
            SUM(CASE WHEN to_stage = 'salesqualifiedlead' THEN 1 ELSE 0 END) AS sqls,
            SUM(CASE WHEN to_stage = 'opportunity' THEN 1 ELSE 0 END) AS opps,
            SUM(CASE WHEN to_stage = 'customer' THEN 1 ELSE 0 END) AS customers
        FROM (
            -- One row per (entity, to_stage) — first time they reached that stage
            SELECT entity_id, to_stage, MIN(changed_at) AS first_reached
            FROM 'analytics-os/data/samples/stage_history.csv'
            GROUP BY entity_id, to_stage
        )
    )
    SELECT
        leads, mqls, sqls, opps, customers,
        ROUND(100.0 * mqls / NULLIF(leads, 0), 1) AS lead_to_mql_pct,
        ROUND(100.0 * sqls / NULLIF(mqls, 0), 1) AS mql_to_sql_pct,
        ROUND(100.0 * opps / NULLIF(sqls, 0), 1) AS sql_to_opp_pct,
        ROUND(100.0 * customers / NULLIF(opps, 0), 1) AS opp_to_cw_pct
    FROM stage_counts
""").df()
```

The inner subquery counts each entity *once per stage they ever reached* — so a current Customer counts in every prior stage's bucket. This is what you want for "how many ever passed through MQL" rather than "how many are at MQL right now."

## Stage-skipping

Some contacts skip stages. Default handling:

| Pattern | Treatment |
|---|---|
| Lead → SQL (skipped MQL) | Count up the chain: include in MQL bucket too |
| Lead → Opp | Include in MQL and SQL buckets |
| MQL → Closed Lost (no opp) | Count as MQL exit, not as opp |

This is documented in `analytics-os/definitions/funnel.md`. The agent reads it before computing funnels. If your client has unusual skip patterns (e.g., they intentionally promote demo-requesters direct to Opp), document the rule there and the agent will honor it.

## Re-entry (the gnarly case)

What happens when a Closed-Lost contact comes back six months later?

Three policies:

1. **Treat as new cohort.** Count the re-entry as a fresh top-of-funnel acquisition.
2. **Treat as continuation of original cohort.** Keep them in the original cohort, eventually convert.
3. **Hybrid.** New cohort for funnel reporting, original cohort for retention analytics.

Each has trade-offs. The choice is documented in `definitions/funnel.md` under "Re-entry." For most B2B clients, **Option 1 (new cohort)** is the cleanest for marketing reporting — the original cohort gets credited with its lost outcome, the re-entry counts as a new MQL.

Whatever you pick, **be consistent across all reports**.

## Leakage diagnosis

When conversion drops, the question is "where in the funnel did the leak appear?"

Method:
1. Take last 4 weeks vs prior 4 weeks
2. Compute each transition rate for both
3. Find the transition with the largest *absolute* drop in percentage points
4. Split that transition by source/channel/segment to find the concentration

```python
duckdb.sql("""
    WITH this_month AS (
        -- compute transition rates for last 30 days
        ...
    ),
    last_month AS (
        -- same for prior 30 days
        ...
    )
    SELECT
        transition,
        last_month.rate AS prior_rate,
        this_month.rate AS current_rate,
        this_month.rate - last_month.rate AS delta_pp
    FROM this_month
    JOIN last_month USING (transition)
    ORDER BY ABS(delta_pp) DESC
""").df()
```

Use `prompts/funnel-diagnosis.md` for the structured investigation. It walks the agent through ruling out instrumentation, definition drift, and seasonality before treating the drop as real.

## Common pitfalls

### Comparing different cohort windows

Last quarter's MQL→SQL conversion at 90 days vs this quarter's at 30 days: meaningless. **Always use the same window.**

### Forgetting the "ever" qualifier

`SELECT COUNT(*) WHERE lifecycle_stage = 'mql'` counts current MQLs.
`SELECT COUNT(DISTINCT entity_id) WHERE to_stage = 'mql'` counts everyone who *ever* passed through MQL.

For funnel reporting, you almost always want "ever."

### Counting revenue at MQL

Don't attribute deal revenue to the MQL stage. Revenue attributes to *channels* (Chapter 07), not stages. MQL count is a volume metric.

### Mixing snapshot and flow in one chart

If the top of your funnel is "current visitors" (snapshot) and the bottom is "Q2 closed-won" (cohort), the math doesn't connect. Either go full-snapshot or full-flow. Documented choice in `definitions/funnel.md`.

## Try it

1. Run the cohort-based MQL→SQL query against `analytics-os/data/samples/stage_history.csv`
2. Compute MQL→Opp and Opp→Closed-Won using the same pattern
3. Build a single funnel waterfall query that returns Lead→MQL→SQL→Opp→CW counts and transition rates in one row
4. Ask the agent: *"Using my funnel definition in `analytics-os/definitions/funnel.md`, compute weekly MQL counts for the last 8 weeks from the sample stage history."* Watch it read the definition before answering.

## What's next

Chapter 07 — Multi-Touch Attribution in Code. Now that you can compute funnel counts and conversion rates, the next question is "which channels deserve credit?" Attribution models implemented in your own code, defended in your own log.
