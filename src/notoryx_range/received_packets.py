"""Receive-side evidence records shared by MeshCore and Meshtastic adapters."""
from dataclasses import dataclass, field
from datetime import datetime
import json
import math
from typing import Any

from .meshcore_messages import ChannelMessage
from .meshcore_protocol import ChannelDataReceived
from .meshtastic_packets import MeshtasticReceivedPacket


def _optional_number(value: float | None, name: str) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number or None")


@dataclass(frozen=True)
class ReceivedPacket:
    """A packet observed at the receiver; not an attempted-send observation.

    The receive timestamp is the local callback time. Embedded sender timestamps
    remain metadata and are never substituted for receive time or latency.
    """

    protocol: str
    received_at: datetime
    payload: bytes
    sender_id: int | str | None = None
    packet_id: int | str | None = None
    channel: int | None = None
    portnum: int | str | None = None
    data_type: int | None = None
    rssi_dbm: float | None = None
    snr_db: float | None = None
    path_length: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.protocol, str) or not self.protocol.strip():
            raise ValueError("protocol must be a non-empty string")
        if not isinstance(self.received_at, datetime) or self.received_at.tzinfo is None or self.received_at.utcoffset() is None:
            raise ValueError("received_at must be timezone-aware")
        if not isinstance(self.payload, bytes):
            raise ValueError("payload must be bytes")
        for name in ("sender_id", "packet_id"):
            value = getattr(self, name)
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, str))):
                raise ValueError(f"{name} must be an integer, string, or None")
        if self.channel is not None and (isinstance(self.channel, bool) or not isinstance(self.channel, int) or self.channel < 0):
            raise ValueError("channel must be a non-negative integer or None")
        if self.data_type is not None and (isinstance(self.data_type, bool) or not isinstance(self.data_type, int) or not 0 <= self.data_type <= 65535):
            raise ValueError("data_type must be an unsigned 16-bit integer or None")
        if self.path_length is not None and (isinstance(self.path_length, bool) or not isinstance(self.path_length, int) or self.path_length < 0):
            raise ValueError("path_length must be a non-negative integer or None")
        _optional_number(self.rssi_dbm, "rssi_dbm")
        _optional_number(self.snr_db, "snr_db")
        if not isinstance(self.metadata, dict):
            raise ValueError("metadata must be a dictionary")
        try:
            json.dumps(self.metadata, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError("metadata must contain finite JSON-compatible values") from exc


def from_meshtastic(packet: MeshtasticReceivedPacket) -> ReceivedPacket:
    """Convert a normalized Meshtastic callback packet without inferring telemetry."""
    if not isinstance(packet, MeshtasticReceivedPacket):
        raise ValueError("packet must be a MeshtasticReceivedPacket")
    return ReceivedPacket(
        protocol="meshtastic",
        received_at=packet.received_at,
        payload=packet.payload,
        sender_id=packet.sender_id,
        packet_id=packet.packet_id,
        channel=packet.channel,
        portnum=packet.portnum,
        rssi_dbm=packet.rssi_dbm,
        snr_db=packet.snr_db,
    )


def from_meshcore_channel_data(
    packet: ChannelDataReceived, *, received_at: datetime,
    sender_id: int | str | None = None, packet_id: int | str | None = None,
) -> ReceivedPacket:
    """Convert a MeshCore channel datagram; path length is not a hop count."""
    if not isinstance(packet, ChannelDataReceived):
        raise ValueError("packet must be a ChannelDataReceived")
    return ReceivedPacket(
        protocol="meshcore",
        received_at=received_at,
        payload=packet.payload,
        sender_id=sender_id,
        packet_id=packet_id,
        channel=packet.channel_index,
        data_type=packet.data_type,
        snr_db=packet.snr_db,
        path_length=packet.path_length,
    )


def from_meshcore_channel_message(
    packet: ChannelMessage, *, received_at: datetime,
    sender_id: int | str | None = None, packet_id: int | str | None = None,
) -> ReceivedPacket:
    """Convert a MeshCore text message while preserving its sender timestamp."""
    if not isinstance(packet, ChannelMessage):
        raise ValueError("packet must be a ChannelMessage")
    return ReceivedPacket(
        protocol="meshcore",
        received_at=received_at,
        payload=packet.message.encode("utf-8"),
        sender_id=sender_id,
        packet_id=packet_id,
        channel=packet.channel_index,
        snr_db=packet.snr_db,
        path_length=packet.path_length,
        metadata={
            "text_type": packet.text_type,
            "origin_timestamp": packet.timestamp.isoformat(),
        },
    )
