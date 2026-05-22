# Chapter 14 — Automating Weekly Board-Ready Digests

> **Status:** stub (Phase 1). Full chapter coming in Phase 2.

## The premise

Combine Chapters 06, 07, 11, and 13 into a single cron job: every Monday at 7am, pull the week's CSV exports, compute funnel + attribution + anomalies, generate a narrative, and email it to your CMO. This is the chapter where the repo starts saving you real time.

## What you'll learn

- The `weekly-digest/` starter walkthrough
- macOS `launchd` and Linux `cron` for scheduling
- Email sending via SMTP, Postmark, or Resend
- Failure-handling: what to do when an export is missing or malformed
- The "preview mode" pattern: generate the digest to disk first, send only on confirm

This chapter pairs with the `starters/weekly-digest/` project.

## Prerequisites

- Chapter 13 (narrative generation)
- A weekly reporting need

## What's next

Chapter 15 — Putting It Together.
