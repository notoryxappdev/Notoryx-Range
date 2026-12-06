from datetime import datetime, timedelta, timezone
import pytest
from notoryx_range.tracks import RouteTrack, TrackPoint, distance_between_m, route_distance_m

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)

def point(seconds, lat, lon, **kwargs):
    return TrackPoint(T0 + timedelta(seconds=seconds), lat, lon, **kwargs)

def test_route_distance_sums_consecutive_gps_fixes():
    track = RouteTrack("route-1", (point(0, 0, 0), point(1, 0, 1), point(2, 0, 2)))
    assert route_distance_m(track) == pytest.approx(222390, rel=0.001)

def test_single_point_and_empty_tracks_have_zero_distance():
    assert route_distance_m(RouteTrack("empty", ())) == 0
    assert route_distance_m(RouteTrack("one", (point(0, 10, 10),))) == 0

def test_distance_is_symmetric_and_zero_for_same_fix():
    a, b = point(0, 40, -73), point(1, 41, -72)
    assert distance_between_m(a, b) == pytest.approx(distance_between_m(b, a))
    assert distance_between_m(a, a) == 0

def test_rejects_invalid_coordinates_and_accuracy():
    with pytest.raises(ValueError, match="latitude"):
        point(0, 91, 0)
    with pytest.raises(ValueError, match="longitude"):
        point(0, 0, 181)
    with pytest.raises(ValueError, match="accuracy_m"):
        point(0, 0, 0, accuracy_m=-1)

def test_route_requires_chronological_timestamps():
    with pytest.raises(ValueError, match="chronological"):
        RouteTrack("route", (point(2, 0, 0), point(1, 0, 1)))

def test_gps_timestamp_must_be_timezone_aware():
    with pytest.raises(ValueError, match="timezone-aware"):
        TrackPoint(datetime(2026, 1, 1), 0, 0)
