# Chapter 14 — Automating Weekly Board-Ready Digests

> **Status:** full chapter (Phase 2)

## The premise

Combine Chapters 06, 07, 11, and 13 into a single cron job: every Monday at 7am, pull the week's CSV exports, compute funnel + attribution + anomalies, generate a narrative, and email it to the client's CMO. This is the chapter where the repo starts saving you 2-3 hours per week per client.

By the end you'll have the full pipeline scripted, scheduled, and shippable. The `starters/weekly-digest/` project (Phase 3) is the operational version of this chapter.

## The pipeline shape

```
Monday 7am
   ↓
1. Pull latest CSVs           (data/raw/ — manual or automated)
   ↓
2. Run cleaning pipeline      (Chapter 04)
   ↓
3. Compute weekly metrics     (Chapters 06, 07, 11)
   ↓
4. Generate narrative         (Chapter 13)
   ↓
5. Save to reports/active/
   ↓
6. (Preview mode) Pause for analyst approval
   ↓
7. Send via email             (SMTP / Postmark / Resend)
```

The preview pause matters. The first 4-6 weeks, you don't auto-send. You generate, eyeball, adjust prompt if needed, then manually approve. After confidence, drop the preview step and run end-to-end.

## The orchestrator

```python
# starters/weekly-digest/generate.py
"""
Weekly digest pipeline. Runs Monday 7am via cron/launchd.
Usage:
    python generate.py                  # generate + save to disk
    python generate.py --send           # also email
    python generate.py --send --force   # send without manual review
"""
import argparse
import logging
import sys
from datetime import date
from pathlib import Path

import pandas as pd

from compute_metrics import compute_weekly_metrics
from narrate import narrate_with_validation
from canary import run_canary
from send import send_email

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("weekly-digest")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--send", action="store_true", help="Send the digest via email")
    parser.add_argument("--force", action="store_true", help="Skip manual approval prompt")
    args = parser.parse_args()

    week_of = date.today()
    output_path = Path(f"analytics-os/reports/active/weekly-digest-{week_of.isoformat()}.md")

    log.info("Step 1: Compute weekly metrics")
    metrics_table = compute_weekly_metrics()

    log.info("Step 2: Check anomalies")
    anomalies = run_canary()

    log.info("Step 3: Generate narrative")
    narrative = narrate_with_validation(metrics_table, anomalies=anomalies)

    log.info(f"Step 4: Save to {output_path}")
    output_path.write_text(narrative)

    if args.send:
        if not args.force:
            print("\n=== PREVIEW ===\n")
            print(narrative)
            print("\n=== END PREVIEW ===\n")
            response = input("Send this digest? [y/N]: ").strip().lower()
            if response != "y":
                log.info("Aborted by analyst")
                return
        log.info("Step 5: Email digest")
        send_email(
            subject=f"Marketing Weekly — {week_of.isoformat()}",
            body=narrative,
            to=load_config()["recipients"],
        )

    log.info("Done.")


if __name__ == "__main__":
    main()
```

## `compute_metrics.py` — the metric table builder

Aggregates everything the narrator needs into one DataFrame:

```python
import duckdb
import pandas as pd
from datetime import date, timedelta

def compute_weekly_metrics() -> pd.DataFrame:
    this_week_start = date.today() - timedelta(days=date.today().weekday())
    prior_week_start = this_week_start - timedelta(weeks=1)

    return duckdb.sql(f"""
        WITH this_week AS (
            SELECT
                COUNT(*) FILTER (WHERE first_mql_date >= DATE '{this_week_start}') AS mqls,
                COUNT(*) FILTER (WHERE first_sql_date >= DATE '{this_week_start}') AS sqls
            FROM 'analytics-os/data/clean/contacts.csv'
        ),
        prior_week AS (
            SELECT
                COUNT(*) FILTER (WHERE first_mql_date >= DATE '{prior_week_start}' AND first_mql_date < DATE '{this_week_start}') AS mqls,
                COUNT(*) FILTER (WHERE first_sql_date >= DATE '{prior_week_start}' AND first_sql_date < DATE '{this_week_start}') AS sqls
            FROM 'analytics-os/data/clean/contacts.csv'
        ),
        opps_this_week AS (
            SELECT SUM(arr) AS pipeline_created
            FROM 'analytics-os/data/clean/opportunities.csv'
            WHERE created_date >= DATE '{this_week_start}'
        ),
        cw_this_week AS (
            SELECT SUM(arr) AS closed_won_arr
            FROM 'analytics-os/data/clean/opportunities.csv'
            WHERE is_closed_won AND close_date >= DATE '{this_week_start}'
        )
        SELECT 'MQLs' AS metric, this_week.mqls::INT AS this_week, prior_week.mqls::INT AS prior_week
        FROM this_week, prior_week
        UNION ALL
        SELECT 'SQLs', this_week.sqls::INT, prior_week.sqls::INT
        FROM this_week, prior_week
        UNION ALL
        SELECT 'Pipeline Created (ARR)', opps_this_week.pipeline_created::INT, NULL
        FROM opps_this_week
        UNION ALL
        SELECT 'Closed Won (ARR)', cw_this_week.closed_won_arr::INT, NULL
        FROM cw_this_week
    """).df()
```

## `send.py` — email delivery

Three providers, ranked by analyst-friendliness:

### Resend (recommended)

```python
import os
import requests

def send_email(subject: str, body: str, to: list[str]):
    api_key = os.environ["RESEND_API_KEY"]
    response = requests.post(
        "https://api.resend.com/emails",
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "from": "analytics@yourdomain.com",
            "to": to,
            "subject": subject,
            "text": body,
        },
    )
    response.raise_for_status()
    return response.json()
```

Resend's API is the simplest. Markdown-friendly (use the `html` field if you want rendering).

### Postmark

Similar shape, similar reliability. Use if the client is already on Postmark.

### SMTP via `smtplib` (Python stdlib)

```python
import smtplib
from email.mime.text import MIMEText

def send_email_smtp(subject, body, to: list[str]):
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = "analytics@yourdomain.com"
    msg["To"] = ", ".join(to)

    with smtplib.SMTP_SSL("smtp.example.com", 465) as server:
        server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        server.send_message(msg)
```

No external dependency, more fiddly. Use if the client's IT requires their own SMTP server.

## Scheduling

### macOS — `launchd`

Create `~/Library/LaunchAgents/com.analytics.weekly-digest.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.analytics.weekly-digest</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/local/bin/python3</string>
        <string>/Users/you/clients/acme-corp/starters/weekly-digest/generate.py</string>
        <string>--send</string>
        <string>--force</string>
    </array>
    <key>StartCalendarInterval</key>
    <dict>
        <key>Weekday</key>
        <integer>1</integer>
        <key>Hour</key>
        <integer>7</integer>
        <key>Minute</key>
        <integer>0</integer>
    </dict>
    <key>WorkingDirectory</key>
    <string>/Users/you/clients/acme-corp</string>
    <key>StandardErrorPath</key>
    <string>/Users/you/clients/acme-corp/analytics-os/reports/active/digest-err.log</string>
    <key>StandardOutPath</key>
    <string>/Users/you/clients/acme-corp/analytics-os/reports/active/digest-out.log</string>
</dict>
</plist>
```

Load:
```bash
launchctl load ~/Library/LaunchAgents/com.analytics.weekly-digest.plist
```

### Linux — `cron`

```bash
# crontab -e
0 7 * * 1 cd /home/you/clients/acme-corp && /usr/bin/python3 starters/weekly-digest/generate.py --send --force >> analytics-os/reports/active/digest-cron.log 2>&1
```

### Don't use Windows Task Scheduler

For embedded analyst work, do not run scheduled digests from Windows machines. The DST handling, path quoting, and authentication issues will burn you. Use a Linux server or macOS.

## Failure handling

A scheduled job that fails silently is worse than one that doesn't run. Defensive patterns:

### 1. Health-check the inputs first

```python
def health_check_inputs():
    required_files = [
        "analytics-os/data/clean/contacts.csv",
        "analytics-os/data/clean/opportunities.csv",
    ]
    for f in required_files:
        if not Path(f).exists():
            raise FileNotFoundError(f"Missing required input: {f}")
        if Path(f).stat().st_mtime < (time.time() - 7 * 86400):
            log.warning(f"{f} is more than 7 days old — exports may have stopped")
```

### 2. Alert on failure

If the job throws, send an error notification:

```python
try:
    main()
except Exception as e:
    log.exception("Pipeline failed")
    send_email(
        subject="⚠ Weekly digest pipeline FAILED",
        body=f"Error: {e}\n\nCheck logs in analytics-os/reports/active/digest-err.log",
        to=["analyst@yourdomain.com"],
    )
    sys.exit(1)
```

### 3. Lock files (avoid double-runs)

```python
from pathlib import Path

LOCK = Path("/tmp/weekly-digest.lock")
if LOCK.exists():
    log.error("Another instance is running. Exiting.")
    sys.exit(1)
try:
    LOCK.touch()
    main()
finally:
    LOCK.unlink(missing_ok=True)
```

Especially important on cron, where overlapping runs can corrupt outputs.

## The "preview week" rollout

Don't auto-send from day one. Recommended rollout:

| Week | Mode | What you do |
|---|---|---|
| 1 | Manual only | Run `generate.py`, eyeball, adjust prompts |
| 2 | Manual only | Run again, see consistency. Tune voice. |
| 3 | Preview + manual approval | `--send` flag, but approve each one |
| 4-5 | Preview + approval | Build confidence |
| 6+ | `--send --force` from scheduler | Trust the system |

If the narrative ever produces something you wouldn't have sent, roll back to manual approval until you've fixed the root cause.

## Make the digest readable

A few formatting habits that help executives skim:

```markdown
# Marketing Weekly — 2026-05-18

> Pipeline created: $87K | Closed-won: $48K | MQLs: 312 (+8% WoW)

## Headline

MQL volume held steady at 312 this week. The story is the **paid-search drop**
that started Thursday — see anomalies below.

## The numbers

- **MQLs:** 312 (+8% WoW, -12% YoY)
- **SQLs:** 84 (+22% WoW)
- **Pipeline created:** $87K — second-highest week this quarter
- **Closed-won:** $48K from 2 deals; both tier-1 accounts

## Anomalies

- Paid-search sessions dropped to 412 on Thursday (baseline 980, z=-3.1). Confirmed:
  campaign budget cap hit early due to bid changes. Restored Friday.

## What we're watching next week

- Whether the paid-search restore recovers MQL volume to baseline by Friday
- Tier-1 account engagement scores — three accounts heating up per the scoring engine
```

The TL;DR header block at the top is what most executives actually read. Make sure it's accurate even if they skip the rest.

## When automation is the wrong call

Don't automate when:
- The client engagement is < 4 weeks (not worth the setup time)
- The narrative quality requires per-week manual judgment (e.g., during a major launch)
- The CMO prefers to receive a Slack message, not an email — adjust delivery
- The data sources are too unreliable for unsupervised runs

For most weekly-retainer engagements, automation pays back in 2-3 weeks.

## Try it

1. Build `compute_weekly_metrics()` against the sample CSVs (you'll need to fudge "current date" since the samples span 2025-2026)
2. Wire it into a minimal `generate.py` that calls Chapter 13's `narrate_with_validation`
3. Run end-to-end with `--send` removed — confirm the markdown digest gets saved
4. Add SMTP or Resend integration. Send to your own email first.
5. Schedule via launchd or cron. Verify it fires on the next Monday.

## What's next

Chapter 15 — Putting It Together. A full worked example: spin up a fictional client's `analytics-os/`, walk through every chapter, ship a Monday digest. The synthesis chapter.
