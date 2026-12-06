from datetime import datetime, timedelta, timezone
import pytest
from notoryx_range.execution import PacketEvent, PacketState, summarize_execution, validate_event_stream

T0 = datetime(2026, 1, 1, tzinfo=timezone.utc)

def event(seq, state, seconds=0):
    return PacketEvent(seq, state, T0 + timedelta(seconds=seconds))

def test_planned_packets_are_not_counted_as_attempts():
    events = (event(1, PacketState.PLANNED), event(2, PacketState.PLANNED))
    summary = summarize_execution(events)
    assert (summary.planned, summary.attempted, summary.delivered) == (2, 0, 0)
    assert summary.unresolved == 2

def test_terminal_states_count_as_attempts_and_delivery_only_when_confirmed():
    events = (
        event(1, PacketState.PLANNED), event(1, PacketState.ATTEMPTED, 1), event(1, PacketState.DELIVERED, 2),
        event(2, PacketState.PLANNED), event(2, PacketState.ATTEMPTED, 1), event(2, PacketState.FAILED, 3),
        event(3, PacketState.PLANNED), event(3, PacketState.ATTEMPTED, 1), event(3, PacketState.TIMED_OUT, 4),
    )
    summary = summarize_execution(events)
    assert (summary.planned, summary.attempted, summary.delivered, summary.failed, summary.timed_out) == (0, 3, 1, 1, 1)

def test_rejects_attempt_without_plan():
    with pytest.raises(ValueError, match="invalid transition"):
        validate_event_stream((event(1, PacketState.ATTEMPTED),))

def test_rejects_second_terminal_state():
    events = (event(1, PacketState.PLANNED), event(1, PacketState.ATTEMPTED, 1),
              event(1, PacketState.FAILED, 2), event(1, PacketState.DELIVERED, 3))
    with pytest.raises(ValueError, match="invalid transition"):
        validate_event_stream(events)

def test_rejects_non_chronological_events():
    events = (event(1, PacketState.PLANNED, 2), event(1, PacketState.ATTEMPTED, 1))
    with pytest.raises(ValueError, match="chronological"):
        validate_event_stream(events)

def test_event_requires_aware_time_and_valid_sequence():
    with pytest.raises(ValueError, match="positive integer"):
        PacketEvent(0, PacketState.PLANNED, T0)
    with pytest.raises(ValueError, match="timezone-aware"):
        PacketEvent(1, PacketState.PLANNED, datetime(2026, 1, 1))
