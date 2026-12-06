"""Small, validated MeshCore Companion command and response codecs.

These helpers encode protocol payloads only. They do not open serial/BLE
transports or transmit radio packets.
"""
from dataclasses import dataclass


def app_start_command(application_name: str = "NOTORYX RANGE") -> bytes:
    if not isinstance(application_name, str):
        raise ValueError("application_name must be a string")
    encoded = application_name.encode("utf-8")
    if len(encoded) > 248:
        raise ValueError("application_name is too long for a companion command")
    return b"\x01" + bytes(7) + encoded


def device_query_command(protocol_version: int = 3) -> bytes:
    if isinstance(protocol_version, bool) or not isinstance(protocol_version, int) or not 0 <= protocol_version <= 255:
        raise ValueError("protocol_version must be an integer from 0 through 255")
    return bytes((0x16, protocol_version))


@dataclass(frozen=True)
class ChannelDataReceived:
    snr_db: float
    channel_index: int
    path_length: int
    data_type: int
    payload: bytes


def parse_channel_data_received(frame: bytes) -> ChannelDataReceived:
    """Parse RESP_CODE_CHANNEL_DATA_RECV (0x1B), preserving payload bytes."""
    if not isinstance(frame, bytes):
        raise ValueError("frame must be bytes")
    if len(frame) < 9:
        raise ValueError("channel data response is shorter than 9 bytes")
    if frame[0] != 0x1B:
        raise ValueError("unexpected MeshCore packet type")
    payload_length = frame[8]
    if len(frame) != 9 + payload_length:
        raise ValueError("channel data payload length does not match frame length")
    signed_snr = frame[1] if frame[1] < 128 else frame[1] - 256
    return ChannelDataReceived(
        snr_db=signed_snr / 4.0,
        channel_index=frame[4],
        path_length=frame[5],
        data_type=int.from_bytes(frame[6:8], "little"),
        payload=frame[9:],
    )
