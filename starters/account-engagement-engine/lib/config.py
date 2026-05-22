"""
Per-client scoring configuration.

This file is the spot you edit for each client engagement. The defaults below
match the template in `analytics-os/signals/definitions.md`. Calibrate to the
specific client's data after running the engine for 4-6 weeks (see Chapter 08).

When you change anything in this file, also update:
- `analytics-os/signals/definitions.md` (the documented version)
- `analytics-os/log.md` (one entry per change with reason)
"""
from __future__ import annotations

import os
from pathlib import Path

from .signals import (
    ALL_CATEGORIES,
    DEMO_REQUEST,
    EMAIL_ENGAGEMENT,
    HIGH_INTENT_CONTENT,
    MID_INTENT_CONTENT,
    SALES_TOUCH,
    THIRD_PARTY_INTENT,
    TOF_CONTENT,
)


# ============================================================================
# Paths
# ============================================================================

REPO_ROOT: Path = Path(__file__).resolve().parents[3]

# Override via env var: ACCOUNT_ENGINE_DATA_DIR=/path/to/data/clean
DATA_DIR: Path = Path(
    os.environ.get("ACCOUNT_ENGINE_DATA_DIR", REPO_ROOT / "analytics-os" / "data" / "samples")
)

# Where ranked outputs and alerts are written
OUTPUT_DIR: Path = Path(
    os.environ.get(
        "ACCOUNT_ENGINE_OUTPUT_DIR",
        REPO_ROOT / "analytics-os" / "reports" / "active",
    )
)


# ============================================================================
# Signal taxonomy — channel → category mapping
# ============================================================================

# Categories in priority/value order. Single source: lib.signals.ALL_CATEGORIES.
CATEGORIES: list[str] = ALL_CATEGORIES


# ============================================================================
# Weights and decay — the heart of the scoring model
# ============================================================================
# Starter values from Chapter 08. Calibrate against the client's closed-won data.

WEIGHTS: dict[str, float] = {
    DEMO_REQUEST:        50.0,
    HIGH_INTENT_CONTENT: 20.0,
    MID_INTENT_CONTENT:   8.0,
    TOF_CONTENT:          2.0,
    EMAIL_ENGAGEMENT:     3.0,
    THIRD_PARTY_INTENT:  15.0,
    SALES_TOUCH:         25.0,
}

# Exponential decay half-life per category (in days)
HALF_LIVES: dict[str, float] = {
    DEMO_REQUEST:        30.0,
    HIGH_INTENT_CONTENT: 14.0,
    MID_INTENT_CONTENT:  14.0,
    TOF_CONTENT:          7.0,
    EMAIL_ENGAGEMENT:    14.0,
    THIRD_PARTY_INTENT:  14.0,
    SALES_TOUCH:         30.0,
}

# Fail-fast invariant: if an analyst adds a category to ALL_CATEGORIES but
# forgets WEIGHTS or HALF_LIVES, the next scoring run silently drops the
# signal. Assert at import time instead.
assert set(WEIGHTS) == set(CATEGORIES), (
    f"WEIGHTS keys must match CATEGORIES; missing={set(CATEGORIES) - set(WEIGHTS)}, "
    f"extra={set(WEIGHTS) - set(CATEGORIES)}"
)
assert set(HALF_LIVES) == set(CATEGORIES), (
    f"HALF_LIVES keys must match CATEGORIES; missing={set(CATEGORIES) - set(HALF_LIVES)}, "
    f"extra={set(HALF_LIVES) - set(CATEGORIES)}"
)

# Sanity cap — signals older than this drop to zero regardless of half-life
MAX_AGE_DAYS: float = 90.0


# ============================================================================
# Roll-up: contact → account
# ============================================================================

# Cap any single contact's contribution at this fraction of the account's total.
# Prevents one super-active champion from dominating the score.
CONTACT_CAP_PCT: float = 0.6


# ============================================================================
# Tier adjustment
# ============================================================================
# Optional bias toward tier-1 accounts. Set all to 1.0 to disable.
# Discussed in Chapter 08 — some teams skip this entirely.

TIER_MULTIPLIERS: dict[str, float] = {
    "tier-1":   1.0,
    "tier-2":   0.9,
    "untiered": 0.8,
}


# ============================================================================
# Hand-to-sales threshold
# ============================================================================
# Score at which an account is flagged for SDR follow-up.
# Calibrate to SDR capacity: 1 SDR ≈ 5 accounts/week → 3 SDRs ≈ 60/month.
# Set so historical data would have produced ~60 distinct threshold-crossings/month.

HAND_TO_SALES_THRESHOLD: float = 75.0


# ============================================================================
# Surge detection
# ============================================================================
# An account "surges" when its current score jumps significantly above its baseline.

SURGE_WINDOW_WEEKS: int = 8       # baseline window
SURGE_Z_THRESHOLD: float = 2.0    # std-devs above baseline to flag as surge
