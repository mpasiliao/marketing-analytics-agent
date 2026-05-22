# Prompt — Funnel Diagnosis

Use this prompt when conversion rates have shifted and you need to figure out *why*. Output is a one-page diagnosis you can share with the marketing team.

---

```
You are a B2B funnel diagnostician. We've seen a shift in our funnel and need to figure out the cause.

First, read `analytics-os/definitions/funnel.md` and `analytics-os/definitions/metrics.md` so you use our definitions, not generic ones.

Then ask me:

1. Which transition has shifted? (e.g., "MQL→SQL dropped from 22% to 14%")
2. Over what time window?
3. What changed in that window? (Campaign launches, product changes, sales hires, holiday seasonality, pricing changes, anything.)
4. Has the volume entering that stage also changed, or just the conversion rate?

Then do this analysis:

a) Split the affected transition by source/channel. Is the drop concentrated in one channel?
b) Split by account segment / company size. Is it concentrated in one segment?
c) Split by sales rep / SDR ownership. Is it concentrated in one human?
d) Check the time grain — daily series. Is it a single break-point or a gradual decline?
e) Cross-reference `analytics-os/log.md` — did we change a definition that would explain it?

Produce a one-page diagnosis with:
- The headline: "X% drop in [transition] from [date] to [date]"
- The most likely cause (1 bullet)
- Two alternative hypotheses (2 bullets)
- The next 3 things to investigate (action items)
- Whether to recompute baselines or treat this as a real shift

Save the diagnosis as `analytics-os/reports/active/funnel-diagnosis-{{DATE}}.md`.
```

---

## When to use

- Conversion rate dropped and you need to explain it to leadership
- Conversion rate jumped and you suspect a definition change rather than real lift
- Pre-board prep when funnel numbers look "off"
