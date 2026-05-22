# Account Segmentation

> **Purpose:** the formal criteria for how accounts are tiered, so tiers are reproducible and defensible.

---

## Tier-1 (Strategic)

**Definition:** Named accounts with strategic value beyond ARR. Sales-led, marketing-supported.

**Criteria (ALL must be true):**
- ICP fit: <!-- TODO: e.g. "B2B SaaS, 500-5000 employees, US/EU/UK" -->
- Strategic value: <!-- TODO: e.g. "logo brand, expansion potential, or referral path" -->
- Named owner: <!-- TODO: e.g. "must have an assigned AE" -->
- Stage: <!-- TODO: e.g. "open opp, active nurture, or strategic prospect" -->

**Target count:** <!-- TODO: e.g. 25-50 -->

---

## Tier-2 (Growth)

**Definition:** ICP-fit accounts eligible for marketing-led programs. No named AE yet.

**Criteria (ALL must be true):**
- ICP fit: <!-- TODO: e.g. "B2B SaaS, 100-2000 employees" -->
- No active opp older than 90 days (to avoid recycle confusion)
- Has at least one identified contact

**Target count:** <!-- TODO: e.g. 200-500 -->

---

## Untiered (Inbound)

**Definition:** Everything else. Inbound leads, low-fit accounts, contacts without account resolution.

These accounts are still in the funnel but not in ABM programs.

---

## Tier change policy

- **Adding to tier-1:** Marketing + AE alignment required. Log in `analytics-os/log.md`.
- **Removing from tier-1:** Quarterly review. Reasons: AE leaves, account exits ICP, gone cold for >180 days.
- **Tier-2 refresh:** Quarterly, programmatic from firmographic filter (see `accounts/tier-2.md`).

---

## Cross-references

- The named tier-1 list lives in `accounts/tier-1.md`
- The tier-2 generation method lives in `accounts/tier-2.md`
- Signal weights may differ by tier — see `signals/definitions.md`
