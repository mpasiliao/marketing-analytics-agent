# Source: Salesforce

## What we pull from Salesforce

| Export name | Frequency | Format | Local path | Used by |
|---|---|---|---|---|
| Leads | Weekly | CSV | `data/raw/sfdc_leads.csv` | Lead/MQL funnel |
| Contacts | Weekly | CSV | `data/raw/sfdc_contacts.csv` | All downstream |
| Accounts | Weekly | CSV | `data/raw/sfdc_accounts.csv` | Account-engagement, segmentation |
| Opportunities | Weekly | CSV | `data/raw/sfdc_opps.csv` | Pipeline, attribution |
| Opportunity history | Weekly | CSV | `data/raw/sfdc_opp_history.csv` | Stage transitions |
| Campaign members | Weekly | CSV | `data/raw/sfdc_campaign_members.csv` | Touchpoints |

---

## How to export

Use Salesforce Reports to schedule weekly emailed exports, or use Data Loader for bulk pulls. Document your method here:

- <!-- TODO: e.g. "Reports > schedule weekly to email, then move to local data/raw/" -->

---

## Known column quirks

- **Always use 18-character IDs**, not 15-character. SFDC has both; 15-char are case-sensitive in joins and will silently break grouping. Force `Convert18` formula in report exports.
- **OpportunityHistory** is the right object for stage transitions. Each row is a stage change.
- **Campaign attribution:** Salesforce default is first-touch via `Campaign__c` on Lead/Contact. We override in our attribution model — see `definitions/attribution.md`.
- **`IsConverted` on Lead** flips when a Lead becomes a Contact. Joining converted leads to contacts uses `ConvertedContactId`.
- **`StageName` values are picklist** — document the exact values you use in `definitions/funnel.md`.

---

## Authentication / access

- Org: <!-- TODO: production / sandbox -->
- Access requested via: <!-- TODO -->
- API enabled: <!-- TODO -->

---

## Refresh cadence

- **Manual:** Mondays at 6am
- **Scheduled:** <!-- TODO -->

---

## Recent issues

| Date | Issue | Resolution |
|---|---|---|
| | | |
