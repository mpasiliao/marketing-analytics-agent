# Chapter 03 — The CSV-First Stack

> **Status:** full chapter (Phase 2)

## The premise

Every B2B marketing tool — HubSpot, Salesforce, Marketo, Pardot, GA4, LinkedIn Ads, 6sense, G2 — exports CSVs. That's the universal interchange format. With **pandas** for row-level work, **DuckDB** for SQL-shaped questions, and **Claude** to drive both, you have an analytics stack that runs on your laptop in five minutes. No OAuth flows, no warehouse credentials, no BI tool to provision.

This chapter sets up that stack and runs a real analysis against the committed sample CSVs by the end.

## Why CSV-first beats every alternative for embedded analysts

Consider the typical alternatives for a new client engagement:

| Approach | Time to first analysis | Per-client cost | Portability |
|---|---|---|---|
| Set up Snowflake + dbt + Fivetran | 2-4 weeks | $$$ | Locked to that stack |
| Build OAuth integrations | 3-5 days | Free | Custom code per system |
| Wait for client's BI team | Weeks-months | Political cost | They own the answers |
| **CSV exports + DuckDB + Python** | **30 minutes** | **Free** | **Universal** |

The trade-off you make: CSV exports are batch, not real-time. For weekly marketing analytics, that's exactly the right cadence. For real-time anomaly alerts on a $50M ad budget — graduate to a real pipeline.

## Setup

### Python

Install Python 3.10 or later. On macOS, use [uv](https://github.com/astral-sh/uv) (recommended) or the standard installer:

```bash
# uv (recommended)
curl -LsSf https://astral.sh/uv/install.sh | sh
uv python install 3.12

# or standard installer
brew install python@3.12
```

On Windows, use the Python.org installer or `winget install Python.Python.3.12`.

Verify:
```bash
python --version  # 3.10+ required
```

### Dependencies

From the client repo root:

```bash
# Using uv (creates a .venv automatically)
uv add pandas duckdb streamlit

# Or with pip
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install pandas duckdb streamlit
```

That's it. Three packages, no compilation, no databases to install. DuckDB ships as a single binary inside the Python package.

### Verify

```python
import pandas as pd
import duckdb

print(f"pandas: {pd.__version__}")
print(f"duckdb: {duckdb.__version__}")
print(duckdb.sql("SELECT 'hello, csv-first' AS message").df())
```

If that prints a one-row table with `hello, csv-first`, you're good.

## The DuckDB-querying-CSVs pattern

This is the single most useful thing in the stack. DuckDB reads CSVs **as if they were tables** — no import step:

```python
import duckdb

result = duckdb.sql("""
    SELECT
        lifecycle_stage,
        COUNT(*) AS contact_count
    FROM 'analytics-os/data/samples/contacts.csv'
    GROUP BY lifecycle_stage
    ORDER BY contact_count DESC
""").df()

print(result)
```

Run against the committed sample:

```
        lifecycle_stage  contact_count
0  marketingqualifiedlead              4
1               customer              2
2     salesqualifiedlead              2
3            opportunity              2
4                   lead              2
```

Notice three things:
- The CSV path is *inside* the SQL string
- No `CREATE TABLE` — DuckDB infers the schema on the fly
- `.df()` returns a pandas DataFrame, so you can mix paradigms

### Joining CSVs is just SQL

```python
duckdb.sql("""
    SELECT
        a.tier,
        COUNT(DISTINCT c.contact_id) AS contacts
    FROM 'analytics-os/data/samples/contacts.csv' c
    JOIN 'analytics-os/data/samples/accounts.csv' a USING (account_id)
    GROUP BY a.tier
    ORDER BY contacts DESC
""").df()
```

Output against samples:

```
        tier  contacts
0     tier-1         5
1     tier-2         5
2   untiered         2
```

You just joined two CSVs as if they were warehouse tables, with one line of code.

## When to use pandas instead

DuckDB is great for set-based work — counts, joins, group-bys, window functions. pandas is better for:

- **Row-by-row mutation** ("for each contact, look up the company's domain and normalize it")
- **Fuzzy matching** (e.g., "Acme Inc" vs "Acme, Inc." vs "Acme Incorporated")
- **Complex string parsing** (regex-heavy URL cleanup)
- **Reshape operations** (`melt`, `pivot`, `stack`)
- **Datetime arithmetic across rows** (days-in-stage, time-to-conversion)

Example: load + clean a contacts export:

```python
import pandas as pd

df = pd.read_csv(
    "analytics-os/data/samples/contacts.csv",
    parse_dates=["first_mql_date", "first_sql_date", "created_date"],
)

# Normalize emails (lowercase + strip whitespace)
df["email"] = df["email"].str.lower().str.strip()

# Derive a domain column for join keys
df["domain"] = df["email"].str.split("@").str[-1]

print(df[["contact_id", "email", "domain", "lifecycle_stage"]].head())
```

You'll mix the two paradigms freely. A typical pattern: pandas to clean a CSV, write it back to disk, then DuckDB to query the cleaned version.

## The agent loop

Here's what working with Claude Code on this stack feels like in practice:

1. **Drop a fresh CSV** into `analytics-os/data/raw/hs_contacts.csv`
2. **Describe the schema** to the agent: "I just dropped a new HubSpot contacts export. Run a schema check — column names, types, row count, null counts on key columns."
3. **The agent runs** a small DuckDB query like:
   ```python
   duckdb.sql("SELECT * FROM 'analytics-os/data/raw/hs_contacts.csv' LIMIT 0").df().dtypes
   duckdb.sql("SELECT COUNT(*), COUNT(DISTINCT email) FROM 'analytics-os/data/raw/hs_contacts.csv'").df()
   ```
4. **You ask the analytical question** — "How many MQLs per week last month?"
5. **The agent reads `analytics-os/definitions/metrics.md`** to get the MQL criterion (per Chapter 02), writes the right query, runs it, shows you the result.

The agent doesn't need to know everything upfront. It explores the CSV, references the definitions, writes incremental queries. Your job is to validate, iterate, and lock in the patterns that work.

## Persisting to a DuckDB file

For repeated analysis on the same client, persist your cleaned tables:

```python
con = duckdb.connect("analytics-os/local.duckdb")
con.execute("""
    CREATE OR REPLACE TABLE contacts_clean AS
    SELECT *
    FROM read_csv_auto('analytics-os/data/raw/hs_contacts.csv', sample_size=-1)
    WHERE email NOT LIKE '%@yourcompany.com'
""")
```

Then later:

```python
con = duckdb.connect("analytics-os/local.duckdb", read_only=True)
con.execute("SELECT COUNT(*) FROM contacts_clean").df()
```

`.duckdb` files are gitignored by default (see the repo's `.gitignore`). Keep cleaned tables local to the analyst's machine; never commit client data.

## Gotchas

### Type inference

DuckDB's CSV auto-detection is usually right, but on borderline cases it picks `VARCHAR` defensively. Force types when needed:

```sql
SELECT *
FROM read_csv_auto(
    'data/raw/hs_contacts.csv',
    sample_size=-1,
    columns={'arr': 'DOUBLE', 'close_date': 'TIMESTAMP'}
)
```

Use `sample_size=-1` to scan the whole file when types matter — the default samples the first 20k rows and can mis-infer types on late surprises.

### Quoted column names

If column names have spaces, hyphens, or special characters, use double-quotes:

```sql
SELECT "First MQL Date", "Lifecycle Stage"
FROM 'data/raw/messy_export.csv'
```

Better: rename columns to snake_case immediately on load (a pandas one-liner: `df.columns = df.columns.str.lower().str.replace(' ', '_')`).

### NULL vs empty string vs literal "None"

CRM exports use all three. Coerce on load:

```python
df = pd.read_csv("...", na_values=["", "None", "null", "N/A", "#N/A"])
```

### Date parsing across systems

HubSpot exports timestamps as `2026-04-15 14:22:00 UTC` (with `UTC` literal at the end). Salesforce uses `2026-04-15T14:22:00.000+0000`. GA4 uses Unix epochs in microseconds. Always parse explicitly:

```python
df["first_mql_date"] = pd.to_datetime(df["first_mql_date"], errors="coerce", utc=True)
```

## When to graduate the stack

This stack handles roughly:
- ≤ 10M-row CSVs comfortably on a modern laptop
- ≤ 50GB total client data
- Weekly-or-slower analytical cadence

When you cross those thresholds, the client probably needs:
- A real warehouse (Snowflake, BigQuery, Postgres)
- dbt for transformations
- A scheduled ETL pipeline (Airbyte, Fivetran)
- A BI tool for stakeholder-facing dashboards

Your `analytics-os/definitions/` files translate cleanly to dbt model docs and a semantic layer when that day comes. The workspace doesn't die — it becomes the spec for the next layer.

## Try it

1. Open the repo in Claude Code
2. Run the schema-check query from the "agent loop" section against `analytics-os/data/samples/contacts.csv`
3. Ask the agent: *"Join contacts, accounts, and opportunities by their FK columns. Group by account tier and count Closed Won opps."*
4. Compare to the expected output — there's exactly one Closed Won opp in the samples, on a tier-1 account

## What's next

Chapter 04 — Cleaning Messy CRM/MA Exports. Now that you can query CSVs, the next problem is that they're full of duplicates, mixed-case emails, malformed UTMs, and stage histories that lie. The unsexy chapter that saves projects.
