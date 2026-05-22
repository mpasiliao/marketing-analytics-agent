# Metric Definitions

> **This is the most important file in the repo.** Every chapter, starter, prompt, and report reads from this file. If a definition here is wrong, every downstream output is wrong.
>
> The template below is starter content. **Replace the bracketed placeholders with your company's actual definitions.** Use the `prompts/metric-definition.md` prompt if you want guided help.

---

## MQL (Marketing Qualified Lead)

**Question it answers:** How many contacts hit our minimum marketing qualification this week?

**Unit:** Count of contacts

**Qualifying criterion (SQL-like):**
```sql
WHERE lifecycle_stage = '<!-- TODO: e.g. marketingqualifiedlead -->'
  AND first_mql_date BETWEEN :start_date AND :end_date
  AND email_domain NOT IN (SELECT domain FROM excluded_domains)
```

**Time grain:** Per week (cohort by first MQL date)

**Excludes:**
- <!-- TODO: e.g. internal company domains -->
- <!-- TODO: e.g. competitor domains -->
- <!-- TODO: e.g. test/QA contacts -->

**Owner:** <!-- TODO: name + role, e.g. "Marketing Ops Lead" -->

**Depends on / feeds:** Feeds SQL conversion, pipeline attribution, weekly digest

**Defined on:** <!-- TODO: YYYY-MM-DD -->

**Last changed:** <!-- TODO: YYYY-MM-DD -->

---

## SQL (Sales Qualified Lead)

**Question it answers:** Of MQLs, how many did sales accept as worth working?

**Unit:** Count of contacts

**Qualifying criterion (SQL-like):**
```sql
WHERE lifecycle_stage IN ('<!-- TODO: e.g. salesqualifiedlead -->', '<!-- TODO: e.g. opportunity -->')
  AND first_sql_date BETWEEN :start_date AND :end_date
```

**Time grain:** Per week

**Excludes:** Same exclusions as MQL

**Owner:** <!-- TODO -->

**Depends on / feeds:** MQL → SQL conversion rate, pipeline attribution

**Defined on:** <!-- TODO -->

---

## Pipeline (Open Pipeline Created)

**Question it answers:** How much net-new pipeline did we create this week?

**Unit:** Sum of ARR (or ACV — pick one and document)

**Qualifying criterion (SQL-like):**
```sql
WHERE opp_created_date BETWEEN :start_date AND :end_date
  AND opp_stage NOT IN ('Closed Lost', 'Disqualified')
```

**Time grain:** Per week

**Excludes:** <!-- TODO: e.g. renewal opps -->

**Owner:** <!-- TODO -->

**Defined on:** <!-- TODO -->

---

## Closed-Won

**Question it answers:** How many deals closed this week, at what total ARR?

**Unit:** Count of deals + sum of ARR

**Qualifying criterion (SQL-like):**
```sql
WHERE opp_stage = 'Closed Won'
  AND close_date BETWEEN :start_date AND :end_date
```

**Time grain:** Per week

**Excludes:** <!-- TODO -->

**Owner:** <!-- TODO -->

**Defined on:** <!-- TODO -->

---

## Conversion Rates (Funnel)

**MQL → SQL:** Of MQLs created in a cohort window, what % became SQL within N days?
**SQL → Opp:** Of SQLs, what % became opps within N days?
**Opp → Closed-Won:** Of opps created in a cohort window, what % closed won within N days?

> Cohort windows: **N = 90 days** by default. Override per-metric if your sales cycle differs.

---

## Adding a new metric

1. Use `prompts/metric-definition.md` to draft the definition
2. Add it to this file in the format above
3. Log the addition in `analytics-os/log.md` with the date and reason
