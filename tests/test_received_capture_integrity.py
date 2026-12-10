from datetime import datetime, timezone
import pytest

from notoryx_range.received_capture import ReceivedCapture
from notoryx_range.received_packets import ReceivedPacket
from notoryx_range.received_capture_integrity import (
    received_capture_sha256,
    verify_received_capture_sha256,
)

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def sample(payload=b"raw-packet"):
    packet = ReceivedPacket("meshcore", NOW, payload, sender_id="node-a", packet_id=42)
    return ReceivedCapture("capture-1", "meshcore", NOW, "usb", "14", (packet,))


def test_digest_is_stable_for_equivalent_capture_content():
    assert received_capture_sha256(sample()) == received_capture_sha256(sample())


def test_digest_changes_when_raw_evidence_changes():
    assert received_capture_sha256(sample()) != received_capture_sha256(sample(b"changed"))


def test_verification_accepts_matching_and_rejects_mismatch():
    digest = received_capture_sha256(sample())
    assert verify_received_capture_sha256(sample(), digest)
    assert not verify_received_capture_sha256(sample(b"changed"), digest)


@pytest.mark.parametrize("value", ["", "abc", "A" * 64, "g" * 64, None])
def test_verification_rejects_malformed_digest(value):
    with pytest.raises(ValueError, match="64-character"):
        verify_received_capture_sha256(sample(), value)
