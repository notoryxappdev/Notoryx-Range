"""Deterministic JSONL persistence for receive-side packet evidence."""
import base64
import binascii
import json
from collections.abc import Iterable, Iterator
from datetime import datetime
from typing import Any

from .received_packets import ReceivedPacket


def received_packet_to_dict(packet: ReceivedPacket) -> dict[str, Any]:
    if not isinstance(packet, ReceivedPacket):
        raise ValueError("packet must be a ReceivedPacket")
    return {
        "protocol": packet.protocol,
        "received_at": packet.received_at.isoformat(),
        "payload_base64": base64.b64encode(packet.payload).decode("ascii"),
        "sender_id": packet.sender_id,
        "packet_id": packet.packet_id,
        "channel": packet.channel,
        "portnum": packet.portnum,
        "data_type": packet.data_type,
        "rssi_dbm": packet.rssi_dbm,
        "snr_db": packet.snr_db,
        "path_length": packet.path_length,
        "metadata": packet.metadata,
    }


def received_packet_from_dict(value: dict[str, Any]) -> ReceivedPacket:
    if not isinstance(value, dict):
        raise ValueError("packet payload must be a JSON object")
    allowed = {
        "protocol", "received_at", "payload_base64", "sender_id", "packet_id",
        "channel", "portnum", "data_type", "rssi_dbm", "snr_db", "path_length",
        "metadata",
    }
    unknown = value.keys() - allowed
    required = {"protocol", "received_at", "payload_base64"}
    missing = required - value.keys()
    if missing:
        raise ValueError(f"packet is missing required fields: {sorted(missing)}")
    if unknown:
        raise ValueError(f"packet contains unsupported fields: {sorted(unknown)}")
    if not isinstance(value["received_at"], str):
        raise ValueError("received_at must be an ISO-8601 string")
    try:
        received_at = datetime.fromisoformat(value["received_at"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("received_at must be a valid ISO-8601 timestamp") from exc
    encoded = value["payload_base64"]
    if not isinstance(encoded, str):
        raise ValueError("payload_base64 must be a string")
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("payload_base64 must contain valid base64") from exc
    return ReceivedPacket(
        protocol=value["protocol"],
        received_at=received_at,
        payload=payload,
        sender_id=value.get("sender_id"),
        packet_id=value.get("packet_id"),
        channel=value.get("channel"),
        portnum=value.get("portnum"),
        data_type=value.get("data_type"),
        rssi_dbm=value.get("rssi_dbm"),
        snr_db=value.get("snr_db"),
        path_length=value.get("path_length"),
        metadata=value.get("metadata", {}),
    )


def received_packet_to_json(packet: ReceivedPacket) -> str:
    return json.dumps(
        received_packet_to_dict(packet), sort_keys=True, separators=(",", ":"),
        allow_nan=False,
    )


def received_packet_from_json(payload: str) -> ReceivedPacket:
    if not isinstance(payload, str):
        raise ValueError("payload must be a JSON string")
    try:
        value = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("payload must contain valid JSON") from exc
    return received_packet_from_dict(value)


def iter_received_packets_jsonl(source: str | Iterable[str]) -> Iterator[ReceivedPacket]:
    """Yield validated packets; malformed nonblank lines fail with line number."""
    if isinstance(source, str):
        lines = source.splitlines()
    else:
        try:
            lines = iter(source)
        except TypeError as exc:
            raise ValueError("source must be text or an iterable of text lines") from exc
    for line_number, line in enumerate(lines, start=1):
        if not isinstance(line, str):
            raise ValueError(f"line {line_number}: archive lines must be strings")
        if not line.strip():
            continue
        try:
            yield received_packet_from_json(line)
        except ValueError as exc:
            raise ValueError(f"line {line_number}: {exc}") from exc


def received_packets_to_jsonl(packets: Iterable[ReceivedPacket]) -> str:
    lines: list[str] = []
    for index, packet in enumerate(packets, start=1):
        if not isinstance(packet, ReceivedPacket):
            raise ValueError(f"item {index} must be a ReceivedPacket")
        lines.append(received_packet_to_json(packet))
    return "\n".join(lines) + ("\n" if lines else "")
