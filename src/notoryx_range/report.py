"""Human-readable session reports with explicit missing-data behavior."""
from .analysis import summarize
from .models import Session


def _display(value: float | int | None, suffix: str = "") -> str:
    return "n/a" if value is None else f"{value}{suffix}"


def markdown_report(session: Session) -> str:
    result = summarize(session)
    delivery = "n/a (no transmission attempts)" if result.sent == 0 else f"{result.delivery_ratio * 100:.2f}%"
    return "\n".join([
        f"# RANGE session {session.session_id}",
        "",
        f"- Schema version: {session.schema_version}",
        f"- Protocol: {session.protocol}",
        f"- Profile: {session.profile_version}",
        f"- Device: {session.device_id}",
        f"- Started: {session.started_at.isoformat()}",
        "",
        "## Results",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Packets attempted | {result.sent} |",
        f"| Packets received | {result.received} |",
        f"| Delivery ratio | {delivery} |",
        f"| Packet loss | {_display(result.packet_loss_ratio * 100 if result.sent else None, '%')} |",
        f"| Median latency | {_display(result.latency_median_ms, ' ms')} |",
        f"| Mean latency | {_display(result.latency_mean_ms, ' ms')} |",
        f"| 95th percentile latency | {_display(result.latency_p95_ms, ' ms')} |",
        f"| Minimum / maximum latency | {_display(result.latency_min_ms, ' / ' + str(result.latency_max_ms) + ' ms' if result.latency_max_ms is not None else '')} |",
        f"| Median RSSI | {_display(result.rssi_median_dbm, ' dBm')} |",
        f"| Median SNR | {_display(result.snr_median_db, ' dB')} |",
        f"| Median hops | {_display(result.hops_median)} |",
        "",
        "## Conditions",
        "",
        *([f"- {key}: {value}" for key, value in sorted(session.conditions.items())] or ["- Not recorded"]),
        "",
        "## Measurement integrity",
        "",
        "- Summaries use only values present in the captured observations.",
        "- Missing RSSI, SNR, hop, and latency values are reported as unavailable; they are not estimated.",
        "- Failed deliveries remain included in the attempted-packet denominator.",
        "- This report describes this session only; it is not a universal range or device-performance claim.",
        "",
    ])
