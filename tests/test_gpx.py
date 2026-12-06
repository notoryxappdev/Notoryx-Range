from datetime import datetime, timezone
import pytest
from notoryx_range.gpx import track_from_gpx, track_to_gpx
from notoryx_range.tracks import RouteTrack, TrackPoint

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)

def test_gpx_round_trip_preserves_track_points():
    track = RouteTrack("route & test", (
        TrackPoint(T0, 41.2, -73.1, altitude_m=12.5),
        TrackPoint(T0.replace(minute=1), 41.3, -73.2),
    ))
    restored = track_from_gpx(track_to_gpx(track))
    assert restored == track

def test_gpx_escapes_route_name_and_round_trips():
    track = RouteTrack("A < B & C", ())
    assert track_from_gpx(track_to_gpx(track)).route_id == track.route_id

def test_gpx_rejects_malformed_xml_and_wrong_namespace():
    with pytest.raises(ValueError, match="valid GPX"):
        track_from_gpx("<gpx>")
    with pytest.raises(ValueError, match="namespace"):
        track_from_gpx("<gpx/>")

def test_gpx_requires_track_and_segment():
    ns = "http://www.topografix.com/GPX/1/1"
    with pytest.raises(ValueError, match="no track"):
        track_from_gpx(f'<gpx xmlns="{ns}"/>')
    with pytest.raises(ValueError, match="no track segment"):
        track_from_gpx(f'<gpx xmlns="{ns}"><trk/></gpx>')

def test_gpx_rejects_invalid_or_untimed_points():
    ns = "http://www.topografix.com/GPX/1/1"
    payload = f'<gpx xmlns="{ns}"><trk><trkseg><trkpt lat="1" lon="2"/></trkseg></trk></gpx>'
    with pytest.raises(ValueError, match="invalid coordinates"):
        track_from_gpx(payload)
