"""
Tests for the stub narrator — the deterministic template used when Claude
isn't available (CI, local testing, demos).

Critical invariant: the stub narrative MUST pass validation, since it's used
in CI and any flakiness here means false-positive alarms.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from narrate import stub_narrative
from lib.validation import validate


def test_stub_with_typical_metrics_passes_validation():
    table = pd.DataFrame([
        {"metric": "MQLs",            "this_week": 312, "prior_week": 290},
        {"metric": "SQLs",            "this_week":  84, "prior_week":  70},
        {"metric": "Closed-Won ARR",  "this_week": 87000, "prior_week": 60000},
    ])
    narrative = stub_narrative(table)
    unsourced = validate(narrative, table)
    assert unsourced == [], (
        f"Stub narrative produced unsourced numbers: {unsourced}\n\n{narrative}"
    )


def test_stub_with_empty_table_returns_message():
    narrative = stub_narrative(pd.DataFrame())
    assert "No metric data" in narrative


def test_stub_includes_anomaly_section():
    table = pd.DataFrame([{"metric": "MQL", "this_week": 312, "prior_week": 290}])
    anomalies = [
        {"metric": "Paid sessions", "value": "412", "baseline": "980",
         "z_score": -3.1, "direction": "drop"},
    ]
    narrative = stub_narrative(table, anomalies=anomalies)
    assert "Anomalies" in narrative
    assert "Paid sessions" in narrative


def test_stub_headline_picks_largest_delta():
    """Headline should highlight the metric with biggest absolute WoW change."""
    table = pd.DataFrame([
        {"metric": "MQLs",            "this_week": 100, "prior_week": 105},   # delta 5
        {"metric": "SQLs",            "this_week": 50,  "prior_week": 20},    # delta 30
        {"metric": "Closed-Won ARR",  "this_week": 10,  "prior_week": 12},    # delta 2
    ])
    narrative = stub_narrative(table)
    # SQLs has the biggest absolute delta — should be in the headline section
    headline_section = narrative.split("##")[0]
    assert "SQLs" in headline_section
