"""
Narrative generator — Claude CLI subprocess wrapper with anti-hallucination
validation and retry.

Standalone usage (reads metric JSON from stdin or --input):
    cat metrics.json | python narrate.py
    python narrate.py --input metrics.json
    python narrate.py --input metrics.json --stub      # no Claude required

The --stub mode emits a deterministic template-based narrative for testing
when the Claude CLI isn't installed.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lib.config import CLAUDE_CLI, CLAUDE_TIMEOUT_SECONDS, NARRATIVE_MAX_RETRIES
from lib.prompt import build_prompt
from lib.validation import validate


class NarrationError(RuntimeError):
    """Raised when the narrative pipeline fails."""


# ----------------------------------------------------------------------------
# Backend abstraction — Claude CLI or stub
# ----------------------------------------------------------------------------

def invoke_claude(prompt: str, timeout: int = CLAUDE_TIMEOUT_SECONDS) -> str:
    """Run the Claude CLI as a subprocess; return stdout."""
    try:
        result = subprocess.run(
            [CLAUDE_CLI, "-p", prompt],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError as e:
        raise NarrationError(
            f"Claude CLI not found at `{CLAUDE_CLI}`. Install Claude Code or set CLAUDE_CLI env var. "
            f"Alternatively, use --stub mode for testing."
        ) from e
    except subprocess.TimeoutExpired as e:
        raise NarrationError(f"Claude CLI timed out after {timeout}s") from e

    if result.returncode != 0:
        raise NarrationError(
            f"Claude CLI failed (exit {result.returncode}): {result.stderr.strip()}"
        )
    return result.stdout.strip()


def stub_narrative(
    table: pd.DataFrame,
    anomalies: list[dict] | None = None,
    top_accounts: pd.DataFrame | None = None,
) -> str:
    """
    Deterministic template-based narrative for tests / Claude-unavailable demos.
    Uses ONLY numbers from the table (and account names — strings, not numbers),
    so it always passes validation.
    """
    if table.empty:
        return "# Weekly digest\n\nNo metric data available for this period."

    # Build a headline by finding the metric with the largest absolute WoW change
    headline_row = None
    if "this_week" in table.columns and "prior_week" in table.columns:
        deltas = (table["this_week"] - table["prior_week"]).abs()
        if deltas.notna().any():
            idx = deltas.idxmax()
            headline_row = table.loc[idx]

    lines = ["# Weekly digest", ""]
    if headline_row is not None:
        direction = "up" if headline_row["this_week"] > headline_row["prior_week"] else "down"
        lines.append(
            f"**Headline:** {headline_row['metric']} moved {direction} "
            f"to {headline_row['this_week']:.0f} from {headline_row['prior_week']:.0f}."
        )
    else:
        lines.append("**Headline:** Weekly snapshot of marketing metrics below.")

    lines += ["", "## The numbers", ""]
    for _, row in table.iterrows():
        t = row.get("this_week", 0) or 0
        p = row.get("prior_week", 0) or 0
        try:
            if p != 0:
                pct = 100.0 * (t - p) / p
                delta = f"({pct:+.0f}% WoW)"
            else:
                delta = "(no prior baseline)"
        except (TypeError, ValueError):
            delta = ""
        lines.append(f"- **{row['metric']}:** {t:.0f} {delta}")

    if anomalies:
        lines += ["", "## Anomalies", ""]
        for a in anomalies:
            lines.append(
                f"- {a['metric']}: {a['value']} (baseline {a.get('baseline', '?')}, "
                f"{a.get('direction', '?')})"
            )

    # Top heating accounts (cross-starter integration with account-engagement-engine).
    # Account *names* are strings, not numbers, so they don't risk validation failure.
    # The accompanying score values come from the score CSV — those need to be on the
    # validator's allowlist (the orchestrator handles that via extra_allowed).
    if top_accounts is not None and not top_accounts.empty:
        lines += ["", "## Top heating accounts", ""]
        for _, row in top_accounts.iterrows():
            tier_str = f" ({row['tier']})" if "tier" in row.index and pd.notna(row.get("tier")) else ""
            signal_str = f" — {row['top_signals']}" if "top_signals" in row.index and pd.notna(row.get("top_signals")) else ""
            lines.append(f"- **{row['account']}**{tier_str}{signal_str}")

    lines += ["", "## What we're watching next week", "",
              "- Whether anomalies persist or resolve",
              "- Funnel velocity by source segment"]
    return "\n".join(lines)


# ----------------------------------------------------------------------------
# Main pipeline with validation + retry
# ----------------------------------------------------------------------------

def _allowed_from_supplements(
    anomalies: list[dict] | None,
    top_accounts: pd.DataFrame | None,
) -> set[str]:
    """
    Collect numbers from auxiliary inputs (anomalies, top accounts) that the
    validator should treat as legitimately-sourced even though they're not in
    the primary metric table.
    """
    allowed: set[str] = set()
    if anomalies:
        for a in anomalies:
            for key in ("value", "baseline", "z_score"):
                val = a.get(key)
                if val is None:
                    continue
                try:
                    n = float(val)
                    allowed.add(str(int(n)) if n == int(n) else f"{n:.1f}")
                    allowed.add(f"{n:.0f}")
                    allowed.add(f"{abs(n):.1f}")
                except (TypeError, ValueError):
                    pass
    if top_accounts is not None and not top_accounts.empty:
        for col in ("score", "wow_change"):
            if col not in top_accounts.columns:
                continue
            for val in top_accounts[col].dropna().tolist():
                try:
                    n = float(val)
                    allowed.add(str(int(n)) if n == int(n) else f"{n:.1f}")
                    allowed.add(f"{n:.0f}")
                    allowed.add(f"{abs(n):.1f}")
                except (TypeError, ValueError):
                    pass
    return allowed


def narrate(
    table: pd.DataFrame,
    anomalies: list[dict] | None = None,
    top_accounts: pd.DataFrame | None = None,
    week_label: str = "this week",
    stub: bool = False,
    max_retries: int = NARRATIVE_MAX_RETRIES,
) -> tuple[str, list[str]]:
    """
    Generate the narrative and validate it.

    Returns (narrative, remaining_unsourced). If `remaining_unsourced` is empty
    the narrative passed validation.
    """
    extra_allowed = _allowed_from_supplements(anomalies, top_accounts)

    if stub:
        narrative = stub_narrative(table, anomalies, top_accounts)
        return narrative, validate(narrative, table, extra_allowed=extra_allowed)

    base_prompt = build_prompt(table, anomalies, top_accounts, week_label)
    prompt = base_prompt
    last_unsourced: list[str] = []

    for attempt in range(max_retries + 1):
        narrative = invoke_claude(prompt)
        unsourced = validate(narrative, table, extra_allowed=extra_allowed)
        if not unsourced:
            return narrative, []
        last_unsourced = unsourced
        # Re-prompt with the failure list
        prompt = (
            base_prompt
            + f"\n\n## Validation failure (retry {attempt + 1})\n\n"
            + f"Your previous attempt included these numbers that aren't in the source table, anomalies, or top accounts: {unsourced}.\n"
            + "Rewrite the narrative using ONLY numbers that appear in the source data above.\n"
        )

    return narrative, last_unsourced


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------

def _load_table(input_path: str | None) -> pd.DataFrame:
    if input_path:
        rows = json.loads(Path(input_path).read_text(encoding="utf-8"))
    else:
        rows = json.loads(sys.stdin.read())
    return pd.DataFrame(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate a weekly digest narrative")
    parser.add_argument("--input", type=str, default=None,
                        help="JSON path with metric rows (output of compute_metrics --json)")
    parser.add_argument("--week-label", type=str, default="this week",
                        help="Human label for the week (default 'this week')")
    parser.add_argument("--stub", action="store_true",
                        help="Use deterministic template narrative (no Claude required)")
    parser.add_argument("--strict", action="store_true",
                        help="Exit non-zero if validation fails")
    args = parser.parse_args()

    table = _load_table(args.input)
    try:
        narrative, unsourced = narrate(table, week_label=args.week_label, stub=args.stub)
    except NarrationError as e:
        print(f"NARRATIVE FAILED: {e}", file=sys.stderr)
        return 2

    print(narrative)
    if unsourced:
        print(
            f"\n⚠ Validation: {len(unsourced)} unsourced number(s) remain: {unsourced}",
            file=sys.stderr,
        )
        if args.strict:
            return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
