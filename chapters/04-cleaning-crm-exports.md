# Chapter 04 — Cleaning Messy CRM/MA Exports

> **Status:** full chapter (Phase 2)

## The premise

Every B2B marketing analytics project dies on the same things: duplicate contacts, mixed-case emails, null values that aren't actually null ("None", "N/A", empty string), stage histories that aren't actually histories, UTM data in seven different cases, and internal employees inflating MQL counts. This is the unsexy survival guide.

By the end of this chapter you'll have a reusable cleaning pattern you adapt per client.

## Run the examples

This chapter operates on `analytics-os/data/samples/contacts_dirty.csv` — a deliberately broken version of the contacts sample. Open it. You'll spot:

- **Email case variation:** `Alice@Northwind.com`, `alice@northwind.com `, `CARLA@globex.io`
- **Duplicate contact IDs:** `c001` and `c001b` are the same person; `c008` appears twice
- **Inconsistent lifecycle stage casing:** `customer`, `Customer`, `LEAD`, `Lead`
- **Null representations:** empty string, `None`, `N/A`
- **Trailing whitespace** on emails
- **UTM medium chaos:** `Organic` / `organic` / `ORGANIC`, `CPC` / `cpc`, `e-mail` / `email`
- **Internal/test rows:** `internal-test@yourcompany.com`, `test@example.com`

These are not contrived. Real client exports have every single one of these problems.

## The cleaning pipeline (overview)

Build the cleaner as a sequence of small, named functions. Each does one thing. Together they form `clean_contacts_export()`:

1. **Load** with explicit null-value list and explicit date parsing
2. **Normalize emails** (lowercase, strip whitespace)
3. **Normalize lifecycle stages** (lowercase, map variants to canonical)
4. **Normalize UTM medium** (mapping table)
5. **Drop internal / test rows** (domain blacklist)
6. **Dedupe by email** (keep most-recent)
7. **Add derived columns** (domain, week_created)
8. **Validate** (assertions on row counts, null rates)

Build it once, save it as a Python module, reuse across clients with light per-client config.

## Step 1: Load with explicit null handling

```python
import pandas as pd

NA_VALUES = ["", "None", "null", "N/A", "n/a", "#N/A", "(none)", "NULL"]

df = pd.read_csv(
    "analytics-os/data/samples/contacts_dirty.csv",
    na_values=NA_VALUES,
    parse_dates=["first_mql_date", "first_sql_date", "created_date"],
)

print(f"Loaded {len(df)} rows")
print(df.isna().sum())
```

If you skip the `na_values` argument, the string `"None"` is treated as a valid string. Your `first_sql_date IS NULL` filters silently miss those rows. The first time this bites you in a real client engagement, you lose a half-day.

## Step 2: Normalize emails

```python
df["email"] = (
    df["email"]
      .astype(str)
      .str.strip()
      .str.lower()
)

# Derive domain for downstream joins and filtering
df["email_domain"] = df["email"].str.split("@").str[-1]
```

Now `Alice@Northwind.com`, `alice@northwind.com `, and `alice@northwind.com` all match.

## Step 3: Normalize lifecycle stages

CRM exports vary in casing. Map to a canonical set:

```python
LIFECYCLE_CANONICAL = {
    "subscriber": "subscriber",
    "lead": "lead",
    "marketingqualifiedlead": "marketingqualifiedlead",
    "mql": "marketingqualifiedlead",                    # client-specific alias
    "salesqualifiedlead": "salesqualifiedlead",
    "sql": "salesqualifiedlead",
    "opportunity": "opportunity",
    "opp": "opportunity",
    "customer": "customer",
    "evangelist": "evangelist",
}

df["lifecycle_stage"] = (
    df["lifecycle_stage"]
      .astype(str)
      .str.strip()
      .str.lower()
      .map(lambda v: LIFECYCLE_CANONICAL.get(v, v))
)
```

The `.map(... .get(v, v))` pattern keeps unknown values untouched rather than nulling them — which is what you want. If a new stage appears next quarter, you'll see it in the output and add it to the map.

## Step 4: Normalize UTM medium

UTM medium is the messiest column in B2B marketing data. Build a mapping:

```python
UTM_MEDIUM_MAP = {
    # email family
    "email": "email", "e-mail": "email", "eml": "email", "newsletter": "email",
    # paid search
    "cpc": "paid_search", "ppc": "paid_search", "paid search": "paid_search", "googlecpc": "paid_search",
    # paid social
    "paid_social": "paid_social", "paid social": "paid_social", "social-paid": "paid_social",
    # organic
    "organic": "organic", "organic search": "organic", "seo": "organic",
    # referral
    "referral": "referral",
    # direct
    "direct": "direct", "(none)": "direct",
    # outbound
    "outbound": "outbound", "sdr": "outbound",
    # test / internal — flag for removal
    "internal": "_internal", "test": "_test",
}

df["utm_medium_clean"] = (
    df["utm_medium"]
      .astype(str)
      .str.strip()
      .str.lower()
      .map(lambda v: UTM_MEDIUM_MAP.get(v, v))
)
```

When you find a value the map doesn't cover, add it. Six months in, the map is the institutional knowledge of how *this client's* marketing team has labeled things — keep it in version control alongside `definitions/data-dictionary.md`.

## Step 5: Drop internal / test rows

```python
INTERNAL_DOMAINS = {"yourcompany.com", "example.com", "test.com", "localhost"}

before = len(df)
df = df[~df["email_domain"].isin(INTERNAL_DOMAINS)]
print(f"Dropped {before - len(df)} internal/test rows")
```

For real clients, the `INTERNAL_DOMAINS` set should include:
- The client's own domains (employees hitting forms)
- Known competitor domains (if you want to exclude them — discuss with the client first)
- Personal email providers (`gmail.com`, `outlook.com`, etc.) — *only* if your ICP rules say B2B-only
- Documented test domains (`example.com`, `test.com`)

Document the chosen list in `analytics-os/sources/<crm>.md` so the next analyst can audit it.

## Step 6: Dedupe by email

```python
# Sort so we keep the row with the *most* information per email
df = df.sort_values(
    by=["email", "first_mql_date", "first_sql_date", "created_date"],
    ascending=[True, False, False, False],  # most recent activity first
    na_position="last",                     # rows with dates come before rows without
)

before = len(df)
df = df.drop_duplicates(subset="email", keep="first")
print(f"Dropped {before - len(df)} duplicate-email rows")
```

The sort matters. If you `drop_duplicates(keep="first")` without sorting, you keep an arbitrary row — which might be the one with null dates, losing the cohort information.

Alternative: keep the row with the **latest activity** by merging columns across duplicates. That's more code; usually not worth it for marketing analytics where dupes are < 5%.

## Step 7: Derive useful columns

```python
df["week_created"] = df["created_date"].dt.to_period("W").apply(lambda p: p.start_time.date() if pd.notna(p) else None)
df["week_mql"]     = df["first_mql_date"].dt.to_period("W").apply(lambda p: p.start_time.date() if pd.notna(p) else None)
df["week_sql"]     = df["first_sql_date"].dt.to_period("W").apply(lambda p: p.start_time.date() if pd.notna(p) else None)
```

Now you can group by week without re-deriving each time.

## Step 8: Validate

End the cleaning function with assertions. These are *expectations* about cleaned data — if they fail, something upstream changed and you need to know:

```python
assert df["email"].is_unique, "emails should be unique after dedup"
assert df["email"].str.contains("@").all(), "all emails should contain @"
assert df["lifecycle_stage"].isin(LIFECYCLE_CANONICAL.values()).all(), \
    f"unexpected lifecycle stages: {set(df['lifecycle_stage']) - set(LIFECYCLE_CANONICAL.values())}"
assert df["utm_medium_clean"].notna().mean() > 0.95, \
    f"utm_medium null rate is {df['utm_medium_clean'].isna().mean():.1%} — too high"
```

When one of these fires after a Monday CSV pull, you immediately know which assumption broke. That's the difference between "weird numbers in the digest" (annoying) and "my cleaner refused to run on today's export" (informative).

## The full pattern

```python
import pandas as pd

NA_VALUES = ["", "None", "null", "N/A", "n/a", "#N/A", "(none)", "NULL"]

LIFECYCLE_CANONICAL = {
    "subscriber": "subscriber",
    "lead": "lead",
    "marketingqualifiedlead": "marketingqualifiedlead", "mql": "marketingqualifiedlead",
    "salesqualifiedlead": "salesqualifiedlead", "sql": "salesqualifiedlead",
    "opportunity": "opportunity", "opp": "opportunity",
    "customer": "customer",
}

UTM_MEDIUM_MAP = {
    "email": "email", "e-mail": "email", "eml": "email",
    "cpc": "paid_search", "ppc": "paid_search", "paid search": "paid_search",
    "paid_social": "paid_social", "paid social": "paid_social",
    "organic": "organic", "organic search": "organic",
    "referral": "referral",
    "direct": "direct",
    "outbound": "outbound",
    "internal": "_internal", "test": "_test",
}

INTERNAL_DOMAINS = {"yourcompany.com", "example.com", "test.com"}


def clean_contacts_export(path: str) -> pd.DataFrame:
    df = pd.read_csv(
        path,
        na_values=NA_VALUES,
        parse_dates=["first_mql_date", "first_sql_date", "created_date"],
    )

    df["email"] = df["email"].astype(str).str.strip().str.lower()
    df["email_domain"] = df["email"].str.split("@").str[-1]

    df["lifecycle_stage"] = (
        df["lifecycle_stage"].astype(str).str.strip().str.lower()
          .map(lambda v: LIFECYCLE_CANONICAL.get(v, v))
    )

    df["utm_medium_clean"] = (
        df["utm_medium"].astype(str).str.strip().str.lower()
          .map(lambda v: UTM_MEDIUM_MAP.get(v, v))
    )

    df = df[~df["email_domain"].isin(INTERNAL_DOMAINS)]

    df = df.sort_values(
        by=["email", "first_mql_date", "first_sql_date", "created_date"],
        ascending=[True, False, False, False],
        na_position="last",
    ).drop_duplicates(subset="email", keep="first")

    df["week_created"] = df["created_date"].dt.to_period("W").apply(lambda p: p.start_time.date() if pd.notna(p) else None)
    df["week_mql"] = df["first_mql_date"].dt.to_period("W").apply(lambda p: p.start_time.date() if pd.notna(p) else None)

    assert df["email"].is_unique
    assert df["email"].str.contains("@").all()

    return df


if __name__ == "__main__":
    df = clean_contacts_export("analytics-os/data/samples/contacts_dirty.csv")
    print(f"Cleaned rows: {len(df)}")
    print(df[["email", "email_domain", "lifecycle_stage", "utm_medium_clean", "week_created"]].head(10))
```

Save this as `analytics-os/engine/clean.py`. Each client gets their own copy because `LIFECYCLE_CANONICAL`, `UTM_MEDIUM_MAP`, and `INTERNAL_DOMAINS` are client-specific.

## Stage history reconstruction

Most CRMs export a separate **stage history** file (`analytics-os/data/samples/stage_history.csv` in this repo). Each row is one transition: entity_id, from_stage, to_stage, changed_at.

To answer "when did contact X first reach MQL?" you have to walk the history:

```python
hist = pd.read_csv(
    "analytics-os/data/samples/stage_history.csv",
    parse_dates=["changed_at"],
)

# First MQL transition per entity
first_mql = (
    hist[hist["to_stage"] == "marketingqualifiedlead"]
      .sort_values("changed_at")
      .drop_duplicates("entity_id", keep="first")
      [["entity_id", "changed_at"]]
      .rename(columns={"changed_at": "first_mql_date_from_history"})
)

print(first_mql)
```

This is more reliable than the `first_mql_date` column in the contacts export, which can be backfilled, edited, or null on contacts who passed through MQL before the field existed. **Trust history files over snapshot fields** when both are available.

For deeper history work (days-in-stage, transition velocity), see Chapter 06.

## Silent breakage detection

The scariest cleaning bug isn't bad data — it's data that *stopped arriving* and you didn't notice. Add a freshness check to your weekly job:

```python
freshness_days = (pd.Timestamp.now(tz="UTC") - df["created_date"].max()).days
assert freshness_days <= 3, f"latest contact is {freshness_days} days old — pipeline broken?"
```

If your weekly digest hasn't produced any new MQLs for 10 days, the form integration probably broke. The assertion catches it on the next run.

## The 3-hop join problem

To go from a web visit to an account, you need: visit → contact resolution → account association. Each step can fail. Document the resolution rate:

```python
visits = pd.read_csv("data/raw/ga4_pageviews.csv")
contacts = pd.read_csv("data/clean/contacts.csv")

# Step 1: resolve visit to contact (e.g., via login event with email)
visits_with_contact = visits.merge(contacts[["email", "contact_id"]], on="email", how="left")
contact_resolution_rate = visits_with_contact["contact_id"].notna().mean()
print(f"visit → contact: {contact_resolution_rate:.1%}")

# Step 2: contact to account (already in the contacts file)
accounts = pd.read_csv("data/clean/accounts.csv")
visits_with_account = visits_with_contact.merge(
    contacts[["contact_id", "account_id"]], on="contact_id", how="left"
)
account_resolution_rate = visits_with_account[visits_with_account["contact_id"].notna()]["account_id"].notna().mean()
print(f"contact → account: {account_resolution_rate:.1%}")
```

In a healthy B2B pipeline, expect roughly:
- 5-20% of total visits resolve to a contact (most are anonymous)
- 80-95% of contact-resolved visits have an account
- So 4-19% of total visits get all the way to an account

If your numbers are dramatically lower, something's broken in contact-resolution or account-association logic.

## Try it

1. Run the full `clean_contacts_export` against `analytics-os/data/samples/contacts_dirty.csv`
2. Compare row count before (16) vs after (~13, after dedup + internal/test removal)
3. Run the same query against the *clean* version `analytics-os/data/samples/contacts.csv` — output should be near-identical (the dirty version is meant to clean back to the clean shape)
4. Modify `LIFECYCLE_CANONICAL` to map an alias for the client's terminology
5. Add a domain to `INTERNAL_DOMAINS` and re-run — see the row count drop

## What's next

Chapter 05 — The B2B Marketing Data Model. Now that you can clean a single export, the next problem is reasoning about how leads, contacts, accounts, opps, and touchpoints relate. Get the model wrong and your funnel math is wrong.
