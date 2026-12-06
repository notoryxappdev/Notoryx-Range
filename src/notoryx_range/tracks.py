"""Validated GPS route tracks and measured geodesic distance utilities."""
from dataclasses import dataclass
from datetime import datetime
import math

_EARTH_RADIUS_M = 6_371_008.8


@dataclass(frozen=True)
class TrackPoint:
    recorded_at: datetime
    latitude: float
    longitude: float
    altitude_m: float | None = None
    accuracy_m: float | None = None

    def __post_init__(self):
        if not isinstance(self.recorded_at, datetime) or self.recorded_at.tzinfo is None or self.recorded_at.utcoffset() is None:
            raise ValueError("recorded_at must be timezone-aware")
        for name, value, low, high in (
            ("latitude", self.latitude, -90, 90),
            ("longitude", self.longitude, -180, 180),
        ):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
                raise ValueError(f"{name} must be a finite coordinate in range [{low}, {high}]")
        for name, value in (("altitude_m", self.altitude_m), ("accuracy_m", self.accuracy_m)):
            if value is not None and (
                isinstance(value, bool) or not isinstance(value, (int, float))
                or not math.isfinite(value) or (name == "accuracy_m" and value < 0)
            ):
                raise ValueError(f"{name} must be a finite number" + (" >= 0" if name == "accuracy_m" else "") + " or None")


@dataclass(frozen=True)
class RouteTrack:
    route_id: str
    points: tuple[TrackPoint, ...]

    def __post_init__(self):
        if not isinstance(self.route_id, str) or not self.route_id.strip():
            raise ValueError("route_id must be a non-empty string")
        if not isinstance(self.points, tuple) or any(not isinstance(p, TrackPoint) for p in self.points):
            raise ValueError("points must be a tuple of TrackPoint records")
        if any(a.recorded_at > b.recorded_at for a, b in zip(self.points, self.points[1:])):
            raise ValueError("track point timestamps must be chronological")


def distance_between_m(first: TrackPoint, second: TrackPoint) -> float:
    """Calculate great-circle surface distance; altitude is not included."""
    if not isinstance(first, TrackPoint) or not isinstance(second, TrackPoint):
        raise ValueError("distance inputs must be TrackPoint records")
    lat1, lat2 = math.radians(first.latitude), math.radians(second.latitude)
    dlat = lat2 - lat1
    dlon = math.radians(second.longitude - first.longitude)
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * _EARTH_RADIUS_M * math.asin(math.sqrt(min(1.0, a)))


def route_distance_m(track: RouteTrack) -> float:
    """Sum distances between consecutive recorded fixes; no gap interpolation."""
    if not isinstance(track, RouteTrack):
        raise ValueError("track must be a RouteTrack")
    return sum(distance_between_m(a, b) for a, b in zip(track.points, track.points[1:]))
