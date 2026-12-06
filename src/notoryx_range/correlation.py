"""Timestamp-based correlation of packet events with recorded GPS fixes."""
from dataclasses import dataclass
from datetime import timedelta
from .execution import PacketEvent, validate_event_stream
from .tracks import RouteTrack, TrackPoint

@dataclass(frozen=True)
class EventTrackMatch:
    """An event and its nearest eligible recorded GPS fix."""
    event: PacketEvent
    track_point: TrackPoint | None
    offset_seconds: float | None

    @property
    def matched(self) -> bool:
        return self.track_point is not None

def correlate_events_to_track(events: tuple[PacketEvent, ...], track: RouteTrack, *, tolerance: timedelta) -> tuple[EventTrackMatch, ...]:
    """Associate events with existing fixes; positive offset means fix is later.

    Unmatched events remain in the output. Equidistant fixes choose the earlier
    timestamp. No coordinate interpolation or physical-location claim is made.
    """
    if not isinstance(track, RouteTrack):
        raise ValueError("track must be a RouteTrack")
    if not isinstance(tolerance, timedelta) or tolerance < timedelta(0):
        raise ValueError("tolerance must be a non-negative timedelta")
    validated = validate_event_stream(events)
    results = []
    for event in validated:
        if not track.points:
            results.append(EventTrackMatch(event, None, None))
            continue
        nearest = min(track.points, key=lambda p: (abs((p.recorded_at-event.occurred_at).total_seconds()), p.recorded_at))
        offset = (nearest.recorded_at-event.occurred_at).total_seconds()
        results.append(EventTrackMatch(event, nearest, offset) if abs(offset) <= tolerance.total_seconds() else EventTrackMatch(event, None, None))
    return tuple(results)
