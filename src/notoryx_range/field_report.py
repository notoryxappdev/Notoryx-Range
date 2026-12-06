"""Combined field report for RANGE session, packet execution, and GPS route."""
from .execution import PacketEvent, summarize_execution
from .models import Session
from .report import markdown_report
from .tracks import RouteTrack, route_distance_m

def field_markdown_report(session: Session, *, events: tuple[PacketEvent,...] | None=None, track: RouteTrack | None=None) -> str:
    """Render session results with optional independent execution and GPS evidence."""
    if not isinstance(session,Session): raise ValueError("session must be a Session")
    if events is not None and not isinstance(events,tuple):
        raise ValueError("events must be a tuple of PacketEvent records or None")
    execution=summarize_execution(events) if events is not None else None
    if track is not None and not isinstance(track,RouteTrack):
        raise ValueError("track must be a RouteTrack or None")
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
    lines.extend(["","### Evidence boundaries","",
        "- Packet lifecycle counts use only explicit packet events; planned packets are not counted as attempts.",
        "- Route distance sums consecutive recorded GPS fixes and does not interpolate gaps.",
        "- This report does not infer packet coordinates or claim a route fix is the physical location of a transmission.",
        "- Software validation does not establish real-world RF performance.",""])
    return "\n".join(lines)
