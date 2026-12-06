"""Deterministic summaries calculated only from recorded observations."""
from dataclasses import dataclass
from statistics import mean, median
from .models import Session


@dataclass(frozen=True)
class Summary:
    sent: int
    received: int
    delivery_ratio: float
    latency_median_ms: float | None
    latency_mean_ms: float | None
    packet_loss_ratio: float
    latency_p95_ms: float | None
    latency_min_ms: float | None
    latency_max_ms: float | None
    rssi_median_dbm: float | None
    snr_median_db: float | None
    hops_median: float | None


def _percentile(values: list[float], percentile: float) -> float | None:
    """Return an interpolated percentile using the inclusive linear method."""
    if not values:
        return None
    ordered = sorted(values)
    position = (len(ordered) - 1) * percentile
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def summarize(session: Session) -> Summary:
    delivered = [item for item in session.observations if item.received]
    latencies = [float(item.latency_ms) for item in delivered if item.latency_ms is not None]
    rssi = [float(item.rssi_dbm) for item in delivered if item.rssi_dbm is not None]
    snr = [float(item.snr_db) for item in delivered if item.snr_db is not None]
    hops = [float(item.hops) for item in delivered if item.hops is not None]
    sent = len(session.observations)
    received = len(delivered)
    delivery_ratio = received / sent if sent else 0.0
    return Summary(
        sent=sent,
        received=received,
        delivery_ratio=delivery_ratio,
        latency_median_ms=median(latencies) if latencies else None,
        latency_mean_ms=mean(latencies) if latencies else None,
        packet_loss_ratio=(sent - received) / sent if sent else 0.0,
        latency_p95_ms=_percentile(latencies, 0.95),
        latency_min_ms=min(latencies) if latencies else None,
        latency_max_ms=max(latencies) if latencies else None,
        rssi_median_dbm=median(rssi) if rssi else None,
        snr_median_db=median(snr) if snr else None,
        hops_median=median(hops) if hops else None,
    )
