from datetime import datetime, timezone
import pytest
from notoryx_range.models import Observation, Session
from notoryx_range.quality import audit_session_quality

NOW = datetime(2026, 1, 1, tzinfo=timezone.utc)

def make(observations, conditions=None):
    return Session("quality", "meshtastic", NOW, "1.0.0", "node-a", tuple(observations), conditions or {})

def test_quality_reports_telemetry_coverage_and_missing_conditions():
    session = make([
        Observation(1, NOW, True, latency_ms=10, rssi_dbm=-80, snr_db=5),
        Observation(2, NOW, True, latency_ms=12, rssi_dbm=-82),
        Observation(3, NOW, False),
    ])
    result = audit_session_quality(session, minimum_attempts=2, minimum_coverage=0.75)
    assert result.attempted_packets == 3
    assert result.received_packets == 2
    assert result.rssi_coverage == 1
    assert result.snr_coverage == 0.5
    assert result.latency_coverage == 1
    assert "antenna" in result.missing_condition_fields
    assert any("SNR is available for 50%" in warning for warning in result.warnings)

def test_quality_handles_no_successful_packets_without_dividing_by_zero():
    result = audit_session_quality(make([Observation(1, NOW, False)]))
    assert result.rssi_coverage is None
    assert any("No successful packet" in warning for warning in result.warnings)

def test_quality_warns_on_sequence_gaps():
    result = audit_session_quality(make([
        Observation(1, NOW, False), Observation(3, NOW, False)
    ]))
    assert any("sequence numbers contain gaps" in warning for warning in result.warnings)

def test_quality_rejects_invalid_thresholds():
    with pytest.raises(ValueError, match="minimum_attempts"):
        audit_session_quality(make([]), minimum_attempts=0)
    with pytest.raises(ValueError, match="minimum_coverage"):
        audit_session_quality(make([]), minimum_coverage=1.1)

def test_quality_does_not_require_recommended_conditions_as_model_validity():
    session = make([Observation(1, NOW, True, latency_ms=10)])
    assert session.session_id == "quality"
    assert audit_session_quality(session).missing_condition_fields
