from datetime import datetime, timezone
from notoryx_range.analysis import summarize
from notoryx_range.models import Observation, Session
from notoryx_range.report import markdown_report

def make_session():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return Session("s-1", "meshtastic", now, "1", "node-a", (
        Observation(1, now, True, 100),
        Observation(2, now, False),
        Observation(3, now, True, 200),
    ), {"antenna_height_m": 2})

def test_summary_preserves_failed_transmissions():
    result = summarize(make_session())
    assert (result.sent, result.received) == (3, 2)
    assert result.delivery_ratio == 2 / 3
    assert result.latency_median_ms == 150

def test_report_contains_method_and_conditions():
    assert "Delivery ratio" in markdown_report(make_session())
    assert "antenna_height_m" in markdown_report(make_session())
