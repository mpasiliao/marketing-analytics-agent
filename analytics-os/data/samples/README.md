# Sample CSVs

Tiny, fictional, safe-to-commit datasets used by chapters and starters.

| File | Rows | Purpose |
|---|---|---|
| `contacts.csv` | 12 | Sample contacts spanning all funnel stages |
| `accounts.csv` | 7 | Sample accounts across tiers and industries |
| `opportunities.csv` | 6 | Sample opps including a Closed Lost |
| `touchpoints.csv` | 20 | Sample marketing/sales touches with channels and weights |
| `stage_history.csv` | 24 | Sample stage transitions for both contacts and opps |
| `contacts_dirty.csv` | 16 | Deliberately messy version of contacts.csv (mixed case, duplicates, "None"/"N/A", internal/test rows). Used by Chapter 04 cleaning examples. |

## Companies are fictional

All company names (Northwind, Globex, Initech, Hooli, Umbrella, Aperture, Stark) are stock fictional brands. Any resemblance to real B2B SaaS companies is coincidental — and intentional, to keep examples copyright-clean.

## How to use

Most chapters and starters point at these files by default. To run against your real data:
- Drop your real exports into `data/raw/`
- Update the chapter or starter to read from there instead

## Adding a sample

If a future chapter needs a new shape of CSV (e.g. `intent_signals.csv`), add it here, keep it ≤20 rows, and update this README.
