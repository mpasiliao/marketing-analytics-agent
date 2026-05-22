# Engine: pandas

> Row-level transformations and CSV cleanup. The complement to DuckDB.

## When to reach for pandas

- Cleaning up messy CSV exports (dedupe, normalize, type coercion)
- Fuzzy matching on company names or emails
- Reshape operations (`melt`, `pivot`, `stack`)
- Datetime arithmetic across rows
- Iterating to build derived columns

## Patterns used in this repo

### Load + inspect

```python
import pandas as pd
df = pd.read_csv("analytics-os/data/samples/contacts.csv", parse_dates=["first_mql_date", "first_sql_date", "created_date"])
df.info()
df.head()
```

### Dedupe contacts by email (lowercased)

```python
df["email_clean"] = df["email"].str.lower().str.strip()
df = df.drop_duplicates(subset="email_clean", keep="first")
```

### Normalize a UTM medium column

```python
medium_map = {
    "Email": "email", "EMAIL": "email", "e-mail": "email", "eml": "email",
    "CPC": "cpc", "Paid Search": "cpc", "ppc": "cpc",
    "Organic": "organic", "ORGANIC": "organic",
}
df["utm_medium_clean"] = df["utm_medium"].str.lower().map(lambda v: medium_map.get(v, v))
```

### Stage transition reconstruction

```python
hist = pd.read_csv("analytics-os/data/samples/stage_history.csv", parse_dates=["changed_at"])
hist = hist.sort_values(["entity_id", "changed_at"])
hist["days_in_prev_stage"] = (
    hist.groupby("entity_id")["changed_at"].diff().dt.total_seconds() / 86400
)
```

## When pandas is the wrong tool

- **Aggregations across millions of rows** — DuckDB is faster and reads CSVs directly
- **Multi-table joins** — DuckDB SQL is more readable
- **Reproducible queries you'll save in `analytics-os/`** — SQL is easier to version-control than pandas chains

## Conventions in this repo

- Always `parse_dates=[...]` at load time. Strings-that-are-dates cause silent bugs.
- Prefer `.assign(col=...)` over inline assignment when chaining.
- Avoid `inplace=True` — it makes the chain unreadable.
- One transformation per line until you're sure the chain is stable.
