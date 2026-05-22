# Source: GA4 (Google Analytics 4)

## What we pull from GA4

| Export name | Frequency | Format | Local path | Used by |
|---|---|---|---|---|
| Session-level event export | Weekly | CSV (BigQuery export → CSV) | `data/raw/ga4_sessions.csv` | Touchpoints, attribution |
| Page views | Weekly | CSV | `data/raw/ga4_pageviews.csv` | High-intent page detection |
| Conversion events | Weekly | CSV | `data/raw/ga4_conversions.csv` | Form fills, demo requests |

---

## How to export

The cleanest path is **GA4 → BigQuery export → CSV**:
1. Enable BigQuery export in GA4 admin (free for 1M events/day)
2. Query `events_*` tables in BigQuery, filter to relevant event_names
3. Export the result to CSV
4. Drop into `data/raw/`

If you don't have BigQuery, use the GA4 UI:
1. Reports > Explorations > new "Free form"
2. Dimensions: session source/medium/campaign, page location, event name
3. Metrics: sessions, events, conversions
4. Export to CSV (60-day max in UI export)

---

## Known column quirks

- **No PII** — GA4 sessions are anonymous. Resolution to known contacts requires a `user_id` parameter sent at login, or reverse-IP/visitor stitching (less reliable).
- **`source/medium` is concatenated** as `google / cpc`. Split before grouping by channel.
- **Direct visits** often shouldn't count toward attribution from known accounts — see `definitions/attribution.md` exclusions.
- **GA4 events are not sessions** — group by `ga_session_id` to reconstruct sessions, but be aware of cross-day boundaries.
- **GA4 attribution is different** from your CRM's attribution. Use CRM-side attribution for revenue questions, GA4 for traffic and engagement questions.

---

## Authentication / access

- Property ID: <!-- TODO -->
- BigQuery dataset: <!-- TODO -->
- Access requested via: <!-- TODO -->

---

## Refresh cadence

- **Manual:** Weekly
- **Scheduled:** <!-- TODO: e.g. nightly BigQuery → CSV job -->

---

## Recent issues

| Date | Issue | Resolution |
|---|---|---|
| | | |
