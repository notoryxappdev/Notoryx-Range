"""Combined field report for session, packet execution, GPS route, and receive evidence."""
from .execution import PacketEvent, summarize_execution
from .models import Session
from .report import markdown_report
from .tracks import RouteTrack, route_distance_m
from .received_packets import ReceivedPacket
from .received_summary import summarize_received_packets
from .received_dedup import audit_received_duplicates

def field_markdown_report(session: Session, *, events: tuple[PacketEvent,...] | None=None,
                          track: RouteTrack | None=None,
                          received_packets: tuple[ReceivedPacket,...] | list[ReceivedPacket] | None=None) -> str:
    """Render independent evidence sources without inferring cross-source facts."""
    if not isinstance(session,Session): raise ValueError("session must be a Session")
    if events is not None and not isinstance(events,tuple):
        raise ValueError("events must be a tuple of PacketEvent records or None")
    execution=summarize_execution(events) if events is not None else None
    if track is not None and not isinstance(track,RouteTrack):
        raise ValueError("track must be a RouteTrack or None")
    if received_packets is not None:
        if not isinstance(received_packets,(tuple,list)):
            raise ValueError("received_packets must be a tuple or list of ReceivedPacket records or None")
        receive_summary=summarize_received_packets(received_packets)
        receive_audit=audit_received_duplicates(received_packets)
    else:
        receive_summary=None
        receive_audit=None
    lines=[markdown_report(session).rstrip(),"","## Field evidence"]
    if execution is None:
        lines.extend(["","### Packet execution","","Not supplied."])
    else:
        lines.extend(["","### Packet execution","","| Lifecycle metric | Count |","|---|---:|",
            f"| Planned (not yet attempted) | {execution.planned} |",
            f"| Attempted | {execution.attempted} |",f"| Delivered | {execution.delivered} |",
            f"| Failed | {execution.failed} |",f"| Timed out | {execution.timed_out} |",
            f"| Unresolved planned packets | {execution.unresolved} |"])
    if track is None:
        lines.extend(["","### GPS route","","Not supplied."])
    else:
        lines.extend(["","### GPS route","",f"- Route ID: {track.route_id}",
            f"- Recorded GPS fixes: {len(track.points)}",
            f"- Recorded route distance: {route_distance_m(track):.1f} m",
            f"- First fix: {track.points[0].recorded_at.isoformat() if track.points else 'n/a'}",
            f"- Last fix: {track.points[-1].recorded_at.isoformat() if track.points else 'n/a'}"])
    if receive_summary is None:
        lines.extend(["","### Received-packet evidence","","Not supplied."])
    else:
        lines.extend(["","### Received-packet evidence","",
            f"- Receive records: {receive_summary.total_packets}",
            f"- Records with complete identity: {receive_summary.identified_packets}",
            f"- Records without complete identity: {receive_summary.unidentified_packets}",
            f"- Duplicate identity groups: {len(receive_audit.groups)}",
            f"- Duplicate records: {receive_audit.duplicate_packets}",
            "", "| Protocol | Records | RSSI present | SNR present | Median RSSI (dBm) | Median SNR (dB) |",
            "|---|---:|---:|---:|---:|---:|"])
        for item in receive_summary.protocols:
            lines.append(f"| {item.protocol} | {item.packets} | {item.packets_with_rssi} | {item.packets_with_snr} | {item.median_rssi_dbm if item.median_rssi_dbm is not None else 'n/a'} | {item.median_snr_db if item.median_snr_db is not None else 'n/a'} |")
        if not receive_summary.protocols:
            lines.append("| n/a | 0 | 0 | 0 | n/a | n/a |")
    lines.extend(["","### Evidence boundaries","",
        "- Packet lifecycle counts use only explicit packet events; planned packets are not counted as attempts.",
        "- Route distance sums consecutive recorded GPS fixes and does not interpolate gaps.",
        "- Receive records are independent observations; they are not automatically matched to attempted transmissions.",
        "- Receive counts do not establish delivery ratios or packet loss; no one-way latency is inferred.",
        "- This report does not infer packet coordinates or claim a route fix is the physical location of a transmission.",
        "- Software validation does not establish real-world RF performance.",""])
    return "\n".join(lines)
