"""Completeness audit for received-packet evidence."""
from dataclasses import dataclass
from .received_packets import ReceivedPacket

@dataclass(frozen=True)
class ReceivedQualityAudit:
    total_packets: int
    packets_without_sender: int
    packets_without_packet_id: int
    packets_without_identity: int
    packets_without_rssi: int
    packets_without_snr: int
    packets_with_empty_payload: int

def audit_received_quality(packets: tuple[ReceivedPacket, ...] | list[ReceivedPacket]) -> ReceivedQualityAudit:
    """Count missing evidence fields without assigning quality scores or estimates."""
    if not isinstance(packets, (tuple, list)): raise ValueError("packets must be a tuple or list")
    for i, packet in enumerate(packets):
        if not isinstance(packet, ReceivedPacket): raise ValueError(f"packets[{i}] must be a ReceivedPacket")
    return ReceivedQualityAudit(
        total_packets=len(packets),
        packets_without_sender=sum(p.sender_id is None for p in packets),
        packets_without_packet_id=sum(p.packet_id is None for p in packets),
        packets_without_identity=sum(p.sender_id is None or p.packet_id is None for p in packets),
        packets_without_rssi=sum(p.rssi_dbm is None for p in packets),
        packets_without_snr=sum(p.snr_db is None for p in packets),
        packets_with_empty_payload=sum(not p.payload for p in packets),
    )
