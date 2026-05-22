"""
Per-client configuration for the weekly digest pipeline.

Edit per client engagement. Document changes in `analytics-os/log.md`.
"""
from __future__ import annotations

import os
from pathlib import Path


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
# Options (see lib/integrations.py):
#   "by_score"                   — straight top-N by adjusted_score
#   "by_wow_change"              — top-N by week-over-week score change (surge signal)
#   "above_threshold_by_score"   — only above-threshold accounts, top-N by score
#   "above_threshold_by_wow"     — only above-threshold, top-N by WoW change
#
# Default: "by_score" is the safest because it works without requiring
# `score.py --compare` to be wired up. Switch to a WoW selector when you have
# at least 2 weeks of scoring history.
TOP_ACCOUNTS_SELECTOR: str = "by_score"


# ============================================================================
# Email backend selection
# ============================================================================

# Pick one of: "file" (writes to disk only), "resend", "smtp"
# Default to file-only — safest. Switch to "resend" or "smtp" once you've
# verified the digest output for a few weeks.
EMAIL_BACKEND: str = os.environ.get("WEEKLY_DIGEST_BACKEND", "file")
