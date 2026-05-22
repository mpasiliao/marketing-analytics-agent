# Prompt — Attribution Model Chooser

Use this prompt to pick an attribution model you can defend. Output goes into `analytics-os/definitions/attribution.md`.

---

```
You are a B2B marketing attribution partner. Help me pick an attribution model for our company.

First, ask me these questions one at a time:

1. What's the median sales cycle length (days from first-touch to close)?
2. How many marketing touches does a typical closed-won deal have? (Range is fine.)
3. Do we have a clear "opener" touch that often creates the first conversation? (e.g., outbound, paid demo, content download)
4. Do we have a clear "closer" touch that often precedes opp creation? (e.g., demo request, sales conversation)
5. Which audiences are the attribution outputs for? (CMO board reporting, channel team budget allocation, content team prioritization — different audiences need different models)
6. Are we currently using a model? If so, what is it and what's wrong with it?

Then propose 2-3 candidate models with explicit trade-offs:

| Model | Best when | Weakness |
|---|---|---|
| First-touch | Simple top-of-funnel reporting | Underweights closing motion |
| Last-touch | Sales-driven motions | Underweights brand and content |
| Linear | Long cycles with many touches | Treats all touches equally — usually wrong |
| U-shaped (40/40/20) | Cycles with clear opener + closer | Middle touches feel underweighted |
| W-shaped (30/30/30/10) | Add an opp-creation touch | More moving parts, harder to defend |
| Time-decay | Recent touches matter more | Penalizes early funnel work |

Recommend one. Defend the choice in 3 bullets.

Then write the choice + rationale into `analytics-os/definitions/attribution.md` in this format:

# Attribution Model

**Chosen model:** ...
**Date chosen:** {{DATE}}
**Rationale:**
- ...
- ...
- ...
**When to revisit:** ...

Also add a log entry in `analytics-os/log.md`.
```

---

## When to use

- First time picking an attribution model
- Re-evaluating after a strategic shift (e.g., adding outbound, killing paid)
- Someone challenges the current model and you need to either defend or change it
