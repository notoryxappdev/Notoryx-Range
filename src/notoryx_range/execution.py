"""Explicit packet execution events; plans are never counted as attempts."""
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from collections import defaultdict


class PacketState(str, Enum):
    PLANNED = "planned"
    ATTEMPTED = "attempted"
    DELIVERED = "delivered"
    FAILED = "failed"
    TIMED_OUT = "timed_out"


_TERMINAL = {PacketState.DELIVERED, PacketState.FAILED, PacketState.TIMED_OUT}
_ALLOWED = {
    None: {PacketState.PLANNED},
    PacketState.PLANNED: {PacketState.ATTEMPTED},
    PacketState.ATTEMPTED: _TERMINAL,
}


@dataclass(frozen=True)
class PacketEvent:
    sequence: int
    state: PacketState
    occurred_at: datetime
    detail: str | None = None

    def __post_init__(self):
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 1:
            raise ValueError("sequence must be a positive integer")
        if not isinstance(self.state, PacketState):
            raise ValueError("state must be a PacketState")
        if not isinstance(self.occurred_at, datetime) or self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() is None:
            raise ValueError("occurred_at must be timezone-aware")
        if self.detail is not None and not isinstance(self.detail, str):
            raise ValueError("detail must be a string or None")


@dataclass(frozen=True)
class ExecutionSummary:
    planned: int
    attempted: int
    delivered: int
    failed: int
    timed_out: int

    @property
    def unresolved(self) -> int:
        return self.planned - self.attempted


def validate_event_stream(events: tuple[PacketEvent, ...]) -> tuple[PacketEvent, ...]:
    """Validate one linear lifecycle per packet and preserve event order."""
    if not isinstance(events, tuple) or any(not isinstance(event, PacketEvent) for event in events):
        raise ValueError("events must be a tuple of PacketEvent records")
    states: dict[int, PacketState] = {}
    timestamps: dict[int, datetime] = {}
    for event in events:
        previous = states.get(event.sequence)
        if event.state not in _ALLOWED.get(previous, set()):
            raise ValueError(
                f"invalid transition for packet {event.sequence}: "
                f"{previous.value if previous else 'start'} -> {event.state.value}"
            )
        if event.sequence in timestamps and event.occurred_at < timestamps[event.sequence]:
            raise ValueError(f"event timestamps must be chronological for packet {event.sequence}")
        states[event.sequence] = event.state
        timestamps[event.sequence] = event.occurred_at
    return events


def summarize_execution(events: tuple[PacketEvent, ...]) -> ExecutionSummary:
    """Count packet lifecycle states, counting attempts only after attempted."""
    validate_event_stream(events)
    latest: dict[int, PacketState] = {}
    for event in events:
        latest[event.sequence] = event.state
    return ExecutionSummary(
        planned=sum(state == PacketState.PLANNED for state in latest.values()),
        attempted=sum(state in _TERMINAL or state == PacketState.ATTEMPTED for state in latest.values()),
        delivered=sum(state == PacketState.DELIVERED for state in latest.values()),
        failed=sum(state == PacketState.FAILED for state in latest.values()),
        timed_out=sum(state == PacketState.TIMED_OUT for state in latest.values()),
    )
