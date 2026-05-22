# Chapter 11 — Anomaly Detection for Marketing Metrics

> **Status:** full chapter (Phase 2)

## The premise

Marketing breakage is silent. A form integration dies, paid spend gets paused without notification, GA4 starts mis-attributing, a CRM field gets renamed in a migration — and you don't find out for three weeks, in a board prep meeting, when someone asks "wait, why did MQLs drop?"

This chapter builds the lightweight statistical detection that catches these the day they happen. No ML. No model. Just rolling baselines, z-scores, and Slack/email alerts.

By the end you'll have a `marketing-canary.py` script you run nightly that detects 90% of real breakage with 10% of the complexity of "real" anomaly detection systems.

## What "anomaly" means in marketing analytics

Three distinct things people call "anomalies":

1. **Instrumentation failure** — the data stopped arriving correctly. (Most common; usually catchable.)
2. **Real shift** — the underlying funnel actually changed. (Rare; needs diagnosis, not just an alert.)
3. **Definition drift** — somebody changed an MQL rule and didn't tell you. (Catchable via `log.md`.)

**The anomaly detector's job is to flag #1 fast and #2 visibly.** #3 is caught by the audit log, not the detector.

Conflating these creates noise. Build the detector to discriminate.

## The 80% solution: rolling z-score

For each metric, compute a rolling baseline (mean + std over a trailing window), then flag points more than N standard deviations from baseline.

```python
import pandas as pd
import numpy as np

def detect_anomalies(
    series: pd.Series,         # indexed by date, the metric value per day/week
    window: int = 28,          # baseline window: 28 days = 4 weeks
    threshold: float = 2.5,    # std-devs to flag
    min_baseline_points: int = 14,
) -> pd.DataFrame:
    """Returns rows where the current value is > `threshold` stddevs from rolling baseline."""
    rolling_mean = series.rolling(window=window, min_periods=min_baseline_points).mean()
    rolling_std  = series.rolling(window=window, min_periods=min_baseline_points).std()
    z_score = (series - rolling_mean) / rolling_std

    result = pd.DataFrame({
        "value": series,
        "baseline_mean": rolling_mean,
        "baseline_std": rolling_std,
        "z_score": z_score,
        "is_anomaly": z_score.abs() > threshold,
        "direction": np.where(z_score > 0, "spike", "drop"),
    })
    return result[result["is_anomaly"]]
```

That's the whole core algorithm. Tune `window` and `threshold` per metric.

## Threshold tuning

- **`threshold = 2.0`:** alerts ~5% of normal days. Too noisy for most cases.
- **`threshold = 2.5`:** alerts ~1% of normal days. Good default.
- **`threshold = 3.0`:** alerts ~0.3% of normal days. Use for high-volume metrics where small relative changes are still meaningful.

For low-volume metrics (e.g., closed-won deals per week — small client might have 2–5 per week), z-scores get noisy. Two options:
- Use a longer window (12 weeks) and higher threshold (3.0)
- Switch to absolute-difference thresholds ("alert if WoW change > 50%")

## Seasonal-aware methods

Z-score assumes the metric has no seasonality. False for many marketing metrics:

- **Day-of-week:** Tuesday demos vs Saturday demos differ 5–10x
- **Week-of-month:** end-of-quarter pushes inflate closed-won
- **Holidays:** US Thanksgiving week is dead for B2B

Adjust:

### Day-of-week normalization

```python
def detect_with_dow(series: pd.Series, threshold: float = 2.5) -> pd.DataFrame:
    df = series.to_frame("value").reset_index()
    df["dow"] = df["date"].dt.dayofweek

    # Baseline per day-of-week
    df["baseline_mean"] = df.groupby("dow")["value"].transform(
        lambda s: s.shift(1).rolling(8, min_periods=4).mean()
    )
    df["baseline_std"] = df.groupby("dow")["value"].transform(
        lambda s: s.shift(1).rolling(8, min_periods=4).std()
    )
    df["z_score"] = (df["value"] - df["baseline_mean"]) / df["baseline_std"]
    df["is_anomaly"] = df["z_score"].abs() > threshold
    return df[df["is_anomaly"]]
```

This compares each Tuesday only to the previous 8 Tuesdays. Catches a "Tuesday spike" that wouldn't be visible against the all-day baseline.

For weekly-resolution metrics (most marketing reporting), day-of-week doesn't apply. Just use the plain rolling z-score on the weekly series.

### Holiday handling

Maintain a `holidays.csv` per client (US federal + their company-specific). Mask those dates from the anomaly window:

```python
holidays = pd.read_csv("analytics-os/data/holidays.csv", parse_dates=["date"])
series_for_baseline = series[~series.index.isin(holidays["date"])]
```

## What to monitor

The starter set, per client:

| Metric | Frequency | Why it matters |
|---|---|---|
| Daily MQL count | Daily | Form fills / lead-creation pipeline health |
| Weekly SQL count | Weekly | SDR pipeline + qualification rate |
| Weekly closed-won ARR | Weekly | Top-line revenue signal |
| Daily web sessions | Daily | Traffic anomalies (tracking break, ad pause) |
| Weekly opps created | Weekly | Pipeline coverage |
| Weekly account engagement scores (avg / max) | Weekly | ABM signal health |

Don't monitor *everything*. 6 well-chosen series with z-score alerts beat 30 over-thresholded series everyone ignores.

## Direction matters

A *drop* in MQL count is bad. A *spike* in MQL count is... maybe good? Maybe a bot? You want to know either way, but the response differs.

```python
df["alert_severity"] = np.where(
    df["direction"] == "drop", "high",     # always investigate drops
    np.where(df["z_score"] > 4.0, "high",  # spikes only if very large
             "info")
)
```

Drops: always alert. Spikes: alert only if extreme (could be a bot attack, a campaign suddenly working, or a definition change).

## The full `marketing-canary.py`

```python
"""
Marketing canary — nightly anomaly check.
Reads metric series from CSV exports, applies rolling z-score detection,
sends alerts when thresholds breach.

Usage:
    python marketing-canary.py
"""
import pandas as pd
import numpy as np
from pathlib import Path
import duckdb

ANALYTICS_OS = Path("analytics-os")

METRICS_TO_MONITOR = {
    "daily_mqls": {
        "query": """
            SELECT DATE_TRUNC('day', first_mql_date) AS date, COUNT(*) AS value
            FROM 'analytics-os/data/clean/contacts.csv'
            WHERE first_mql_date >= CURRENT_DATE - INTERVAL 90 DAY
            GROUP BY 1 ORDER BY 1
        """,
        "window": 28, "threshold": 2.5, "freq": "daily",
    },
    "weekly_closed_won_arr": {
        "query": """
            SELECT DATE_TRUNC('week', close_date) AS date, SUM(arr) AS value
            FROM 'analytics-os/data/clean/opportunities.csv'
            WHERE is_closed_won AND close_date >= CURRENT_DATE - INTERVAL 180 DAY
            GROUP BY 1 ORDER BY 1
        """,
        "window": 12, "threshold": 2.5, "freq": "weekly",
    },
}


def detect(series: pd.Series, window: int, threshold: float) -> pd.DataFrame:
    rolling_mean = series.shift(1).rolling(window=window, min_periods=max(window // 2, 7)).mean()
    rolling_std  = series.shift(1).rolling(window=window, min_periods=max(window // 2, 7)).std()
    z = (series - rolling_mean) / rolling_std
    return pd.DataFrame({
        "value": series, "baseline": rolling_mean, "std": rolling_std,
        "z_score": z, "is_anomaly": z.abs() > threshold,
        "direction": np.where(z > 0, "spike", "drop"),
    })


def run_canary():
    findings = []
    for name, spec in METRICS_TO_MONITOR.items():
        result = duckdb.sql(spec["query"]).df()
        if result.empty:
            findings.append({"metric": name, "issue": "no data returned"})
            continue
        series = result.set_index("date")["value"]
        anomalies = detect(series, spec["window"], spec["threshold"])
        recent_anomaly = anomalies.iloc[-1] if not anomalies.empty and anomalies.iloc[-1]["is_anomaly"] else None
        if recent_anomaly is not None:
            findings.append({
                "metric": name,
                "date": recent_anomaly.name,
                "value": recent_anomaly["value"],
                "baseline": recent_anomaly["baseline"],
                "z_score": recent_anomaly["z_score"],
                "direction": recent_anomaly["direction"],
            })
    return findings


def format_alert(findings: list[dict]) -> str:
    if not findings:
        return "✓ All metrics within baseline."
    lines = ["⚠ Anomaly detected:"]
    for f in findings:
        lines.append(
            f"  - {f['metric']}: {f['value']:.0f} on {f['date'].date()} "
            f"(baseline {f['baseline']:.0f}, z={f['z_score']:+.1f}, {f['direction']})"
        )
    return "\n".join(lines)


if __name__ == "__main__":
    findings = run_canary()
    msg = format_alert(findings)
    print(msg)
    # Optional: send to Slack/email
    # if findings: send_to_slack(msg)
```

Save as `analytics-os/engine/marketing-canary.py`. Schedule via launchd (macOS) or cron (Linux) to run nightly.

## Alerting

Three reasonable destinations:

### 1. Slack webhook

```python
import requests
SLACK_URL = "https://hooks.slack.com/services/..."
requests.post(SLACK_URL, json={"text": msg})
```

Simplest. Lives in #marketing-analytics or similar.

### 2. Email via SMTP / Postmark / Resend

For non-Slack clients. One alert email per detection run, summarizing findings.

### 3. File on disk

```python
Path("analytics-os/reports/active/canary-log.md").write_text(msg)
```

Lowest tech. The analyst reads it Monday morning before generating the weekly digest.

Pick based on the client's communication style. Don't over-engineer — anomaly detection is plumbing, not a product.

## False positives are real

The cost of false positives is *trust*. If the canary cries wolf 3 times and is wrong, sales stops opening the alerts.

Tactics:
- Start with high thresholds (3.0). Lower as you build confidence.
- Add a "warmup" period — don't alert until the canary has 14 days of clean baseline
- Quiet during known events: holidays, planned campaign launches, system migrations
- Include direction in the message — "drop" alerts get investigated, "spike" alerts get triaged

Track every alert in `analytics-os/reports/active/anomaly-log.md`:

```markdown
## 2026-05-20 — Daily MQL count dropped

**Detection:** 12 MQLs vs baseline of 38 (z=-2.8)
**Resolution:** Confirmed — Friday before US Memorial Day weekend. Expected dip. Closed as instrumentation-normal, no action.
**Logged by:** Maria Chen (embedded analyst)
```

After 8–12 weeks of logged alerts, you have a feel for what's actionable vs noise. Calibrate.

## Connecting to the weekly digest

The anomaly check is upstream of the weekly digest (Chapter 14). The digest narrates the week, so it should *include* anomaly findings:

```
## Week of 2026-05-18

**Headline:** MQL volume dropped 18% WoW driven by paid channel pause on Tue.

**Anomalies detected this week:**
- Paid-channel sessions dropped to 412 (baseline 980, z=-3.1) on 2026-05-21. Confirmed: Tuesday campaign budget cap was hit.
- All other metrics within baseline.
```

The digest narrator (Chapter 13) reads `anomaly-log.md` and integrates findings into the prose.

## When to graduate to "real" anomaly detection

This z-score approach handles ~90% of B2B marketing canary needs. Graduate when:

- You have multi-modal data (multiple peaks per week per metric) — needs Prophet or similar decomposition
- You need to detect drift in *distributions* (e.g., shift in deal-size mix) — needs Kolmogorov-Smirnov or similar
- You need attribution to a specific cause — needs causal inference, not statistics

For most embedded engagements, the z-score canary is plenty. Don't graduate prematurely.

## Try it

1. Build a synthetic series from `analytics-os/data/samples/contacts.csv` (e.g., daily MQL count over 90 days)
2. Inject a deliberate anomaly in one day (modify in pandas — don't commit)
3. Run the `detect()` function — confirm the anomaly is flagged
4. Tune `threshold` to 2.0, re-run — see false positive rate rise
5. Tune to 3.5 — see false positive rate fall (but real anomalies might be missed)

## What's next

Chapter 12 — Streamlit Dashboards (CSV-Driven). With all the analytical capabilities in place (Chapters 02-11), the next step is wrapping them in a UI a stakeholder can browse. Streamlit is the analyst's fast path.
