# Chapter 13 — Narrative Generation with Claude Subprocess

> **Status:** full chapter (Phase 2)

## The premise

Numbers don't move executives. Stories do. Most embedded analysts burn 3 hours per week translating their own metric tables into board-readable prose. This chapter teaches you to invoke the Claude CLI as a Python subprocess that reads `analytics-os/definitions/` for context, takes a metric table as input, and emits a one-page narrative — in your company's voice — every Monday morning.

By the end you'll have a working `narrate.py` you can pipe any DuckDB query result into, with guardrails that prevent the most common LLM failure modes (number hallucination, voice drift, factual errors).

## Subprocess vs API SDK

Two ways to call Claude from Python:

| Approach | When to use |
|---|---|
| **Claude CLI as subprocess** (`subprocess.run(["claude", "-p", prompt])`) | Solo/local analyst work, batch generation, when you want CLAUDE.md auto-loading |
| **Anthropic Python SDK** (`anthropic.Client().messages.create(...)`) | Production servers, parallel scaling, web apps you ship |

For embedded analyst weekly reporting, **the subprocess pattern wins**. Reasons:
- No API key management — your Claude Code session handles auth
- Auto-loads CLAUDE.md, so the agent already knows the client's voice rules
- Auto-loads `analytics-os/definitions/` if you cd into the right directory
- Single-shot prompt is exactly what you need; no streaming complexity

## The basic pattern

```python
import subprocess
from pathlib import Path

def claude_narrate(prompt: str, timeout: int = 120) -> str:
    """Invoke Claude CLI in one-shot mode. Returns markdown narrative."""
    result = subprocess.run(
        ["claude", "-p", prompt],
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Claude CLI failed (exit {result.returncode}): {result.stderr}")
    return result.stdout.strip()
```

That's the core. Everything else is prompt construction and guardrails.

## Prompt construction

The narrative quality is entirely about what you put in the prompt. Three layers:

1. **System framing** — who the agent is, what tone, what to refuse
2. **Context** — definitions, voice rules, recent log entries
3. **Data** — the metric table to narrate

Build the prompt as a templated string:

```python
def build_narrate_prompt(metric_table: str, prev_table: str | None = None) -> str:
    definitions = Path("analytics-os/definitions/metrics.md").read_text()
    voice = Path("analytics-os/CLAUDE.md").read_text()
    log_excerpt = read_recent_log_entries(days=14)

    prompt = f"""You are a B2B marketing analyst writing a weekly narrative for an executive audience.

## Definitions (use these — do not paraphrase or substitute)

{definitions}

## Voice and tone

{voice}

## Recent decisions (context for what may have changed)

{log_excerpt}

## This week's metric table

{metric_table}
"""

    if prev_table:
        prompt += f"\n## Prior week (for delta context)\n\n{prev_table}\n"

    prompt += """
## Your task

Write a one-page narrative with this structure:

**Headline** (1 sentence): The single most important thing that happened this week.

**The numbers** (3-5 bullets): Use exact numbers from the table. Format as
  "MQL volume: 312 (+8% WoW, -12% YoY)". Never paraphrase numbers.

**What changed and why** (1 paragraph): Link deltas to events in the decision log
  if relevant. If no link is clear, say so plainly.

**What we're watching next week** (2 bullets): Forward-looking.

## Rules

- Numbers in the prose MUST match the table exactly. Do not round in a way that
  drops a significant digit. If a number is not in the table, do not include it.
- No corporate speak. No "synergy", "leverage", "drive", "ladder up".
- If a metric moved less than 3%, do not mention it unless it's part of a longer
  trend already visible.
- Use plain English. Treat the reader as smart but time-constrained.
"""
    return prompt
```

## Anti-hallucination guardrails

LLMs invent numbers. Without guardrails, you'll ship "MQL volume: 318" when the table actually says 312. Stop this with **post-generation validation**.

```python
import re

def extract_numbers(text: str) -> set[str]:
    """Find every number in the text (integers, decimals, percentages, currency)."""
    pattern = r"[-+]?\$?\d[\d,]*\.?\d*%?"
    return {m.group().replace(",", "") for m in re.finditer(pattern, text)}


def validate_numbers_in_table(narrative: str, table: pd.DataFrame) -> list[str]:
    """Returns numbers that appear in the narrative but not in the table."""
    narrative_numbers = extract_numbers(narrative)
    table_numbers = set()
    for value in table.values.flatten():
        if pd.notna(value):
            table_numbers.add(str(value).replace(",", ""))
    # Also generate variants: "12.3%" appears in table as 0.123, etc.
    return [n for n in narrative_numbers if n not in table_numbers and not _is_acceptable(n)]


def _is_acceptable(n: str) -> bool:
    """Some numbers are OK to include without table reference (years, dates)."""
    if re.match(r"\b(19|20)\d{2}\b", n):  # year
        return True
    if re.match(r"^\d{1,2}$", n) and int(n) <= 31:  # day-of-month or small count
        return True
    return False
```

Use it:

```python
narrative = claude_narrate(prompt)
unsourced = validate_numbers_in_table(narrative, metric_table)
if unsourced:
    raise ValueError(f"Narrative contains numbers not in the table: {unsourced}")
```

When this fires, **re-prompt with the failure**. Often the second pass succeeds:

```python
def narrate_with_validation(metric_table, prev_table=None, max_retries=2):
    table_str = metric_table.to_markdown()
    prompt = build_narrate_prompt(table_str, prev_table.to_markdown() if prev_table is not None else None)
    for attempt in range(max_retries + 1):
        narrative = claude_narrate(prompt)
        unsourced = validate_numbers_in_table(narrative, metric_table)
        if not unsourced:
            return narrative
        prompt += (
            f"\n\n## Validation failure (retry {attempt+1})\n\n"
            f"Your previous attempt contained these numbers that aren't in the table: {unsourced}\n"
            f"Rewrite the narrative using ONLY numbers that appear in the table above.\n"
        )
    raise RuntimeError(f"Narrative failed validation after {max_retries+1} attempts: {unsourced}")
```

This pattern catches the most common failure with minimal extra work.

## Voice control

Out of the box, Claude (or any LLM) gravitates to consultant-speak: "leverage", "ladder up", "drive", "double-click on", "synergies." For executive marketing reports, this is the wrong register.

Three techniques to fight it:

### 1. Explicit bans in the prompt

```
## Banned phrases
- "leverage" (use "use")
- "drive" (use "cause" or "produce")
- "ladder up to" (use "lead to" or "support")
- "synergy" / "synergistic" (no replacement; reword)
- "double-click" (use "explore" or "dig into")
```

This catches ~80%. Don't ban too many words or the prose feels stilted.

### 2. Example sentences

Show 2-3 sentences of the target voice:

```
## Voice examples (write like this)

"MQL volume held steady this week at 312 — flat WoW but down 12% from
the same week last year. Three quarters of the drop comes from paid
search, which paused for ten days during the campaign rebuild."

"Closed-won ARR was $87K, the second-highest week this quarter. Two
of the three deals were tier-1 accounts originally sourced in February."
```

This is more powerful than rule lists. The model imitates voice from examples.

### 3. Client-specific voice file

If the client has a documented brand voice or a CMO with strong preferences, capture it in `analytics-os/voice.md` and inject:

```python
voice_md = Path("analytics-os/voice.md").read_text() if Path("analytics-os/voice.md").exists() else ""
prompt += f"\n## Client voice\n\n{voice_md}"
```

## Token efficiency

Subprocess invocations pay for the full prompt every time. Be ruthless:

- **Don't pass entire log.md** if you only need the last 2 weeks. Slice first.
- **Don't pass entire data-dictionary.md** — most narratives don't need column docs.
- **Don't pass entire CLAUDE.md** — usually only the voice section is needed for narration.
- **Compress tables** — markdown tables with currency formatting often double in length. Pass raw numbers in CSV-ish form when possible.

A typical narrative prompt should land at 2000-5000 tokens. If yours is 15K, you're padding unnecessarily.

## End-to-end example

```python
import duckdb
import pandas as pd

# 1. Compute the week's metric table
metrics = duckdb.sql("""
    WITH this_week AS (
        SELECT
            COUNT(*) FILTER (WHERE first_mql_date BETWEEN CURRENT_DATE - INTERVAL 7 DAY AND CURRENT_DATE) AS mqls,
            COUNT(*) FILTER (WHERE first_sql_date BETWEEN CURRENT_DATE - INTERVAL 7 DAY AND CURRENT_DATE) AS sqls
        FROM 'analytics-os/data/clean/contacts.csv'
    ),
    prior_week AS (
        SELECT
            COUNT(*) FILTER (WHERE first_mql_date BETWEEN CURRENT_DATE - INTERVAL 14 DAY AND CURRENT_DATE - INTERVAL 8 DAY) AS mqls,
            COUNT(*) FILTER (WHERE first_sql_date BETWEEN CURRENT_DATE - INTERVAL 14 DAY AND CURRENT_DATE - INTERVAL 8 DAY) AS sqls
        FROM 'analytics-os/data/clean/contacts.csv'
    )
    SELECT 'MQL' AS metric, this_week.mqls AS this_week, prior_week.mqls AS prior_week
    FROM this_week, prior_week
    UNION ALL
    SELECT 'SQL', this_week.sqls, prior_week.sqls
    FROM this_week, prior_week
""").df()

# 2. Generate narrative with validation
narrative = narrate_with_validation(metrics)

# 3. Save to disk
output_path = Path(f"analytics-os/reports/active/weekly-digest-{pd.Timestamp.now().date()}.md")
output_path.write_text(narrative)
print(f"Saved: {output_path}")
```

## When the narrative still goes wrong

Even with validation, the narrative occasionally produces:

- **Hedged language** when you wanted decisive. ("MQLs may have decreased slightly...") Add to prompt: *"Be decisive. If a number went up, say it went up — don't hedge."*
- **Excessive context** when you wanted brevity. Lower max-words constraint: *"Keep the entire narrative under 250 words."*
- **Wrong audience register.** Add or clarify the audience in the prompt: *"Audience: CMO of a 50-person SaaS company. Skip the basics — they know what MQL means."*

Iterate on the prompt template once per client. The investment pays back every week.

## Slash commands

For repeated invocations from inside Claude Code itself, define a slash command. Create `.claude/commands/weekly-digest.md` in the client repo:

```markdown
---
description: Generate this week's marketing digest narrative
---

Run the weekly digest pipeline:

1. Read `analytics-os/definitions/metrics.md` and `analytics-os/CLAUDE.md`
2. Run the metric computation in `analytics-os/engine/compute_metrics.py`
3. Generate narrative using `prompts/report-narrative.md`
4. Save output to `analytics-os/reports/active/weekly-digest-{date}.md`
5. Print the headline + numbers section to terminal
```

Then in Claude Code, just type `/weekly-digest` Monday morning and the agent runs the pipeline. See Chapter 14 for the automated version.

## Try it

1. Take the cohort table from Chapter 10 (MQL by month, conversion at M0/M1/M2/M3)
2. Pass it to a `narrate.py` script with the prompt template from this chapter
3. Inspect the output — does it use the correct numbers? Does it hedge?
4. Modify the prompt to demand more decisive language. Re-run.
5. Implement `validate_numbers_in_table` and run it on a known-good narrative — confirm it doesn't false-positive

## What's next

Chapter 14 — Automating Weekly Board-Ready Digests. Combine the narrative generation here with the metrics computation from Chapter 06 and the anomaly check from Chapter 11 into a single scheduled job that emails a digest every Monday morning.
