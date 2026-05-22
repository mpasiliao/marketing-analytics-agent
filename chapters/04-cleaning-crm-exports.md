# Chapter 04 — Cleaning Messy CRM/MA Exports

> **Status:** stub (Phase 1). Full chapter coming in Phase 2.

## The premise

Every B2B marketing analytics project dies on the same things: duplicate contacts, missing account associations, stage histories that aren't actually histories, dates in three different formats, and "lifecycle stage" columns that lie. This chapter is the unsexy survival guide.

## What you'll learn

- Deduping contacts across email aliases (`alice@co.com` vs `alice@co.io` vs `aoneill@co.com`)
- Reconstructing stage transitions from HubSpot/Salesforce histories (the join nobody warns you about)
- Joining web visits to contacts to accounts (the three-hop problem)
- Normalizing UTM data (utm_medium = "Email"/"email"/"EML"/"e-mail")
- Detecting silent breakage (a form stopped firing — your numbers look fine for three weeks)
- A reusable `clean_hubspot_export()` pattern you can adapt

## Prerequisites

- Chapter 03 (pandas + DuckDB basics)

## What's next

Chapter 05 — The B2B Marketing Data Model. The mental model every later chapter uses.
