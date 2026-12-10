"""Deterministic filters for receive-side packet evidence."""
from datetime import datetime
from .received_packets import ReceivedPacket


def query_received_packets(
    packets: tuple[ReceivedPacket, ...] | list[ReceivedPacket], *,
    protocol: str | None = None, sender_id: int | str | None = None,
    channel: int | None = None, received_after: datetime | None = None,
    received_before: datetime | None = None, require_rssi: bool = False,
    require_snr: bool = False,
) -> tuple[ReceivedPacket, ...]:
    """Filter packets without changing order or interpreting missing telemetry."""
    if not isinstance(packets, (tuple, list)):
        raise ValueError("packets must be a tuple or list")
    for name, value in (("received_after", received_after), ("received_before", received_before)):
        if value is not None and (not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None):
            raise ValueError(f"{name} must be timezone-aware")
    if received_after is not None and received_before is not None and received_after > received_before:
        raise ValueError("received_after cannot be later than received_before")
    if protocol is not None and (not isinstance(protocol, str) or not protocol.strip()):
        raise ValueError("protocol must be a non-empty string or None")
    if channel is not None and (isinstance(channel, bool) or not isinstance(channel, int) or channel < 0):
        raise ValueError("channel must be a non-negative integer or None")
    if not isinstance(require_rssi, bool) or not isinstance(require_snr, bool):
        raise ValueError("telemetry requirements must be booleans")
    result = []
    for index, packet in enumerate(packets):
        if not isinstance(packet, ReceivedPacket):
            raise ValueError(f"item {index} must be a ReceivedPacket")
        if protocol is not None and packet.protocol != protocol:
            continue
        if sender_id is not None and packet.sender_id != sender_id:
            continue
        if channel is not None and packet.channel != channel:
            continue
        if received_after is not None and packet.received_at < received_after:
            continue
        if received_before is not None and packet.received_at > received_before:
            continue
        if require_rssi and packet.rssi_dbm is None:
            continue
        if require_snr and packet.snr_db is None:
            continue
        result.append(packet)
    return tuple(result)
