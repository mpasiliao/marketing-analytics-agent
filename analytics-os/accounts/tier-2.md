# Tier-2 Accounts

> Growth accounts — strong ICP fit but without the strategic-value layer of tier-1. Usually 100-500 accounts. Updated quarterly.

---

## Source of tier-2 list

Often generated programmatically from firmographic filters rather than hand-curated. Document the filter here:

**Generation method:** <!-- TODO: e.g. "Apollo search: SaaS, 100-2000 employees, US/EU, has Marketing Director or VP Marketing" -->

**Last refreshed:** <!-- TODO: YYYY-MM-DD -->

**Current count:** <!-- TODO: ~250 -->

**Stored in:** `data/clean/tier-2-accounts.csv` (or wherever your operational copy lives)

---

## Criteria for inclusion

See `accounts/segmentation.md`. Tier-2 typically requires:
- ICP fit (firmographic match)
- No named AE ownership (yet)
- Eligible for marketing-led engagement (campaigns, content, intent)

---

## Promotion to tier-1

A tier-2 account is promoted to tier-1 when:
- An AE picks it up as a named account
- Engagement crosses a defined threshold (see `signals/definitions.md`)
- A champion is identified

Log every promotion in `analytics-os/log.md`.
