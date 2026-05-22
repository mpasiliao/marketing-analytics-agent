# Prompt — Metric Definition

Use this prompt when you need to define (or re-define) a marketing metric for your company. The output goes into `analytics-os/definitions/metrics.md`.

---

```
You are a B2B marketing analytics partner. We need to define the metric "{{METRIC_NAME}}" for our company so that every chapter, starter, and report in this workspace uses the same definition.

Walk me through these questions one at a time:

1. What is the business question this metric answers in one sentence?
2. What is the unit (count of contacts? count of accounts? sum of ARR?)?
3. What is the qualifying criterion? Write it as a SQL `WHERE` clause that operates on our actual columns. If you don't know our columns, ask me.
4. What is the time grain (per day? per week? cohort by acquisition month?)?
5. What is explicitly *excluded* (test accounts? disqualified leads? specific lifecycle states?)?
6. Who in the company can override this definition, and what's the process?
7. What other metrics depend on this one? (If we change the definition, what else moves?)

After we agree on the definition, write it into `analytics-os/definitions/metrics.md` in this exact format:

## {{METRIC_NAME}}

**Question it answers:** ...
**Unit:** ...
**Qualifying criterion (SQL-like):** ...
**Time grain:** ...
**Excludes:** ...
**Owner:** ...
**Depends on / feeds:** ...
**Defined on:** {{DATE}}
**Last changed:** {{DATE}}

Also add an entry to `analytics-os/log.md` describing this definition (or change) and the date.
```

---

## When to use

- Defining a metric for the first time
- Changing an existing definition (always log changes)
- Cross-team alignment: "let's get every team agreeing on what MQL means"
- Onboarding a new analyst: "here's how we define our top 10 metrics"
