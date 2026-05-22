"""
Build the narrative prompt that gets sent to Claude.

Three-layer structure per Chapter 13:
  1. system framing (role, audience, tone)
  2. context (definitions, voice rules, recent log)
  3. data (the metric table to narrate)

When you tune the prompt template, also tune `tests/test_validation.py` if the
expected output shape changes.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import (
    DEFINITIONS_DIR, ANALYTICS_OS_DIR,
    BANNED_PHRASES, MAX_NARRATIVE_WORDS, RECENT_LOG_ENTRIES,
)


# Voice examples shown to the model — these are MORE powerful than rule lists
# for steering tone. Adjust per client. Keep to 2-3 sentences.
VOICE_EXAMPLES = """\
"MQL volume held steady this week at 312 — flat WoW but down 12% from the same \
week last year. Three quarters of the drop comes from paid search, which paused \
for ten days during the campaign rebuild."

"Closed-won ARR was $87K, the second-highest week this quarter. Two of the three \
deals were tier-1 accounts originally sourced in February."\
"""


def _read_or_default(path: Path, default: str = "") -> str:
    """Read a file safely, returning default if missing or empty."""
    if not path.exists():
        return default
    text = path.read_text(encoding="utf-8").strip()
    return text or default


def _recent_log_entries(log_path: Path, n: int = RECENT_LOG_ENTRIES) -> str:
    """
    Extract the N most-recent entries from log.md (markdown sections that start
    with `## `). Returns a compacted version, or an empty string if no log.
    """
    if not log_path.exists():
        return ""
    text = log_path.read_text(encoding="utf-8")

    # Split on top-level headings (## )
    sections = []
    current: list[str] = []
    for line in text.splitlines():
        if line.startswith("## ") and current:
            sections.append("\n".join(current).strip())
            current = [line]
        else:
            current.append(line)
    if current:
        sections.append("\n".join(current).strip())

    # The first section is often the H1 header — skip if so
    sections = [s for s in sections if s.startswith("## ")]
    return "\n\n".join(sections[-n:]) if sections else ""


def _banned_phrases_block() -> str:
    if not BANNED_PHRASES:
        return ""
    lines = ["The following phrases are banned. Use the replacement or reword entirely."]
    for phrase, replacement in BANNED_PHRASES.items():
        if replacement:
            lines.append(f'- "{phrase}" → use "{replacement}"')
        else:
            lines.append(f'- "{phrase}" (no direct replacement — reword)')
    return "\n".join(lines)


def build_prompt(
    metric_table: pd.DataFrame,
    anomalies: list[dict] | None = None,
    top_accounts: pd.DataFrame | None = None,
    week_label: str = "this week",
) -> str:
    """
    Assemble the full prompt string to pass to Claude.

    Args:
        metric_table:   Required. DataFrame of metric, this_week, prior_week.
                        Output of compute_metrics.compute_weekly_metrics().
        anomalies:      Optional. List of {metric, value, baseline, z_score, direction}.
        top_accounts:   Optional. DataFrame from account-engagement-engine output.
        week_label:     Human label for the week (e.g. "the week of 2026-05-18").
    """
    metrics_md = _read_or_default(
        DEFINITIONS_DIR / "metrics.md",
        default="(no metrics definitions found — using generic definitions)",
    )
    attribution_md = _read_or_default(
        DEFINITIONS_DIR / "attribution.md",
        default="(no attribution definition found)",
    )
    recent_log = _recent_log_entries(ANALYTICS_OS_DIR / "log.md")

    metric_md_table = metric_table.to_markdown(index=False)

    parts = [
        "You are a B2B marketing analyst writing a weekly narrative for an executive audience.",
        "",
        "## Definitions",
        "",
        "Use these — do not paraphrase or substitute alternative definitions.",
        "",
        metrics_md,
        "",
        "## Attribution model in use",
        "",
        attribution_md,
        "",
    ]

    if recent_log:
        parts.extend(["## Recent decision-log entries", "", recent_log, ""])

    banned = _banned_phrases_block()
    if banned:
        parts.extend(["## Voice and tone", "", banned, ""])

    parts.extend([
        "## Voice examples (write like this)",
        "",
        VOICE_EXAMPLES,
        "",
        f"## Metrics for {week_label}",
        "",
        metric_md_table,
        "",
    ])

    if anomalies:
        parts.extend(["## Anomalies detected this week", ""])
        for a in anomalies:
            parts.append(
                f"- **{a['metric']}**: {a['value']} on {a.get('date', '')} "
                f"(baseline {a.get('baseline', '?')}, z={a.get('z_score', 0):+.1f}, "
                f"{a.get('direction', '?')})"
            )
        parts.append("")

    if top_accounts is not None and not top_accounts.empty:
        parts.extend(["## Top engaging accounts this week", "", top_accounts.head(5).to_markdown(index=False), ""])

    parts.extend([
        "## Your task",
        "",
        "Write the digest as markdown with this structure:",
        "",
        "**Headline** (1 sentence): The single most important thing that happened "
        f"{week_label}.",
        "",
        "**The numbers** (3-5 bullets): Use exact numbers from the metric table. "
        'Format as "MQL volume: 312 (+8% WoW)" — do not paraphrase numbers.',
        "",
        "**What changed and why** (1 short paragraph): Link deltas to entries in "
        "the decision log if relevant. If no link is clear, say so plainly.",
        "",
        "**What we're watching next week** (2 bullets): Forward-looking.",
        "",
        "## Rules",
        "",
        "- Numbers in the prose MUST appear in the table above exactly. Do not "
        "round in a way that drops a significant digit. If a number is not in the "
        "table or anomalies, do not include it.",
        "- No corporate speak. Use plain English. Treat the reader as smart but "
        "time-constrained.",
        "- If a metric moved less than 3%, do not mention it unless it's part of "
        "a longer trend already visible in the data.",
        "- Be decisive. If something went up, say it went up — don't hedge.",
        f"- Total length under {MAX_NARRATIVE_WORDS} words.",
        "",
    ])

    return "\n".join(parts)
