from datetime import datetime, timezone
import pytest

from notoryx_range.meshtastic_packets import normalize_meshtastic_packet

NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)


def test_normalizes_official_packet_shape_and_preserves_raw_payload():
    packet = {
        "id": 123, "from": 456, "channel": 2, "rxRssi": -104, "rxSnr": 7.25,
        "decoded": {"portnum": "PRIVATE_APP", "data": {"payload": b"\x00\xffraw"}},
    }
    result = normalize_meshtastic_packet(packet, received_at=NOW)
    assert result.packet_id == 123
    assert result.sender_id == 456
    assert result.payload == b"\x00\xffraw"
    assert result.rssi_dbm == -104.0
    assert result.snr_db == 7.25
    assert result.received_at == NOW


def test_missing_radio_telemetry_stays_unavailable():
    result = normalize_meshtastic_packet({}, received_at=NOW)
    assert result.rssi_dbm is None
    assert result.snr_db is None
    assert result.payload == b""


def test_bytearray_payload_is_preserved_as_bytes():
    result = normalize_meshtastic_packet(
        {"decoded": {"data": {"payload": bytearray([1, 2])}}}, received_at=NOW
    )
    assert result.payload == b"\x01\x02"


def test_rejects_invalid_timestamp_payload_and_nonfinite_telemetry():
    with pytest.raises(ValueError, match="timezone-aware"):
        normalize_meshtastic_packet({}, received_at=datetime(2026, 12, 1))
    with pytest.raises(ValueError, match="payload"):
        normalize_meshtastic_packet({"decoded": {"data": {"payload": "abc"}}}, received_at=NOW)
    with pytest.raises(ValueError, match="rxSnr"):
        normalize_meshtastic_packet({"rxSnr": float("nan")}, received_at=NOW)


def test_python_api_shape_with_payload_directly_under_decoded():
    packet = {"id": 9, "from": 1, "decoded": {"portnum": "TEXT_MESSAGE_APP", "payload": b"hi"}}
    assert normalize_meshtastic_packet(packet, received_at=NOW).payload == b"hi"
    with pytest.raises(ValueError, match="payload"):
        normalize_meshtastic_packet({"decoded": {"payload": "text"}}, received_at=NOW)
