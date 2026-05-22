"""
Map raw touchpoint events into signal categories.

The `channel_to_category()` function is the per-client rules engine that says
"a touchpoint with channel='organic' and asset containing 'pricing' is high-intent."
Adjust the rules for each client based on the asset/channel taxonomy you find
in their CSV exports.
"""
from __future__ import annotations

from typing import Optional


# Asset keyword sets — used by the default rule engine
HIGH_INTENT_KEYWORDS = {
    "pricing", "compare", "comparison", "vs-", "alternatives",
    "product/features", "product/use-cases", "product-overview",
    "docs/getting-started", "free-trial", "trial-signup",
}

MID_INTENT_KEYWORDS = {
    "customer-story", "case-study", "whitepaper", "ebook",
    "product/", "blog/cost-of", "blog/why-", "use-case",
}


def channel_to_category(channel: Optional[str], asset: Optional[str] = None) -> str:
    """
    Classify a touchpoint into a signal category.

    Order of checks matters — the first match wins.

    For each client, adjust:
    - The keyword sets above (HIGH_INTENT_KEYWORDS, MID_INTENT_KEYWORDS)
    - The default fallback at the bottom
    - The channel mappings if their channel taxonomy differs

    See Chapter 09 for normalization patterns when ingesting from multiple sources.
    """
    channel_l = (channel or "").strip().lower()
    asset_l = (asset or "").strip().lower()

    # Demo requests are unambiguous
    if channel_l == "demo" or "demo-request" in asset_l or "demo_request" in asset_l:
        return "demo_request"

    # Sales touches (outbound, SDR-driven)
    if channel_l in ("outbound", "sdr"):
        return "sales_touch"

    # Email engagement (links clicked, NOT opens — opens are noise)
    if channel_l == "email":
        return "email_engagement"

    # Third-party intent providers
    if channel_l in ("intent", "6sense", "bombora", "g2", "trustradius"):
        return "third_party_intent"

    # Content classification by asset keywords
    if asset_l:
        if any(kw in asset_l for kw in HIGH_INTENT_KEYWORDS):
            return "high_intent_content"
        if any(kw in asset_l for kw in MID_INTENT_KEYWORDS):
            return "mid_intent_content"

    # Channel-only fallbacks
    if channel_l in ("organic", "paid", "content", "direct"):
        return "mid_intent_content"

    if channel_l in ("referral", "event", "social"):
        return "tof_content"

    # Default catch-all: top-of-funnel awareness
    return "tof_content"
