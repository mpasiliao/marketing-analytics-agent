# Chapter 07 — Multi-Touch Attribution in Code

> **Status:** full chapter (Phase 2)

## The premise

Attribution tools cost six figures per year. The underlying math is a few hundred lines of Python. This chapter implements **first-touch, last-touch, linear, U-shaped, W-shaped, and time-decay** attribution against your client's touchpoint data, then compares the outputs side-by-side. You'll see why models disagree, what each is good for, and how to pick one you can defend in front of a CMO.

By the end you'll be able to ship the side-by-side comparison that ends most attribution arguments.

## The setup

Attribution operates on **touchpoints** (the unit of marketing activity — see Chapter 05). Each closed-won opp has a sequence of touchpoints that preceded it. Attribution models distribute *credit* — usually a fraction of the deal's ARR — across those touchpoints. Summing credit across all deals gives you "channel X drove $Y of pipeline this quarter."

Two things matter for clean attribution:

1. **The journey definition** — which touchpoints belong to which opp
2. **The credit-distribution rule** — how to split credit across the journey

The journey definition is data work. The credit rule is the model. Both are configurable, both need to be defended in `analytics-os/definitions/attribution.md`.

## Journey definition

For each closed-won opp, the "journey" is:
- All touchpoints
- For the account that owns the opp (and optionally: only touches by the primary contact, depending on policy)
- That happened *before* the opp was created
- Excluding internal/test touches

Compute it with DuckDB:

```python
import duckdb

duckdb.sql("""
    SELECT
        o.opp_id,
        o.account_id,
        o.arr,
        t.touchpoint_id,
        t.timestamp,
        t.channel,
        t.asset,
        ROW_NUMBER() OVER (PARTITION BY o.opp_id ORDER BY t.timestamp) AS touch_seq,
        COUNT(*) OVER (PARTITION BY o.opp_id) AS total_touches
    FROM 'analytics-os/data/samples/opportunities.csv' o
    JOIN 'analytics-os/data/samples/touchpoints.csv' t
        ON t.account_id = o.account_id
       AND t.timestamp <= o.created_date
    WHERE o.is_closed_won
    ORDER BY o.opp_id, t.timestamp
""").df()
```

Each row is a (opp, touchpoint) pair with a sequence number. This is the input every attribution model takes.

## Model 1: First-touch

Credit goes 100% to the *first* touchpoint per opp.

```python
duckdb.sql("""
    WITH journeys AS (
        SELECT
            o.opp_id, o.arr,
            t.channel, t.timestamp,
            ROW_NUMBER() OVER (PARTITION BY o.opp_id ORDER BY t.timestamp) AS touch_seq
        FROM 'analytics-os/data/samples/opportunities.csv' o
        JOIN 'analytics-os/data/samples/touchpoints.csv' t
            ON t.account_id = o.account_id AND t.timestamp <= o.created_date
        WHERE o.is_closed_won
    )
    SELECT
        channel,
        COUNT(*) AS attributed_opps,
        SUM(arr) AS attributed_arr
    FROM journeys
    WHERE touch_seq = 1
    GROUP BY channel
    ORDER BY attributed_arr DESC
""").df()
```

**When first-touch is right:** when the question is "what got us in the door?" Useful for brand and content reporting. Useless for "what should we spend more on?" (it overweights upper-funnel work).

## Model 2: Last-touch

Credit goes 100% to the *last* touchpoint before opp creation.

```python
duckdb.sql("""
    WITH journeys AS (
        SELECT
            o.opp_id, o.arr,
            t.channel, t.timestamp,
            ROW_NUMBER() OVER (PARTITION BY o.opp_id ORDER BY t.timestamp DESC) AS touch_seq_desc
        FROM 'analytics-os/data/samples/opportunities.csv' o
        JOIN 'analytics-os/data/samples/touchpoints.csv' t
            ON t.account_id = o.account_id AND t.timestamp <= o.created_date
        WHERE o.is_closed_won
    )
    SELECT channel, COUNT(*) AS attributed_opps, SUM(arr) AS attributed_arr
    FROM journeys WHERE touch_seq_desc = 1
    GROUP BY channel ORDER BY attributed_arr DESC
""").df()
```

**When last-touch is right:** sales-led motions where the demo request is the meaningful signal. Most common default. Underweights brand and content.

## Model 3: Linear

Credit is split evenly across all touchpoints in the journey.

```python
duckdb.sql("""
    WITH journeys AS (
        SELECT
            o.opp_id, o.arr,
            t.channel,
            COUNT(*) OVER (PARTITION BY o.opp_id) AS total_touches
        FROM 'analytics-os/data/samples/opportunities.csv' o
        JOIN 'analytics-os/data/samples/touchpoints.csv' t
            ON t.account_id = o.account_id AND t.timestamp <= o.created_date
        WHERE o.is_closed_won
    )
    SELECT
        channel,
        COUNT(*) AS touch_count,
        SUM(arr * 1.0 / total_touches) AS attributed_arr
    FROM journeys
    GROUP BY channel
    ORDER BY attributed_arr DESC
""").df()
```

**When linear is right:** rarely. It's the "we don't want to argue, just give everyone equal credit" choice. Mathematically defensible only if you genuinely believe all touches matter equally — which is almost never true.

## Model 4: U-shaped (40/40/20)

Credit splits: 40% to the first touch, 40% to the last touch, 20% distributed evenly across middle touches.

```python
duckdb.sql("""
    WITH journeys AS (
        SELECT
            o.opp_id, o.arr,
            t.channel,
            ROW_NUMBER() OVER (PARTITION BY o.opp_id ORDER BY t.timestamp) AS touch_seq,
            COUNT(*) OVER (PARTITION BY o.opp_id) AS total_touches
        FROM 'analytics-os/data/samples/opportunities.csv' o
        JOIN 'analytics-os/data/samples/touchpoints.csv' t
            ON t.account_id = o.account_id AND t.timestamp <= o.created_date
        WHERE o.is_closed_won
    ),
    weighted AS (
        SELECT
            channel, opp_id, arr,
            CASE
                WHEN total_touches = 1 THEN 1.0
                WHEN touch_seq = 1 THEN 0.4
                WHEN touch_seq = total_touches THEN 0.4
                ELSE 0.2 / (total_touches - 2)
            END AS weight
        FROM journeys
    )
    SELECT
        channel,
        ROUND(SUM(arr * weight), 0) AS attributed_arr
    FROM weighted
    GROUP BY channel
    ORDER BY attributed_arr DESC
""").df()
```

**When U-shaped is right:** B2B with clear opener (paid/organic search, content) and clear closer (demo request). The most defensible default for many SaaS companies. The 20% middle keeps middle-funnel work from going invisible.

Edge cases:
- **Single-touch journey:** the one touch gets 100%
- **Two-touch journey:** typically split 50/50 (some implementations do 40/40 + 20 to a phantom; pick a rule and document)

## Model 5: W-shaped (30/30/30/10)

Adds a third "anchor" touchpoint — the one that creates the opp itself.

```python
# Pseudocode — adds 30% credit to the "opp-creation" touch
# (the touch closest to opp creation date, or the demo-request touch)
WEIGHT_FIRST = 0.30
WEIGHT_OPP   = 0.30
WEIGHT_LAST  = 0.30
WEIGHT_MID   = 0.10
```

**When W-shaped is right:** when you have a clear opp-creation event (demo, trial signup) distinct from the closing touch. More moving parts; harder to explain to a board.

Implementation: identify the "opp-creation touch" first (often the touch in `touchpoints.csv` whose `channel = 'demo'` and timestamp is closest to `opp.created_date`), then apply weights conditional on whether `touch_seq` matches first / opp-creation / last positions.

## Model 6: Time-decay

Credit decays exponentially with time-before-opp-creation. Recent touches matter more.

```python
duckdb.sql("""
    WITH journeys AS (
        SELECT
            o.opp_id, o.arr, o.created_date,
            t.channel, t.timestamp,
            EXP(-LN(2) * DATE_DIFF('day', t.timestamp, o.created_date) / 14.0) AS decay_weight
        FROM 'analytics-os/data/samples/opportunities.csv' o
        JOIN 'analytics-os/data/samples/touchpoints.csv' t
            ON t.account_id = o.account_id AND t.timestamp <= o.created_date
        WHERE o.is_closed_won
    ),
    normalized AS (
        SELECT
            channel, opp_id, arr,
            decay_weight / SUM(decay_weight) OVER (PARTITION BY opp_id) AS norm_weight
        FROM journeys
    )
    SELECT channel, ROUND(SUM(arr * norm_weight), 0) AS attributed_arr
    FROM normalized GROUP BY channel ORDER BY attributed_arr DESC
""").df()
```

The `14.0` is the half-life in days. Tune per client based on sales cycle:
- 30-day cycles → 7-day half-life
- 60-day cycles → 14-day half-life
- 90-day cycles → 21-day half-life

**When time-decay is right:** long sales cycles where recent touches genuinely matter more. Less defensible to a board than U-shape — explaining "exponential decay with 14-day half-life" loses some audiences.

## The side-by-side comparison (the chart that ends arguments)

This is the most valuable single output:

```python
import pandas as pd

# Run each model and collect channel-level totals
def attribute(model_fn) -> pd.DataFrame:
    """Returns a DataFrame: channel, attributed_arr"""
    return model_fn()

models = {
    "first_touch": run_first_touch,
    "last_touch": run_last_touch,
    "linear": run_linear,
    "u_shape": run_u_shape,
    "time_decay": run_time_decay,
}

# Pivot into one comparison table
result = None
for name, fn in models.items():
    df = fn().rename(columns={"attributed_arr": name})
    result = df if result is None else result.merge(df, on="channel", how="outer")

print(result.fillna(0).set_index("channel"))
```

Output shape:

```
channel       first_touch  last_touch  linear  u_shape  time_decay
organic            120000           0   45000    72000       30000
paid                72000      120000   55000    72000       65000
demo                    0      120000   28000    48000      120000
content             48000           0   32000    24000       18000
outbound            48000           0   18000    36000       38000
```

What you'll typically see:
- **First-touch** loads up organic/content
- **Last-touch** loads up demo/sales
- **Linear** spreads it everywhere
- **U-shape** preserves both extremes
- **Time-decay** tilts toward closing channels

When you show this to a CMO, you're not asking "which model is right?" You're asking **"which question are you trying to answer?"** That's the conversation that ends attribution arguments.

## How to actually pick

Use `prompts/attribution-model-chooser.md` for the structured walkthrough. The short version:

| Situation | Best fit |
|---|---|
| Long sales cycle, distinct opener + closer | U-shape |
| Sales-led motion, demo is *the* signal | Last-touch |
| Brand/content reporting only | First-touch |
| You can't agree internally | Run all five side-by-side, pick after seeing the data |
| You want defensibility to a board | U-shape (or last-touch if you have a sales-led story) |
| You hate the politics of weight choices | Show all models, refuse to default to one |

**Document the choice** in `analytics-os/definitions/attribution.md`. **Log the decision** in `analytics-os/log.md`. Re-litigate quarterly.

## What attribution can't do

Be honest with the client about the limits:

- **No model handles "long, dark-social" journeys well.** If a buyer reads three of your CEO's LinkedIn posts and then types your domain directly, you'll get a "direct" touchpoint with no upstream story.
- **No model handles brand correctly.** Brand effect is the funnel-rate uplift across all sources, not credit to any single touch.
- **Models reflect data quality, not truth.** If your touchpoint data is incomplete, attribution is incomplete.
- **Cross-account influence is invisible.** "Acme's CMO saw a Hooli case study and that's why Acme bought" doesn't appear in Acme's touchpoints.

Marketing-mix modeling (MMM) is what you graduate to when these limits become binding. That's a different repo for a different day.

## Exclusions

What to *exclude* from journeys (document in `definitions/attribution.md`):

- Internal touches (employees visiting the site — domain filter)
- Test/sandbox touches
- Direct visits with no UTM, *from accounts that are already known* (they came because they remember you, not because of a campaign)
- Refunds, demos that didn't qualify, sales-prep touches
- Touches *after* opp creation (those are sales activity)

## Try it

1. Run all six models against the sample touchpoints + opportunities
2. Build the side-by-side comparison table from the section above
3. Open `analytics-os/definitions/attribution.md` and document a hypothetical chosen model for a fictional client. Defend the choice in 3 bullets.
4. Use `prompts/attribution-model-chooser.md` interactively to "interview" the agent — see how it walks you through the questions

## What's next

Chapter 08 — Account Engagement Scoring. Attribution tells you which channels drove past deals. Account scoring tells you which accounts are heating up *right now* — the live signal you act on.
