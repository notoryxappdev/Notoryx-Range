"""Descriptive comparison of two receive-capture bundles."""
from dataclasses import dataclass
from .received_capture import ReceivedCapture
from .received_summary import summarize_received_packets

@dataclass(frozen=True)
class ReceivedCaptureComparison:
    before_capture_id: str
    after_capture_id: str
    protocol: str
    before_packets: int
    after_packets: int
    packet_count_delta: int
    before_identified_packets: int
    after_identified_packets: int
    before_median_rssi_dbm: float | None
    after_median_rssi_dbm: float | None
    median_rssi_delta_db: float | None
    before_median_snr_db: float | None
    after_median_snr_db: float | None
    median_snr_delta_db: float | None

def compare_received_captures(before: ReceivedCapture, after: ReceivedCapture) -> ReceivedCaptureComparison:
    """Compare observed receive summaries; do not normalize for duration or claim range."""
    if not isinstance(before,ReceivedCapture) or not isinstance(after,ReceivedCapture):
        raise ValueError("before and after must be ReceivedCapture records")
    if before.protocol != after.protocol:
        raise ValueError("captures must use the same protocol")
    a=summarize_received_packets(before.packets)
    b=summarize_received_packets(after.packets)
    sa=a.protocols[0] if a.protocols else None
    sb=b.protocols[0] if b.protocols else None
    ar=sa.median_rssi_dbm if sa else None
    br=sb.median_rssi_dbm if sb else None
    an=sa.median_snr_db if sa else None
    bn=sb.median_snr_db if sb else None
    return ReceivedCaptureComparison(before.capture_id,after.capture_id,before.protocol,
        a.total_packets,b.total_packets,b.total_packets-a.total_packets,
        a.identified_packets,b.identified_packets,ar,br,(br-ar) if ar is not None and br is not None else None,
        an,bn,(bn-an) if an is not None and bn is not None else None)
