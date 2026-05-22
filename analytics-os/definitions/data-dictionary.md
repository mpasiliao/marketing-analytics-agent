# Data Dictionary

> **Purpose:** explain what every column in every CSV export means, so the agent (and future you) can write correct queries.

Update this file every time you add a new export or a source system renames a column.

---

## `contacts.csv` (from HubSpot or Salesforce)

| Column | Type | Meaning | Notes |
|---|---|---|---|
| `contact_id` | string | Unique contact ID in source system | HubSpot `vid`, SFDC 18-char ID — pick one and document |
| `email` | string | Primary email | Used for cross-system joins. Lowercase before joining. |
| `account_id` | string | FK to `accounts.csv` | May be null for leads without account association |
| `lifecycle_stage` | string | Current marketing/sales stage | Values: <!-- TODO: list your stages --> |
| `first_mql_date` | datetime | When contact first hit MQL | Null if never an MQL |
| `first_sql_date` | datetime | When contact first hit SQL | Null if never an SQL |
| `created_date` | datetime | When contact was created in CRM | Acquisition date for cohort analysis |
| `source` | string | Original acquisition source | <!-- TODO: your source taxonomy --> |
| `utm_medium` | string | UTM medium of first-touch | Normalize before grouping — see Chapter 04 |

---

## `accounts.csv`

| Column | Type | Meaning | Notes |
|---|---|---|---|
| `account_id` | string | Unique account ID | |
| `company_name` | string | Display name | Use for join only after fuzzy-match — see Chapter 09 |
| `domain` | string | Primary domain | Best join key for external data (intent providers) |
| `tier` | string | Tier-1 / Tier-2 / Untiered | See `accounts/segmentation.md` |
| `industry` | string | | |
| `employee_band` | string | <100, 100-500, 500-5000, 5000+ | Banded, not raw, for stability |

---

## `opportunities.csv`

| Column | Type | Meaning | Notes |
|---|---|---|---|
| `opp_id` | string | Unique opp ID | |
| `account_id` | string | FK to `accounts.csv` | |
| `primary_contact_id` | string | FK to `contacts.csv` | |
| `opp_stage` | string | Current stage | <!-- TODO: your stages, in order --> |
| `created_date` | datetime | Opp creation | |
| `close_date` | datetime | Expected or actual close | |
| `arr` | number | Annual recurring revenue | Pick one of ARR / ACV / TCV and document |
| `is_closed_won` | bool | Helper flag | |
| `is_renewal` | bool | True if this is a renewal opp | Exclude renewals from new-pipeline metrics |

---

## `touchpoints.csv`

| Column | Type | Meaning | Notes |
|---|---|---|---|
| `touchpoint_id` | string | Unique event ID | |
| `contact_id` | string | FK to `contacts.csv` | May be null for anonymous web visits |
| `account_id` | string | FK to `accounts.csv` | Populated post-resolution |
| `timestamp` | datetime | When the touch happened | UTC |
| `channel` | string | <!-- TODO: your channel taxonomy --> | Normalize: organic, paid, email, content, demo, outbound, event |
| `asset` | string | What was engaged with | URL, content title, email subject — context-dependent |
| `weight_hint` | number | Optional: a pre-baked weight | Many engagement scoring models override this |

---

## `stage_history.csv`

> Most CRMs export a separate stage-history file. This is what you join to get transition timestamps.

| Column | Type | Meaning |
|---|---|---|
| `entity_id` | string | The contact_id or opp_id whose stage changed |
| `from_stage` | string | Previous stage |
| `to_stage` | string | New stage |
| `changed_at` | datetime | Transition timestamp |
| `changed_by` | string | User or system |

See Chapter 04 for how to reconstruct stage transitions correctly.

---

## Source system notes

- **HubSpot exports:** column names use snake_case in exports but camelCase in API. We use the export names here.
- **Salesforce exports:** use 18-character IDs to avoid collation issues. Date format is ISO 8601.
- **GA4 exports:** join on `session_id` first, then resolve to `contact_id` via reverse-IP or login event.

Per-source export details live in `analytics-os/sources/`.
