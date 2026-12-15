"""Normalize received packet dictionaries from the official Meshtastic Python API."""
from dataclasses import dataclass
from datetime import datetime
from typing import Any
import math


@dataclass(frozen=True)
class MeshtasticReceivedPacket:
    received_at: datetime
    packet_id: int | str | None
    sender_id: int | str | None
    payload: bytes
    portnum: int | str | None
    channel: int | None
    rssi_dbm: float | None
    snr_db: float | None


def _optional_number(value: Any, name: str) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number or None")
    return float(value)


def normalize_meshtastic_packet(packet: dict[str, Any], *, received_at: datetime) -> MeshtasticReceivedPacket:
    """Normalize one callback packet; timestamp it at callback receipt time.

    No transmit time, latency, delivery acknowledgment, or hop count is inferred.
    """
    if not isinstance(packet, dict):
        raise ValueError("packet must be a dictionary")
    if not isinstance(received_at, datetime) or received_at.tzinfo is None or received_at.utcoffset() is None:
        raise ValueError("received_at must be timezone-aware")
    decoded = packet.get("decoded") or {}
    if not isinstance(decoded, dict):
        raise ValueError("decoded must be a dictionary when present")
    if "payload" in decoded:
        # The meshtastic Python API places payload bytes directly under "decoded".
        payload = decoded["payload"]
    else:
        data = decoded.get("data") or {}
        if not isinstance(data, dict):
            raise ValueError("decoded.data must be a dictionary when present")
        payload = data.get("payload", b"")
    if isinstance(payload, bytearray):
        payload = bytes(payload)
    if not isinstance(payload, bytes):
        raise ValueError("decoded payload must be bytes when present")
    sender_id = packet.get("fromId", packet.get("from"))
    packet_id = packet.get("id")
    portnum = decoded.get("portnum")
    channel = packet.get("channel")
    if channel is not None and (isinstance(channel, bool) or not isinstance(channel, int) or channel < 0):
        raise ValueError("channel must be a non-negative integer or None")
    return MeshtasticReceivedPacket(
        received_at=received_at,
        packet_id=packet_id,
        sender_id=sender_id,
        payload=payload,
        portnum=portnum,
        channel=channel,
        rssi_dbm=_optional_number(packet.get("rxRssi"), "rxRssi"),
        snr_db=_optional_number(packet.get("rxSnr"), "rxSnr"),
    )
