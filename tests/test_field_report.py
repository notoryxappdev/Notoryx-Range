from datetime import datetime, timezone
from notoryx_range.execution import PacketEvent, PacketState
from notoryx_range.field_report import field_markdown_report
from notoryx_range.models import Observation, Session
from notoryx_range.tracks import RouteTrack, TrackPoint
T0=datetime(2026,1,1,tzinfo=timezone.utc)
def session(): return Session("field-1","meshcore",T0,"1.0.0","node-a",(Observation(1,T0,False),))

def test_combined_report_keeps_event_and_route_sources_separate():
    events=(PacketEvent(1,PacketState.PLANNED,T0),PacketEvent(1,PacketState.ATTEMPTED,T0.replace(second=1)),PacketEvent(1,PacketState.DELIVERED,T0.replace(second=2)))
    track=RouteTrack("route-1",(TrackPoint(T0,41,-73),TrackPoint(T0.replace(minute=1),41.001,-73)))
    report=field_markdown_report(session(),events=events,track=track)
    assert "| Attempted | 1 |" in report
    assert "Recorded GPS fixes: 2" in report and "Recorded route distance:" in report
    assert "does not infer packet coordinates" in report

def test_omitted_evidence_is_explicitly_not_supplied():
    report=field_markdown_report(session())
    assert "Packet execution\n\nNot supplied." in report
    assert "GPS route\n\nNot supplied." in report

def test_empty_route_is_reported_without_fabricated_fix():
    report=field_markdown_report(session(),track=RouteTrack("empty",()))
    assert "Recorded GPS fixes: 0" in report and "First fix: n/a" in report
    assert "Recorded route distance: 0.0 m" in report
