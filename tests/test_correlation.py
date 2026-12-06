from datetime import datetime, timedelta, timezone
import pytest
from notoryx_range.correlation import correlate_events_to_track
from notoryx_range.execution import PacketEvent, PacketState
from notoryx_range.tracks import RouteTrack, TrackPoint

T0=datetime(2026,1,1,tzinfo=timezone.utc)
def ev(state, sec=0): return PacketEvent(1,state,T0+timedelta(seconds=sec))
def pt(sec, lat): return TrackPoint(T0+timedelta(seconds=sec),lat,-73)

def test_nearest_fix_and_signed_offset():
    track=RouteTrack("r",(pt(8,41),pt(12,42)))
    result=correlate_events_to_track((ev(PacketState.PLANNED),ev(PacketState.ATTEMPTED,10)),track,tolerance=timedelta(seconds=8))
    assert result[0].track_point==track.points[0] and result[0].offset_seconds==8
    assert result[1].track_point==track.points[0] and result[1].offset_seconds==-2

def test_unmatched_event_is_preserved_for_empty_track():
    result=correlate_events_to_track((ev(PacketState.PLANNED),),RouteTrack("empty",()),tolerance=timedelta(seconds=1))
    assert len(result)==1 and not result[0].matched and result[0].offset_seconds is None

def test_inclusive_tolerance_and_tie_breaking():
    track=RouteTrack("r",(pt(-2,40),pt(2,42)))
    result=correlate_events_to_track((ev(PacketState.PLANNED),),track,tolerance=timedelta(seconds=2))
    assert result[0].track_point==track.points[0]

def test_rejects_negative_tolerance_and_invalid_lifecycle():
    with pytest.raises(ValueError,match="non-negative"):
        correlate_events_to_track((),RouteTrack("r",()),tolerance=timedelta(seconds=-1))
    with pytest.raises(ValueError,match="invalid transition"):
        correlate_events_to_track((ev(PacketState.ATTEMPTED),),RouteTrack("r",()),tolerance=timedelta(seconds=1))
