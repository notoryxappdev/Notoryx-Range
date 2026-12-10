"""Per-sender descriptive summaries for receive-side packet evidence."""
from dataclasses import dataclass
from datetime import datetime
from statistics import median
from .received_packets import ReceivedPacket

@dataclass(frozen=True)
class SenderReceiveSummary:
    protocol: str
    sender_id: int | str | None
    packets: int
    identified_packets: int
    unique_packet_ids: int
    first_received_at: datetime
    last_received_at: datetime
    median_rssi_dbm: float | None
    median_snr_db: float | None

def summarize_received_senders(packets: tuple[ReceivedPacket, ...] | list[ReceivedPacket]) -> tuple[SenderReceiveSummary, ...]:
    """Group by explicit protocol and sender; keep unknown senders in a None group."""
    if not isinstance(packets, (tuple, list)): raise ValueError("packets must be a tuple or list")
    grouped = {}
    for i, packet in enumerate(packets):
        if not isinstance(packet, ReceivedPacket): raise ValueError(f"packets[{i}] must be a ReceivedPacket")
        grouped.setdefault((packet.protocol, packet.sender_id), []).append(packet)
    result = []
    for (protocol, sender_id), items in sorted(grouped.items(), key=lambda pair: (pair[0][0], pair[0][1] is not None, type(pair[0][1]).__name__, str(pair[0][1]))):
        rssi = [float(p.rssi_dbm) for p in items if p.rssi_dbm is not None]
        snr = [float(p.snr_db) for p in items if p.snr_db is not None]
        packet_ids = {p.packet_id for p in items if p.packet_id is not None}
        result.append(SenderReceiveSummary(protocol, sender_id, len(items),
            sum(p.packet_id is not None and p.sender_id is not None for p in items),
            len(packet_ids), min(p.received_at for p in items), max(p.received_at for p in items),
            median(rssi) if rssi else None, median(snr) if snr else None))
    return tuple(result)
