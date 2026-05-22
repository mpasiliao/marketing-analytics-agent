# Engine: DuckDB

> SQL on CSVs without a warehouse. The single most useful tool in this repo.

## Why DuckDB

- **Single-binary install** (`pip install duckdb` or download executable)
- **Reads CSV files directly** as if they were tables — no import step
- **Postgres-flavored SQL** with window functions, CTEs, structs
- **Fast** on multi-GB CSVs without a server

## The pattern this repo uses

```python
import duckdb

con = duckdb.connect()  # in-memory, ephemeral

result = con.execute("""
    SELECT
        DATE_TRUNC('week', first_mql_date) AS week,
        COUNT(*) AS mql_count
    FROM 'analytics-os/data/samples/contacts.csv'
    WHERE first_mql_date IS NOT NULL
    GROUP BY 1
    ORDER BY 1
""").df()

print(result)
```

Note: the CSV path goes *inside* the SQL string. DuckDB scans it on the fly.

## Joining CSVs

```sql
SELECT
    c.email,
    a.company_name,
    a.tier,
    c.lifecycle_stage
FROM 'analytics-os/data/samples/contacts.csv' c
JOIN 'analytics-os/data/samples/accounts.csv' a
  ON c.account_id = a.account_id
WHERE a.tier = 'tier-1'
```

## When to use pandas instead

- **Row-by-row mutation** (DuckDB is set-based)
- **Fuzzy matching** (`rapidfuzz` etc.)
- **Complex string parsing** (regex-heavy work is more readable in Python)
- **Output to non-tabular formats**

The two play well together — DuckDB `.df()` returns a pandas DataFrame.

## Gotchas

- **CSV parsing is forgiving by default.** Use `read_csv_auto('path', header=true, sample_size=-1)` if you hit type inference issues.
- **Datetime columns** sometimes parse as VARCHAR. Cast explicitly: `CAST(col AS TIMESTAMP)`.
- **Quoted column names** with spaces or hyphens use double-quotes: `"first mql date"`.

## Persisting

For repeated analysis, persist clean tables:
```python
con = duckdb.connect('analytics-os/local.duckdb')
con.execute("CREATE OR REPLACE TABLE contacts AS SELECT * FROM 'data/raw/hs_contacts.csv'")
```

The `.duckdb` file is gitignored — keep cleaned tables local.
