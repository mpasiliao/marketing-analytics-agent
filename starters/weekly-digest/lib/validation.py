"""
Anti-hallucination validation for generated narratives.

The narrator (Claude) sometimes invents numbers. This module checks that every
number-shaped token in the narrative either appears in the source data table
or is on the "always OK" list (years, small ordinals, percentages near
WoW values, etc.).

When numbers can't be sourced, the orchestrator re-prompts the model with the
violation list — usually the second attempt succeeds.
"""
from __future__ import annotations

import re

import pandas as pd


# Match: integers, decimals, currency, percentages, with optional negation.
# The (?<![\w-]) lookbehind prevents matching inside identifiers like "tier-1"
# (where we'd otherwise wrongly extract "-1") and "Q4" (we'd wrongly extract "4").
NUMBER_PATTERN = re.compile(r"(?<![\w-])[-+]?\$?\d[\d,]*\.?\d*%?")


def extract_numbers(text: str) -> set[str]:
    """Find every number-shaped token in the text. Normalizes commas."""
    return {
        m.group().replace(",", "").rstrip("%").lstrip("$")
        for m in NUMBER_PATTERN.finditer(text)
    }


def table_numbers(table: pd.DataFrame) -> set[str]:
    """Every number that appears in the table — values + WoW computations."""
    out: set[str] = set()
    for value in table.values.flatten():
        if pd.isna(value):
            continue
        try:
            num = float(value)
        except (TypeError, ValueError):
            continue
        # Add as both int (if whole) and the raw number
        if num == int(num):
            out.add(str(int(num)))
        out.add(str(num))
        out.add(f"{num:.0f}")
        out.add(f"{num:.1f}")
        out.add(f"{num:.2f}")

    # Add deltas: for each pair of (this_week, prior_week)-like columns, compute
    # the absolute and percentage diff.
    cols = list(table.columns)
    if "this_week" in cols and "prior_week" in cols:
        for _, row in table.iterrows():
            t, p = row.get("this_week"), row.get("prior_week")
            if pd.notna(t) and pd.notna(p):
                try:
                    diff = float(t) - float(p)
                    out.add(f"{diff:.0f}")
                    out.add(f"{abs(diff):.0f}")
                    if p != 0:
                        pct = 100.0 * diff / float(p)
                        for fmt in (f"{pct:.0f}", f"{pct:.1f}", f"{abs(pct):.0f}", f"{abs(pct):.1f}"):
                            out.add(fmt)
                except (ValueError, TypeError):
                    pass

    return out


def is_acceptable(token: str) -> bool:
    """Numbers that are always OK regardless of the source table."""
    if not token:
        return True
    # Years (1900-2099)
    if re.fullmatch(r"(19|20)\d{2}", token):
        return True
    # Day-of-month or single-digit counts
    try:
        n = float(token)
        if 0 <= n <= 31 and n == int(n):
            return True
    except ValueError:
        pass
    # Common ordinals as a string (1st, 2nd, 3rd are caught by the digit, suffix is non-numeric)
    return False


def validate(narrative: str, table: pd.DataFrame, extra_allowed: set[str] | None = None) -> list[str]:
    """
    Returns a list of number tokens in the narrative that aren't in the table
    and aren't on the always-OK list.

    An empty list means the narrative passes.
    """
    narrative_nums = extract_numbers(narrative)
    sourced = table_numbers(table)
    if extra_allowed:
        sourced |= {str(x) for x in extra_allowed}

    unsourced: list[str] = []
    for token in narrative_nums:
        if token in sourced:
            continue
        # Also accept rounded forms
        try:
            n = float(token)
            if f"{n:.0f}" in sourced or f"{n:.1f}" in sourced or f"{n:.2f}" in sourced:
                continue
        except ValueError:
            pass
        if is_acceptable(token):
            continue
        unsourced.append(token)
    return unsourced
