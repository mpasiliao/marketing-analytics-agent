"""
Per-client configuration for the weekly digest pipeline.

Edit per client engagement. Document changes in `analytics-os/log.md`.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Literal


# ============================================================================
# Paths
# ============================================================================

REPO_ROOT: Path = Path(__file__).resolve().parents[3]

# Override via env var WEEKLY_DIGEST_DATA_DIR
DATA_DIR: Path = Path(
    os.environ.get("WEEKLY_DIGEST_DATA_DIR", REPO_ROOT / "analytics-os" / "data" / "samples")
)

# Where digests get saved
OUTPUT_DIR: Path = Path(
    os.environ.get(
        "WEEKLY_DIGEST_OUTPUT_DIR",
        REPO_ROOT / "analytics-os" / "reports" / "active",
    )
)

# Where the definitions / log / voice files live (the narrator reads these)
DEFINITIONS_DIR: Path = REPO_ROOT / "analytics-os" / "definitions"
ANALYTICS_OS_DIR: Path = REPO_ROOT / "analytics-os"


# ============================================================================
# Recipient configuration
# ============================================================================

# Override via env vars in production. Defaults are placeholders.
SENDER_EMAIL: str = os.environ.get("WEEKLY_DIGEST_SENDER", "analytics@example.com")
RECIPIENTS: list[str] = [
    r.strip()
    for r in os.environ.get("WEEKLY_DIGEST_RECIPIENTS", "").split(",")
    if r.strip()
]


# ============================================================================
# Voice and prompt configuration
# ============================================================================

# Phrases that get banned in the narrative. Add per-client preferences.
# Map: banned_phrase -> suggested_replacement (None = just don't use)
BANNED_PHRASES: dict[str, str | None] = {
    "leverage": "use",
    "drive": "cause",
    "ladder up to": "lead to",
    "synergy": None,
    "synergies": None,
    "synergistic": None,
    "double-click": "explore",
    "circle back": "follow up",
    "actionable insights": "next steps",
    "ladder up": "support",
}

# Maximum length of the narrative section (the agent is asked to stay under this)
MAX_NARRATIVE_WORDS: int = 350

# How many weeks of prior data to compute deltas against
PRIOR_WEEKS_TO_COMPARE: int = 1

# Number of recent decision-log entries to include as context
RECENT_LOG_ENTRIES: int = 5


# ============================================================================
# Claude subprocess configuration
# ============================================================================

# How long to wait for the narrative generation before giving up
CLAUDE_TIMEOUT_SECONDS: int = 180

# How many retries on validation failure
NARRATIVE_MAX_RETRIES: int = 2

# Path to the Claude CLI executable. Defaults to PATH lookup.
CLAUDE_CLI: str = os.environ.get("CLAUDE_CLI", "claude")


# ============================================================================
# Cross-starter integration: top accounts from account-engagement-engine
# ============================================================================
# Set to None or empty to skip the top-accounts section in the digest.

# How many top accounts to include in the narrative (typically 3-5)
TOP_ACCOUNTS_N: int = 5

# How to choose which accounts surface in the narrative.
# See lib/integrations.py for the four options. Default "by_score" is safest
# because it works without requiring `score.py --compare`. Switch to a WoW
# selector when you have at least 2 weeks of scoring history.
TopAccountsSelector = Literal[
    "by_score",
    "by_wow_change",
    "above_threshold_by_score",
    "above_threshold_by_wow",
]
_VALID_SELECTORS: tuple[str, ...] = ("by_score", "by_wow_change",
                                     "above_threshold_by_score", "above_threshold_by_wow")


def _validated_selector(raw: str) -> TopAccountsSelector:
    if raw not in _VALID_SELECTORS:
        raise ValueError(
            f"TOP_ACCOUNTS_SELECTOR must be one of {_VALID_SELECTORS}, got {raw!r}"
        )
    return raw  # type: ignore[return-value]


TOP_ACCOUNTS_SELECTOR: TopAccountsSelector = _validated_selector("by_score")


# ============================================================================
# Email backend selection
# ============================================================================
# Default to file-only — safest. Switch to "resend" or "smtp" once you've
# verified the digest output for a few weeks.
EmailBackend = Literal["file", "resend", "smtp"]
_VALID_BACKENDS: tuple[str, ...] = ("file", "resend", "smtp")


def _validated_backend(raw: str) -> EmailBackend:
    if raw not in _VALID_BACKENDS:
        raise ValueError(
            f"WEEKLY_DIGEST_BACKEND must be one of {_VALID_BACKENDS}, got {raw!r}"
        )
    return raw  # type: ignore[return-value]


EMAIL_BACKEND: EmailBackend = _validated_backend(
    os.environ.get("WEEKLY_DIGEST_BACKEND", "file")
)
