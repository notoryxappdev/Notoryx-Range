import pytest

from notoryx_range.meshcore_protocol import (
    app_start_command, device_query_command, parse_channel_data_received,
)


def test_app_start_command_uses_reserved_bytes_and_utf8_name():
    assert app_start_command("RANGE") == b"\x01" + bytes(7) + b"RANGE"
    assert app_start_command("RÄNGE").endswith("RÄNGE".encode())


def test_app_start_rejects_oversized_name():
    with pytest.raises(ValueError, match="too long"):
        app_start_command("x" * 249)


def test_device_query_command_validates_version():
    assert device_query_command(14) == b"\x16\x0e"
    with pytest.raises(ValueError, match="protocol_version"):
        device_query_command(256)
    with pytest.raises(ValueError, match="protocol_version"):
        device_query_command(True)


def test_parse_channel_data_received_decodes_signed_quarter_db_snr():
    frame = bytes([0x1B, 0xF8, 0, 0, 2, 0xFF, 0x34, 0x12, 3, 0xAA, 0x00, 0xFE])
    result = parse_channel_data_received(frame)
    assert result.snr_db == -2.0
    assert result.channel_index == 2
    assert result.path_length == 0xFF
    assert result.data_type == 0x1234
    assert result.payload == b"\xAA\x00\xFE"


@pytest.mark.parametrize("frame,match", [
    (b"", "shorter"),
    (bytes([0x08]) + bytes(8), "packet type"),
    (bytes([0x1B, 0, 0, 0, 0, 0, 0, 0, 2, 1]), "length"),
])
def test_parse_channel_data_received_rejects_malformed_frames(frame, match):
    with pytest.raises(ValueError, match=match):
        parse_channel_data_received(frame)
