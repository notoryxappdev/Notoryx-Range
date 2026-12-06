"""Strict parsers for MeshCore Companion channel-message notifications."""
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class ChannelMessage:
    channel_index: int
    path_length: int
    text_type: int
    timestamp: datetime
    message: str
    snr_db: float | None


def parse_channel_message(frame: bytes) -> ChannelMessage:
    """Parse standard (0x08) and V3 (0x11) channel message frames."""
    if not isinstance(frame, bytes):
        raise ValueError("frame must be bytes")
    if not frame:
        raise ValueError("frame is empty")
    packet_type = frame[0]
    if packet_type == 0x08:
        offset = 1
        snr = None
        minimum = 8
    elif packet_type == 0x11:
        offset = 4  # packet type, SNR, and two reserved bytes
        if len(frame) < 11:
            raise ValueError("V3 channel message is shorter than 11 bytes")
        raw_snr = frame[1] if frame[1] < 128 else frame[1] - 256
        snr = raw_snr / 4.0
        minimum = 11
    else:
        raise ValueError("unsupported MeshCore channel message packet type")
    if len(frame) < minimum:
        raise ValueError("channel message is shorter than its header")
    channel_index, path_length, text_type = frame[offset:offset + 3]
    timestamp_seconds = int.from_bytes(frame[offset + 3:offset + 7], "little")
    try:
        message = frame[offset + 7:].decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("channel message text is not valid UTF-8") from exc
    timestamp = datetime.fromtimestamp(timestamp_seconds, tz=timezone.utc)
    return ChannelMessage(channel_index, path_length, text_type, timestamp, message, snr)
