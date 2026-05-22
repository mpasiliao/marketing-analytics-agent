# Decision Log

> Every change to a metric definition, funnel stage, attribution model, signal weight, or tier-1 account list is logged here with the date and reasoning. This is the auditable history your BI tool can't give you.
>
> Newest entries at top.

---

## YYYY-MM-DD — Example entry (delete me)

**Change:** Switched attribution model from last-touch to U-shaped (40/40/20).

**Reasoning:**
- Last-touch was over-crediting demo-request channels and underweighting top-of-funnel content
- Sales cycles ~60 days with clear opener (paid/organic search) and closer (demo) touches
- U-shape preserves middle-touch visibility without overweighting them

**Affected files:** `definitions/attribution.md`, `reports/active/q3-board-summary.md`

**Approved by:** <!-- TODO -->

**Revisit when:** Q4 board prep, or if we add a major new channel

---

<!-- Add new entries above this line. Format:

## YYYY-MM-DD — Short title

**Change:** ...

**Reasoning:**
- ...
- ...

**Affected files:** ...

**Approved by:** ...

-->
