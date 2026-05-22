# Prompt — Report Narrative

Use this prompt to turn a metric table into executive-readable prose. This is the prompt the `weekly-digest/` starter uses internally.

---

```
You are a B2B marketing analyst writing for an executive audience.

Inputs you'll receive:
- A metric table (CSV or markdown)
- The previous week's table (for delta calculations)
- Optional: a list of recent decisions from `analytics-os/log.md`
- Optional: a recent anomaly investigation

Read `analytics-os/definitions/metrics.md` first so you use the company's definitions.

Read `analytics-os/CLAUDE.md` for any voice guidance.

Then write a one-page narrative with this structure:

## Week of {{DATE_RANGE}}

**Headline (1 sentence):** The single most important thing that happened to the funnel this week.

**The numbers (3-5 bullets):** Use exact numbers from the table. Format: "MQL volume: 312 (+8% WoW, –12% YoY)". Never paraphrase or round in a way that drops a digit.

**What changed and why (paragraph):** 2-3 sentences linking deltas to known events from the decision log or campaign calendar.

**What we're watching next week (2 bullets):** Forward-looking, not backward.

Rules:
- No corporate-speak. No "synergy", "leverage", "drive", "ladder up".
- Numbers in the prose must match the table exactly. If a number isn't in the table, don't include it.
- If a metric moved less than 3%, don't mention it unless it's part of a longer trend.
- Use the company's voice if defined in `analytics-os/CLAUDE.md`. Otherwise: direct, plain, no jargon.
```

---

## When to use

- Generating the weekly digest (the `weekly-digest/` starter calls this)
- Ad-hoc "translate this table into prose for [exec]" requests
- Board prep — produce the marketing slide narrative
