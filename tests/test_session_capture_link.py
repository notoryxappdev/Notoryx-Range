from datetime import datetime, timezone
import pytest

from notoryx_range.models import Observation, Session
from notoryx_range.received_capture import ReceivedCapture
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.session_capture_link import (
    SessionCaptureAssociation,
    associate_session_capture,
)

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def sample_session(protocol="meshcore"):
    observation = Observation(1, NOW, True)
    return Session("session-1", protocol, NOW, "1.0.0", "node-a", (observation,))


def sample_capture(protocol="meshcore"):
    packet = ReceivedPacket(protocol, NOW, b"raw")
    return ReceivedCapture("capture-1", protocol, NOW, "usb", "14", (packet,))


def test_association_records_explicit_provenance():
    link = associate_session_capture(
        sample_session(), sample_capture(), relationship="same-test-window",
        associated_at=NOW, metadata={"operator_note": "receiver beside test node"},
    )
    assert link.session_id == "session-1"
    assert link.capture_id == "capture-1"
    assert link.relationship == "same-test-window"
    assert link.metadata["operator_note"] == "receiver beside test node"


def test_association_rejects_protocol_mismatch():
    with pytest.raises(ValueError, match="protocols must match"):
        associate_session_capture(sample_session(), sample_capture("meshtastic"),
                                  relationship="related", associated_at=NOW)


def test_association_rejects_invalid_timestamp_and_metadata():
    with pytest.raises(ValueError, match="timezone-aware"):
        SessionCaptureAssociation("s", "c", "related", datetime(2026, 1, 1))
    with pytest.raises(ValueError, match="finite JSON"):
        SessionCaptureAssociation("s", "c", "related", NOW, {"bad": float("nan")})


def test_association_rejects_wrong_record_types():
    with pytest.raises(ValueError, match="Session"):
        associate_session_capture(object(), sample_capture(), relationship="related", associated_at=NOW)
