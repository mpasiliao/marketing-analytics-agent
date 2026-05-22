# Chapter 05 — The B2B Marketing Data Model

> **Status:** full chapter (Phase 2)

## The premise

Most marketing analytics mistakes are not math mistakes. They are **entity-resolution mistakes** — counting at the wrong level (people instead of accounts), conflating different types of records (leads and contacts as if they were the same), or joining on a key that doesn't mean what you think it means.

This chapter teaches the five-entity model that every later chapter assumes. By the end, you'll be able to draw the ER diagram from memory and you'll know what each CRM platform calls each entity.

## The five core entities

```
   ┌─────────┐         ┌──────────────┐
   │  Lead   │ ──→──▶  │   Contact    │
   └─────────┘ convert └──────┬───────┘
                              │ associated
                              ▼
                       ┌──────────────┐         ┌──────────────┐
                       │   Account    │ ──◀──── │ Opportunity  │
                       └──────┬───────┘   has   └──────────────┘
                              │ engages
                              ▼
                       ┌──────────────┐
                       │  Touchpoint  │
                       └──────────────┘
```

| Entity | What it is | Atomic question |
|---|---|---|
| **Lead** | An unqualified person (or anonymous form fill) | "Is this person worth contacting?" |
| **Contact** | A qualified, identified person at a known account | "Who is this person and what role do they play?" |
| **Account** | A company/organization | "Should we sell to this company?" |
| **Opportunity** | A pending deal | "What's the expected revenue and when?" |
| **Touchpoint** | A single marketing or sales interaction | "What did we do to engage this person/account?" |

### Lead vs Contact (the most common mistake)

In most B2B CRMs, **Lead** and **Contact** are *different objects*, not different stages. The distinction:

- **Lead:** unqualified inbound. May or may not have a real company associated. Lives in the lead table.
- **Contact:** converted lead OR added directly. Is associated with an Account. Lives in the contact table.

Salesforce makes this explicit (two separate objects). HubSpot collapses them (only "Contacts" exist; lead-ness is a lifecycle stage on the contact). Marketo has "leads" that aren't quite either.

**Why it matters:** if you count MQLs against the wrong object, you double-count converted leads (they exist as both a Lead row and a Contact row).

For this repo's data model, we treat **Contact** as the canonical person entity, regardless of CRM. If the export has a separate Lead table, you convert leads to contacts (logically) before any analysis.

### Account is first-class, not a denormalization

Many junior analysts treat "account" as a column on contacts (`company_name`). That falls apart immediately:

- Multiple contacts at the same account → company name spelled five different ways
- Account properties (tier, industry, employee band) belong on the account, not duplicated per contact
- Opportunities attach to accounts, not contacts
- ABM scoring rolls up *to* the account

**Treat accounts as a separate file, not a derived column.** Even if your CRM exports them inline, normalize to:

```
contacts.csv      — one row per person (FK: account_id)
accounts.csv      — one row per company
opportunities.csv — one row per deal (FK: account_id, primary_contact_id)
touchpoints.csv   — one row per interaction (FK: contact_id, account_id)
```

## Joins as a learning exercise

Run these against the committed sample CSVs in `analytics-os/data/samples/`:

### Q1: Which contacts belong to tier-1 accounts?

```python
import duckdb

duckdb.sql("""
    SELECT c.email, c.lifecycle_stage, a.company_name
    FROM 'analytics-os/data/samples/contacts.csv' c
    JOIN 'analytics-os/data/samples/accounts.csv' a USING (account_id)
    WHERE a.tier = 'tier-1'
    ORDER BY a.company_name, c.email
""").df()
```

This works because every contact has a non-null `account_id`. **Always check this assumption** — in real data, anonymous leads have null account_ids and disappear from inner joins. Use `LEFT JOIN` and count nulls when in doubt.

### Q2: How much pipeline have we generated from each account?

```python
duckdb.sql("""
    SELECT
        a.company_name,
        a.tier,
        COUNT(o.opp_id) AS opp_count,
        SUM(o.arr) AS total_arr,
        SUM(CASE WHEN o.is_closed_won THEN o.arr ELSE 0 END) AS closed_won_arr
    FROM 'analytics-os/data/samples/accounts.csv' a
    LEFT JOIN 'analytics-os/data/samples/opportunities.csv' o USING (account_id)
    GROUP BY a.company_name, a.tier
    ORDER BY total_arr DESC NULLS LAST
""").df()
```

Note the `LEFT JOIN`. Some accounts have no opps yet. An `INNER JOIN` would silently drop them and you'd report on only "accounts with deals" — usually not what you want.

### Q3: How many marketing touches led to each closed-won opp?

```python
duckdb.sql("""
    SELECT
        o.opp_id,
        a.company_name,
        o.arr,
        COUNT(t.touchpoint_id) AS touch_count,
        MIN(t.timestamp) AS first_touch,
        MAX(t.timestamp) AS last_touch
    FROM 'analytics-os/data/samples/opportunities.csv' o
    JOIN 'analytics-os/data/samples/accounts.csv' a USING (account_id)
    LEFT JOIN 'analytics-os/data/samples/touchpoints.csv' t
        ON t.account_id = o.account_id
        AND t.timestamp <= o.created_date          -- only pre-opp touches
    WHERE o.is_closed_won
    GROUP BY o.opp_id, a.company_name, o.arr
""").df()
```

The `t.timestamp <= o.created_date` filter is the subtle one. Without it, you'd include touches *after* the opp was created — which is sales activity, not marketing attribution. Chapter 07 expands on this.

## Person-to-account resolution

This is the silent killer. You have:

- Anonymous web visits (no contact, no account)
- Contacts with known emails (have account_id only if CRM has done the resolution)
- Touchpoints from external systems (intent data, ads) with no contact_id at all

The "resolution rate" is the percentage of touches that successfully link to an account. Healthy B2B numbers:

| Source | Visit → contact | Contact → account | End-to-end |
|---|---|---|---|
| Direct form fills | 100% | 80–95% | 80–95% |
| Anonymous web | 5–20% | 80–95% | 4–19% |
| Intent providers (6sense, Bombora) | n/a | 60–85% | 60–85% |
| Ad-platform touches (LinkedIn) | 10–40% | 80–95% | 8–38% |

If your end-to-end resolution for *anonymous web visits* is over 30%, suspect over-stitching. If it's under 3%, suspect a broken identification event (e.g., login event not firing).

Resolution methods, ranked by reliability:
1. **Email** — when the contact logs in or submits a form. Gold standard.
2. **Cookie/visitor ID + login event** — links cookie to email once.
3. **Reverse-IP company match** — works for office-IP visits, fails for home/mobile (most modern visits).
4. **Fuzzy company-name match** — 80% reliable at best; use only as last resort.

Document the resolution method per source in `analytics-os/sources/<system>.md`.

## CRM terminology cross-reference

This is what each platform calls each entity:

| Concept | HubSpot | Salesforce | Marketo | Pardot |
|---|---|---|---|---|
| Person (unqualified) | Contact (lifecycle=subscriber/lead) | Lead | Lead | Prospect |
| Person (qualified) | Contact (lifecycle=mql/sql) | Contact | Lead | Prospect |
| Company | Company | Account | Company | Account |
| Deal | Deal | Opportunity | n/a | Opportunity |
| Activity | Engagement | Activity / Task | Activity | Activity |

The data dictionary file (`analytics-os/definitions/data-dictionary.md`) is where you nail down per-client column names. The cross-reference above is just the mapping you'll do in your head when reading exports.

## Touchpoints: the unit of marketing activity

A **touchpoint** is one interaction: a page view, a content download, a form fill, an email click, an ad impression, an SDR call. The `touchpoints.csv` sample has 20 of them spanning multiple channels.

Schema (matches `definitions/data-dictionary.md`):

```
touchpoint_id  | unique event ID
contact_id     | FK to contacts (NULL for anonymous)
account_id     | FK to accounts (populated post-resolution; NULL if unresolved)
timestamp      | when the event happened (UTC)
channel        | normalized channel (organic, paid, email, content, demo, outbound, event)
asset          | what was engaged with (URL, content title, email subject)
weight_hint    | optional pre-baked weight (engagement scoring may override)
```

Why touchpoints are first-class:
- **Attribution** (Chapter 07) computes credit per touchpoint
- **Account engagement scoring** (Chapter 08) sums weighted touchpoints per account
- **Cohort analysis** (Chapter 10) uses touchpoint timestamps to define cohorts

If your data sources don't natively emit touchpoint rows, *construct them*: derive a touchpoint from each row of `email_clicks.csv`, `web_pageviews.csv`, `ad_impressions.csv`, normalize the channel, and union. The shape is what matters.

## Opportunities: the unit of sales activity

An **opportunity** is one potential deal. The boundary between marketing and sales activity is usually the opp creation timestamp — touches before are marketing, touches after are sales.

Schema:

```
opp_id              | unique deal ID
account_id          | FK to accounts (required)
primary_contact_id  | FK to contacts (required; the champion)
opp_stage           | current stage (per definitions/funnel.md)
created_date        | when the opp was created
close_date          | expected or actual close
arr                 | annual recurring revenue (or ACV / TCV per client)
is_closed_won       | helper bool
is_renewal          | true if this is a renewal, not new business
```

The `is_renewal` flag matters because **renewal pipeline ≠ new pipeline**. Marketing-influenced metrics typically exclude renewals — they're customer-success-influenced. Keep them in the dataset, but filter them out for marketing reporting.

## Common pitfalls

### Counting at the wrong level

**Wrong:** "We had 312 demo requests last week, 45 of which closed-won."
- Demo requests are touchpoints (events). Closed-won is per opportunity.
- The two numbers are not in the same units. You're comparing apples to deals.

**Right:** "312 demo-request touchpoints from 287 distinct contacts at 240 distinct accounts. Of those 240 accounts, 45 have a closed-won opp where the demo request preceded opp creation."

The right answer requires you to aggregate up the entity model before you can compare.

### Mistaking lifecycle for funnel

In HubSpot, `lifecycle_stage` is a property *on contacts*. It does not necessarily match the funnel stages your reporting talks about. A contact can be lifecycle="customer" while their company has open *new* opportunities (e.g., expansion deals).

**Always reference `definitions/funnel.md` for funnel-shaped questions, not raw lifecycle.**

### Stage skipping breaks naive cohort counts

If a contact goes directly from Lead → SQL (skipping MQL), simple "MQLs created" counts will exclude them — even though they passed through the qualification bar. Use stage-history reconstruction (Chapter 04) to count "ever reached stage X" rather than "currently at stage X."

## Try it

1. Run the three example joins above against the sample CSVs and verify the outputs are sensible
2. Open `analytics-os/data/samples/touchpoints.csv` and count: how many touchpoints lead to each closed-won opp? (Hint: use the timestamp filter from Q3.)
3. Find any contact in the samples that has *no* touchpoints. Why does this happen, and what should an analyst do about it?
4. Sketch the ER diagram from memory — confirm against the one at the top of this chapter

## What's next

Chapter 06 — Funnel Analytics & Pipeline Waterfalls. Now that you can join the entities correctly, the next step is computing the funnel conversion, velocity, and waterfall views that boards actually want.
