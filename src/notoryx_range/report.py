from .analysis import summarize
from .models import Session

def markdown_report(session: Session) -> str:
    result = summarize(session)
    return "\n".join([
        f"# RANGE session {session.session_id}",
        "",
        f"- Protocol: {session.protocol}",
        f"- Profile: {session.profile_version}",
        f"- Device: {session.device_id}",
        "",
        "## Results",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Packets sent | {result.sent} |",
        f"| Packets received | {result.received} |",
        f"| Delivery ratio | {result.delivery_ratio * 100:.2f}% |",
        f"| Median latency | {result.latency_median_ms if result.latency_median_ms is not None else 'n/a'} ms |",
        "",
        "## Conditions",
        "",
        *[f"- {k}: {v}" for k, v in sorted(session.conditions.items())],
        "",
    ])
