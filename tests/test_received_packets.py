from datetime import datetime, timezone
import pytest

from notoryx_range.meshcore_messages import parse_channel_message
from notoryx_range.meshcore_protocol import ChannelDataReceived
from notoryx_range.meshtastic_packets import MeshtasticReceivedPacket
from notoryx_range.received_packets import (
    ReceivedPacket, from_meshcore_channel_data, from_meshcore_channel_message,
    from_meshtastic,
)

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def test_meshtastic_conversion_preserves_raw_evidence_and_missing_metrics():
    source = MeshtasticReceivedPacket(NOW, 42, "!abc", b"\x00\xff",  portnum=3,
                                      channel=1, rssi_dbm=None, snr_db=-2.5)
    result = from_meshtastic(source)
    assert result.protocol == "meshtastic"
    assert result.payload == b"\x00\xff"
    assert result.sender_id == "!abc"
    assert result.packet_id == 42
    assert result.rssi_dbm is None
    assert result.snr_db == -2.5


def test_meshcore_channel_data_conversion_keeps_path_length_distinct():
    source = ChannelDataReceived(-1.25, 2, 255, 0xFFFF, b"\x10\x20")
    result = from_meshcore_channel_data(source, received_at=NOW)
    assert result.payload == b"\x10\x20"
    assert result.channel == 2
    assert result.path_length == 255
    assert result.snr_db == -1.25
    assert result.sender_id is None


def test_meshcore_message_conversion_keeps_origin_time_separate():
    stamp = 1_700_000_000
    frame = bytes([0x11, 0x04, 0, 0, 1, 0, 2]) + stamp.to_bytes(4, "little") + b"hello"
    message = parse_channel_message(frame)
    result = from_meshcore_channel_message(message, received_at=NOW)
    assert result.received_at == NOW
    assert result.payload == b"hello"
    assert result.metadata["origin_timestamp"] == message.timestamp.isoformat()


@pytest.mark.parametrize("kwargs", [
    {"protocol": "", "received_at": NOW, "payload": b""},
    {"protocol": "meshcore", "received_at": datetime(2026, 1, 1), "payload": b""},
    {"protocol": "meshcore", "received_at": NOW, "payload": "text"},
    {"protocol": "meshcore", "received_at": NOW, "payload": b"", "path_length": -1},
    {"protocol": "meshcore", "received_at": NOW, "payload": b"", "metadata": {"x": float("nan")}},
])
def test_received_packet_rejects_invalid_values(kwargs):
    with pytest.raises(ValueError):
        ReceivedPacket(**kwargs)
