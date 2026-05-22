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
# - (?<![\w-]) prevents matching inside identifiers like "tier-1" or "Q4"
# - (?:\.\d+)? requires digits after a decimal point (so "40." in "...the 40."
#   at end of sentence is matched as "40", not "40.")
NUMBER_PATTERN = re.compile(r"(?<![\w-])[-+]?\$?\d[\d,]*(?:\.\d+)?%?")


def extract_numbers(text: str) -> set[str]:
    """
    Find every number-shaped token in the text. Normalizes by stripping commas,
    currency markers, percent signs, and explicit positive signs (the "+" in
    "+8% WoW" carries no matching information vs. plain "8"). Leading "-" is
    preserved because negative numbers are semantically distinct.
    """
    return {
        m.group().replace(",", "").rstrip("%").lstrip("$").lstrip("+")
        for m in NUMBER_PATTERN.finditer(text)
    }


def canonical_number_forms(val: object) -> set[str]:
    """
    All accepted string representations of a single numeric value.

    Single source of truth: both `table_numbers()` (validating against source
    data) and the orchestrator's allowlist builder for anomalies / top accounts
    call this so they agree on what counts as the same number. Drift between
    those two callers caused false-positive validation failures previously.
    """
    try:
        n = float(val)
    except (TypeError, ValueError):
        return set()
    forms = {str(n), f"{n:.0f}", f"{n:.1f}", f"{n:.2f}", f"{abs(n):.0f}", f"{abs(n):.1f}"}
    if n == int(n):
        forms.add(str(int(n)))
    return forms


def table_numbers(table: pd.DataFrame) -> set[str]:
    """Every number that appears in the table — values + WoW computations."""
    out: set[str] = set()
    for value in table.values.flatten():
        if pd.isna(value):
            continue
        out |= canonical_number_forms(value)

    # Add deltas: for each pair of (this_week, prior_week)-like columns, compute
    # the absolute and percentage diff.
    cols = list(table.columns)
    if "this_week" in cols and "prior_week" in cols:
        for _, row in table.iterrows():
            t, p = row.get("this_week"), row.get("prior_week")
            if pd.notna(t) and pd.notna(p):
                try:
                    diff = float(t) - float(p)
                    out |= canonical_number_forms(diff)
                    if p != 0:
                        out |= canonical_number_forms(100.0 * diff / float(p))
                except (ValueError, TypeError):
                    pass

    return out


def is_acceptable(token: str) -> bool:
    """
    Numbers that are always OK regardless of the source table.

    Deliberately narrow: only years. A 0–31 "small whole numbers are fine"
    allowlist used to live here — but in practice it swallowed hallucinated
    counts like "12%" or "3 deals" that aren't actually in the metric table.
    If the analyst needs to reference a number, it must be sourced — that's
    the entire point of the validator.
    """
    if not token:
        return True
    # Years (1900-2099) — used in narrative context like "Q4 2026" or "since 2024"
    if re.fullmatch(r"(19|20)\d{2}", token):
        return True
    return False


def validate(narrative: str, table: pd.DataFrame, extra_allowed: set[str] | None = None) -> list[str]:
    """
    Returns a list of number tokens in the narrative that aren't in the table
    and aren't on the always-OK list. Empty list means the narrative passes.
    """
    narrative_nums = extract_numbers(narrative)
    sourced = table_numbers(table)
    if extra_allowed:
        sourced |= {str(x) for x in extra_allowed}

    return [
        token for token in narrative_nums
        if token not in sourced and not is_acceptable(token)
    ]
