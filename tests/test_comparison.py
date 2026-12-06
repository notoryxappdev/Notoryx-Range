from datetime import datetime, timezone
import pytest
from notoryx_range.comparison import compare_sessions
from notoryx_range.models import Observation, Session

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)

def make(session_id, device, protocol="meshtastic", profile="1.0.0", received=(True, False), latency=(10, None)):
    observations = tuple(
        Observation(i + 1, NOW, ok, latency_ms=latency[i] if ok else None)
        for i, ok in enumerate(received)
    )
    return Session(session_id, protocol, NOW, profile, device, observations)

def test_comparison_reports_delivery_and_latency_deltas():
    baseline = make("base", "node-a", received=(True, False), latency=(20, None))
    candidate = make("candidate", "node-b", received=(True, True), latency=(10, 30))
    result = compare_sessions(baseline, candidate)
    assert result.delivery_delta_percentage_points == 50
    assert result.latency_median_delta_ms == 0
    assert result.compatible
    assert any("Different device IDs" in note for note in result.compatibility_notes)

def test_comparison_rejects_protocol_mismatch():
    with pytest.raises(ValueError, match="same protocol"):
        compare_sessions(make("a", "a"), make("b", "b", protocol="meshcore"))

def test_comparison_rejects_profile_version_mismatch():
    with pytest.raises(ValueError, match="same profile version"):
        compare_sessions(make("a", "a"), make("b", "b", profile="2.0.0"))

def test_latency_delta_is_unavailable_when_samples_missing():
    baseline = make("base", "node-a", received=(False, False), latency=(None, None))
    candidate = make("candidate", "node-a", received=(True, False), latency=(12, None))
    result = compare_sessions(baseline, candidate)
    assert result.latency_median_delta_ms is None
    assert any("unavailable" in note for note in result.compatibility_notes)
