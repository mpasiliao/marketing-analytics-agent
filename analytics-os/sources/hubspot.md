# Source: HubSpot

## What we pull from HubSpot

| Export name | Frequency | Format | Local path | Used by |
|---|---|---|---|---|
| Contacts | Weekly (Mondays) | CSV | `data/raw/hs_contacts.csv` | All funnel + attribution work |
| Companies (Accounts) | Weekly | CSV | `data/raw/hs_companies.csv` | Account-engagement, segmentation |
| Deals (Opps) | Weekly | CSV | `data/raw/hs_deals.csv` | Pipeline, attribution, closed-won |
| Deal pipelines + stages | Quarterly | CSV | `data/raw/hs_pipelines.csv` | Funnel stage mapping |
| Form submissions | Weekly | CSV | `data/raw/hs_form_subs.csv` | Lead-creation events |
| Engagements (calls, meetings, emails) | Weekly | CSV | `data/raw/hs_engagements.csv` | Sales touches |

---

## How to export

**Contacts:**
1. Contacts > Contacts > top-right "Export"
2. Properties to include: `vid`, `email`, `firstname`, `lastname`, `company`, `lifecyclestage`, `hs_lifecyclestage_lead_date`, `hs_lifecyclestage_marketingqualifiedlead_date`, `hs_lifecyclestage_salesqualifiedlead_date`, `hs_lifecyclestage_opportunity_date`, `hs_lifecyclestage_customer_date`, `createdate`, `hs_analytics_source`, `hs_analytics_first_touch_converting_campaign`, `hs_analytics_last_touch_converting_campaign`
3. CSV format, UTF-8
4. Save to `data/raw/hs_contacts.csv`

**Deals:**
1. Sales > Deals > top-right "Export"
2. Properties: `hs_object_id`, `dealname`, `dealstage`, `pipeline`, `amount`, `closedate`, `createdate`, `hs_deal_stage_probability`, `associated_companies`, `associated_contacts`, `hs_is_closed_won`, `hs_lastmodifieddate`
3. Include `Deal stage history` if available

---

## Known column quirks

- **`vid` is the contact ID** in exports; the API calls it `id`. Stick with `vid` in our schemas.
- **Lifecycle stage values** are lowercase no-space: `subscriber`, `lead`, `marketingqualifiedlead`, `salesqualifiedlead`, `opportunity`, `customer`, `evangelist`, `other`. Map to your funnel in `definitions/funnel.md`.
- **Stage history isn't in the standard export** — you need to pull it via API or use a connector (Fivetran etc.). Document your choice here.
- **`hs_analytics_source`** uses values like `ORGANIC_SEARCH`, `PAID_SEARCH`, `EMAIL_MARKETING`, `DIRECT_TRAFFIC`, `REFERRALS`, `SOCIAL_MEDIA`, `OFFLINE`. Normalize to your channel taxonomy.
- **Empty values** are sometimes empty string, sometimes `null`, sometimes the literal string `"None"`. Always coerce.

---

## Authentication / access

- Account: <!-- TODO: which HubSpot account -->
- Access requested via: <!-- TODO -->
- Notes: <!-- TODO -->

---

## Refresh cadence

- **Manual:** Mondays at 6am
- **Scheduled:** <!-- TODO: e.g. Zapier task or operator-driven -->

---

## Recent issues

| Date | Issue | Resolution |
|---|---|---|
| | | |
