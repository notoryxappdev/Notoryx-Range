from datetime import datetime, timezone
import pytest
from notoryx_range.track_csv import track_from_csv, track_to_csv
from notoryx_range.tracks import RouteTrack, TrackPoint
T0=datetime(2026,1,1,tzinfo=timezone.utc)

def test_round_trip_preserves_optional_fields():
    track=RouteTrack("route-1",(TrackPoint(T0,41.2,-73.1,12.5,3.0),TrackPoint(T0.replace(minute=1),41.3,-73.2)))
    assert track_from_csv(track_to_csv(track))==track

def test_csv_quotes_route_id_and_has_stable_header():
    track=RouteTrack("route, with comma",(TrackPoint(T0,0,0),))
    payload=track_to_csv(track)
    assert payload.startswith("route_id,recorded_at,latitude,longitude,altitude_m,accuracy_m\n")
    assert track_from_csv(payload)==track

def test_rejects_missing_columns_empty_rows_and_naive_timestamps():
    with pytest.raises(ValueError,match="missing required"): track_from_csv("route_id,latitude\nr,1\n")
    with pytest.raises(ValueError,match="at least one"): track_from_csv("route_id,recorded_at,latitude,longitude,altitude_m,accuracy_m\n")
    bad="route_id,recorded_at,latitude,longitude,altitude_m,accuracy_m\nr,2026-01-01T00:00:00,1,2,,\n"
    with pytest.raises(ValueError,match="invalid timestamp"): track_from_csv(bad)

def test_rejects_mixed_route_ids_and_invalid_coordinates():
    header="route_id,recorded_at,latitude,longitude,altitude_m,accuracy_m\n"
    rows="r,2026-01-01T00:00:00+00:00,1,2,,\nother,2026-01-01T00:01:00+00:00,1,2,,\n"
    with pytest.raises(ValueError,match="consistent route_id"): track_from_csv(header+rows)
    with pytest.raises(ValueError,match="invalid timestamp or GPS"): track_from_csv(header+"r,2026-01-01T00:00:00+00:00,91,2,,\n")
