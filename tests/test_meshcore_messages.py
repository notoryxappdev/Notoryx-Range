from datetime import datetime, timezone
import pytest

from notoryx_range.meshcore_messages import parse_channel_message


def test_parse_standard_channel_message():
    timestamp = 1_700_000_000
    frame = bytes([0x08, 2, 0xFF, 0]) + timestamp.to_bytes(4, "little") + b"hello"
    result = parse_channel_message(frame)
    assert result.channel_index == 2
    assert result.path_length == 0xFF
    assert result.text_type == 0
    assert result.timestamp == datetime.fromtimestamp(timestamp, tz=timezone.utc)
    assert result.message == "hello"
    assert result.snr_db is None


def test_parse_v3_channel_message_signed_quarter_db_snr():
    timestamp = 1_700_000_000
    frame = bytes([0x11, 0xF8, 0, 0, 1, 4, 0]) + timestamp.to_bytes(4, "little") + "hi".encode()
    result = parse_channel_message(frame)
    assert result.snr_db == -2.0
    assert result.channel_index == 1
    assert result.message == "hi"


@pytest.mark.parametrize("frame,match", [
    (b"", "empty"),
    (bytes([0x07]) + bytes(20), "unsupported"),
    (bytes([0x08]) + bytes(4), "shorter"),
    (bytes([0x11]) + bytes(8), "V3"),
    (bytes([0x08, 0, 0, 0]) + bytes(4) + b"\xff", "UTF-8"),
])
def test_rejects_invalid_channel_message_frames(frame, match):
    with pytest.raises(ValueError, match=match):
        parse_channel_message(frame)
