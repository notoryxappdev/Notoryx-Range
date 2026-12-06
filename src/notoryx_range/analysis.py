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

def summarize(session: Session) -> Summary:
    delivered = [o for o in session.observations if o.received]
    latencies = [o.latency_ms for o in delivered if o.latency_ms is not None]
    sent = len(session.observations)
    return Summary(sent, len(delivered), len(delivered) / sent if sent else 0.0,
                   median(latencies) if latencies else None,
                   mean(latencies) if latencies else None)
