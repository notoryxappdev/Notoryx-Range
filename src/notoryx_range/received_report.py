"""Markdown reporting for receive-side packet evidence."""
from .received_dedup import audit_received_duplicates
from .received_packets import ReceivedPacket
from .received_summary import summarize_received_packets

def received_markdown_report(packets: tuple[ReceivedPacket, ...] | list[ReceivedPacket]) -> str:
    """Render descriptive receive evidence without implying transmission success."""
    if not isinstance(packets, (tuple, list)): raise ValueError("packets must be a tuple or list")
    summary = summarize_received_packets(packets)
    audit = audit_received_duplicates(packets)
    lines = ["# RANGE received-packet evidence", "", f"- Total receive records: {summary.total_packets}", f"- Records with explicit sender and packet identity: {summary.identified_packets}", f"- Records without complete identity: {summary.unidentified_packets}", "", "## Protocol breakdown", "", "| Protocol | Records | Unique senders | Identified | RSSI present | SNR present | Median RSSI (dBm) | Median SNR (dB) |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    if summary.protocols:
        for item in summary.protocols:
            lines.append(f"| {item.protocol} | {item.packets} | {item.unique_senders} | {item.identified_packets} | {item.packets_with_rssi} | {item.packets_with_snr} | {item.median_rssi_dbm if item.median_rssi_dbm is not None else 'n/a'} | {item.median_snr_db if item.median_snr_db is not None else 'n/a'} |")
    else: lines.append("| n/a | 0 | 0 | 0 | 0 | 0 | n/a | n/a |")
    lines.extend(["", "## Duplicate identity audit", "", f"- Duplicate records: {audit.duplicate_packets}", f"- Duplicate identity groups: {len(audit.groups)}", f"- Records without explicit identity: {audit.packets_without_identity}", f"- Payload-collision groups: {sum(g.payload_collision for g in audit.groups)}", "", "## Measurement boundaries", "", "- Receive counts are not transmission attempts or delivery ratios.", "- RSSI and SNR summaries use only values present in the receive records.", "- Missing telemetry is unavailable, not estimated.", "- Duplicate groups are audit findings; raw records are not removed.", "- Receive timestamps are local observation times; one-way latency is not inferred.", "- Software tests do not establish real-world RF performance.", ""])
    return "\n".join(lines)
