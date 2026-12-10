"""Fixed-window summaries of observed receive-side packet evidence."""
from dataclasses import dataclass
from datetime import datetime, timedelta
from statistics import median
import math
from .received_packets import ReceivedPacket

@dataclass(frozen=True)
class ReceiveBucket:
    index: int
    starts_at: datetime
    ends_at: datetime
    packets: int
    identified_packets: int
    median_rssi_dbm: float | None
    median_snr_db: float | None

def summarize_receive_timeline(packets, *, starts_at: datetime, interval: timedelta) -> tuple[ReceiveBucket, ...]:
    """Bucket observed packets into [start, end) windows; omit empty buckets."""
    if not isinstance(starts_at, datetime) or starts_at.tzinfo is None or starts_at.utcoffset() is None:
        raise ValueError("starts_at must be timezone-aware")
    if not isinstance(interval, timedelta) or interval <= timedelta(0):
        raise ValueError("interval must be a positive timedelta")
    if not isinstance(packets, (tuple, list)): raise ValueError("packets must be a tuple or list")
    grouped = {}
    seconds = interval.total_seconds()
    for i, packet in enumerate(packets):
        if not isinstance(packet, ReceivedPacket): raise ValueError(f"packets[{i}] must be a ReceivedPacket")
        offset = (packet.received_at - starts_at).total_seconds()
        if offset < 0: continue
        index = math.floor(offset / seconds)
        grouped.setdefault(index, []).append(packet)
    result = []
    for index, items in sorted(grouped.items()):
        rssi = [float(p.rssi_dbm) for p in items if p.rssi_dbm is not None]
        snr = [float(p.snr_db) for p in items if p.snr_db is not None]
        result.append(ReceiveBucket(index, starts_at + interval * index, starts_at + interval * (index + 1),
            len(items), sum(p.sender_id is not None and p.packet_id is not None for p in items),
            median(rssi) if rssi else None, median(snr) if snr else None))
    return tuple(result)
