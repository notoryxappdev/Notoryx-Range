"""Descriptive summaries of received packet evidence."""
from dataclasses import dataclass
from statistics import median
from .received_packets import ReceivedPacket


@dataclass(frozen=True)
class ProtocolReceiveSummary:
    protocol: str
    packets: int
    unique_senders: int
    identified_packets: int
    packets_with_rssi: int
    packets_with_snr: int
    median_rssi_dbm: float | None
    median_snr_db: float | None


@dataclass(frozen=True)
class ReceivedPacketSummary:
    total_packets: int
    identified_packets: int
    unidentified_packets: int
    protocols: tuple[ProtocolReceiveSummary, ...]


def summarize_received_packets(packets: tuple[ReceivedPacket, ...] | list[ReceivedPacket]) -> ReceivedPacketSummary:
    """Summarize observed receive records; do not infer delivery or loss rates."""
    if not isinstance(packets, (tuple, list)):
        raise ValueError("packets must be a tuple or list")
    grouped: dict[str, list[ReceivedPacket]] = {}
    identified = 0
    for index, packet in enumerate(packets):
        if not isinstance(packet, ReceivedPacket):
            raise ValueError(f"item {index} must be a ReceivedPacket")
        grouped.setdefault(packet.protocol, []).append(packet)
        if packet.sender_id is not None and packet.packet_id is not None:
            identified += 1
    summaries = []
    for protocol, items in sorted(grouped.items()):
        rssi = [float(item.rssi_dbm) for item in items if item.rssi_dbm is not None]
        snr = [float(item.snr_db) for item in items if item.snr_db is not None]
        senders = {item.sender_id for item in items if item.sender_id is not None}
        summaries.append(ProtocolReceiveSummary(
            protocol=protocol,
            packets=len(items),
            unique_senders=len(senders),
            identified_packets=sum(item.sender_id is not None and item.packet_id is not None for item in items),
            packets_with_rssi=len(rssi),
            packets_with_snr=len(snr),
            median_rssi_dbm=median(rssi) if rssi else None,
            median_snr_db=median(snr) if snr else None,
        ))
    return ReceivedPacketSummary(
        total_packets=len(packets),
        identified_packets=identified,
        unidentified_packets=len(packets)-identified,
        protocols=tuple(summaries),
    )
