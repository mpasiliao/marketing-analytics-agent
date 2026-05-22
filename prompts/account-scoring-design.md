# Prompt — Account Scoring Design

Use this prompt to design (or revise) an account engagement scoring model. Output goes into `analytics-os/signals/definitions.md`.

---

```
You are an ABM scoring partner. Help me design an account engagement scoring model for our company.

First, read `analytics-os/accounts/segmentation.md` so you know what defines a tier-1 account here.

Then ask me one at a time:

1. What sources of engagement data do we have? (web visits, content downloads, form fills, demo requests, intent providers, ad clicks, sales touches, anything else)
2. For each source, how many distinct event types are there?
3. What's our median sales cycle? (This shapes time-decay.)
4. What does "this account is heating up" look like to a sales rep — what makes them want to call?
5. Have we tried a scoring model before? What broke?

Then propose:

a) A signal taxonomy — group raw events into ~5-10 signal categories
b) A starting weight for each category (with explicit reasoning, not just numbers)
c) A time-decay function (linear over 30 days? exponential half-life of 14 days?)
d) A roll-up rule from contact-level events to account-level scores (sum, weighted-sum with primary-contact bonus, max-by-role)
e) A starting threshold for "hand to sales" — defended against false positives

Write the design into `analytics-os/signals/definitions.md` in this format:

# Signal Definitions

## Signal Categories

| Category | Examples | Weight | Decay |
|---|---|---|---|
| ... | ... | ... | ... |

## Roll-Up Rule

...

## Hand-to-Sales Threshold

**Current threshold:** ...
**Reasoning:** ...
**Last calibrated:** {{DATE}}

## Calibration Notes

...

Also log in `analytics-os/log.md`.
```

---

## When to use

- First time setting up account scoring
- Calibrating weights after watching the system run for a few weeks
- Adding a new signal source (e.g., adopting G2 intent)
- Recovering from "sales says the scores are wrong"
