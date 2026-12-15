"""Protocol-neutral acknowledgement deadlines, evidence, and outcome classification.

A tracker records each send that expects an acknowledgement, matches
timestamped acknowledgement evidence to it by an opaque key, and classifies
every send exactly once: acknowledged, rejected (negative acknowledgement),
timed out, or disconnected. Evidence that matches nothing, arrives after its
deadline, or repeats an acknowledgement is kept for audit and never counted as
a delivery.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import math
from typing import Any, Hashable

from .models import Observation


def _aware(value: datetime, name: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{name} must be timezone-aware")


def _key(value: Hashable) -> None:
    if value is None or isinstance(value, bool) or not isinstance(value, (int, str, bytes)):
        raise ValueError("ack_key must be an integer, string, or bytes")
    if isinstance(value, (str, bytes)) and not value:
        raise ValueError("ack_key must not be empty")


class AckOutcome(str, Enum):
    ACKNOWLEDGED = "acknowledged"
    REJECTED = "rejected"
    TIMED_OUT = "timed_out"
    DISCONNECTED = "disconnected"


@dataclass(frozen=True)
class AckDeadline:
    """One send awaiting acknowledgement, keyed by a protocol-specific value."""

    sequence: int
    ack_key: int | str | bytes
    sent_at: datetime
    timeout_ms: float

    def __post_init__(self) -> None:
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 1:
            raise ValueError("sequence must be a positive integer")
        _key(self.ack_key)
        _aware(self.sent_at, "sent_at")
        if isinstance(self.timeout_ms, bool) or not isinstance(self.timeout_ms, (int, float)) \
                or not math.isfinite(self.timeout_ms) or self.timeout_ms <= 0:
            raise ValueError("timeout_ms must be a positive finite number")

    @property
    def expires_at(self) -> datetime:
        return self.sent_at + timedelta(milliseconds=self.timeout_ms)


@dataclass(frozen=True)
class AckEvidence:
    """An acknowledgement (or negative acknowledgement) observed at the host.

    `received_at` is the host time the evidence was read. `round_trip_ms` is
    only set when the radio itself reports a measured round trip.
    """

    ack_key: int | str | bytes
    received_at: datetime
    round_trip_ms: float | None = None
    negative: bool = False
    detail: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _key(self.ack_key)
        _aware(self.received_at, "received_at")
        if self.round_trip_ms is not None and (
            isinstance(self.round_trip_ms, bool) or not isinstance(self.round_trip_ms, (int, float))
            or not math.isfinite(self.round_trip_ms) or self.round_trip_ms < 0
        ):
            raise ValueError("round_trip_ms must be a non-negative finite number or None")
        if not isinstance(self.negative, bool):
            raise ValueError("negative must be a boolean")
        if self.detail is not None and not isinstance(self.detail, str):
            raise ValueError("detail must be a string or None")
        if not isinstance(self.metadata, dict):
            raise ValueError("metadata must be a dictionary")


@dataclass(frozen=True)
class AckResolution:
    """The single final classification of one tracked send."""

    deadline: AckDeadline
    outcome: AckOutcome
    resolved_at: datetime
    evidence: AckEvidence | None = None

    @property
    def sequence(self) -> int:
        return self.deadline.sequence

    @property
    def latency_ms(self) -> float | None:
        """Radio-reported round trip if present, else host send-to-ack time."""
        if self.outcome is not AckOutcome.ACKNOWLEDGED or self.evidence is None:
            return None
        if self.evidence.round_trip_ms is not None:
            return float(self.evidence.round_trip_ms)
        elapsed = (self.evidence.received_at - self.deadline.sent_at).total_seconds() * 1000.0
        return max(0.0, elapsed)

    def to_observation(self, *, rssi_dbm: float | None = None, snr_db: float | None = None,
                       hops: int | None = None, metadata: dict[str, Any] | None = None) -> Observation:
        """Convert to an Observation; only an acknowledgement counts as received."""
        extra = {
            "ack_outcome": self.outcome.value,
            "ack_timeout_ms": self.deadline.timeout_ms,
            "resolved_at": self.resolved_at.isoformat(),
        }
        if self.evidence is not None:
            extra["latency_source"] = "radio_round_trip" if self.evidence.round_trip_ms is not None else "host_clock"
            if self.evidence.detail:
                extra["ack_detail"] = self.evidence.detail
            extra.update(self.evidence.metadata)
        extra.update(metadata or {})
        received = self.outcome is AckOutcome.ACKNOWLEDGED
        return Observation(
            sequence=self.deadline.sequence,
            sent_at=self.deadline.sent_at,
            received=received,
            latency_ms=self.latency_ms,
            rssi_dbm=rssi_dbm if received else None,
            snr_db=snr_db if received else None,
            hops=hops if received else None,
            metadata=extra,
        )


class AckTracker:
    """Match acknowledgement evidence to pending deadlines; not thread-safe."""

    def __init__(self) -> None:
        self._pending: dict[Hashable, AckDeadline] = {}
        self._resolved: dict[Hashable, AckResolution] = {}
        self._sequences: set[int] = set()
        self._unmatched: list[AckEvidence] = []
        self._late: list[AckEvidence] = []
        self._duplicates: list[AckEvidence] = []

    @property
    def pending(self) -> tuple[AckDeadline, ...]:
        return tuple(self._pending.values())

    @property
    def unmatched(self) -> tuple[AckEvidence, ...]:
        """Evidence whose key was never registered."""
        return tuple(self._unmatched)

    @property
    def late(self) -> tuple[AckEvidence, ...]:
        """Evidence that arrived after its send was already timed out or disconnected."""
        return tuple(self._late)

    @property
    def duplicates(self) -> tuple[AckEvidence, ...]:
        """Repeat evidence for a send that was already acknowledged or rejected."""
        return tuple(self._duplicates)

    def resolution(self, sequence: int) -> AckResolution | None:
        for item in self._resolved.values():
            if item.sequence == sequence:
                return item
        return None

    def register(self, deadline: AckDeadline) -> None:
        if not isinstance(deadline, AckDeadline):
            raise ValueError("deadline must be an AckDeadline")
        if deadline.ack_key in self._pending or deadline.ack_key in self._resolved:
            raise ValueError("ack_key is already tracked")
        if deadline.sequence in self._sequences:
            raise ValueError("sequence is already tracked")
        self._pending[deadline.ack_key] = deadline
        self._sequences.add(deadline.sequence)

    def record(self, evidence: AckEvidence) -> AckResolution | None:
        """Apply evidence; return the new resolution or None if it resolved nothing."""
        if not isinstance(evidence, AckEvidence):
            raise ValueError("evidence must be an AckEvidence")
        deadline = self._pending.get(evidence.ack_key)
        if deadline is None:
            earlier = self._resolved.get(evidence.ack_key)
            if earlier is None:
                self._unmatched.append(evidence)
            elif earlier.outcome in (AckOutcome.ACKNOWLEDGED, AckOutcome.REJECTED):
                self._duplicates.append(evidence)
            else:
                self._late.append(evidence)
            return None
        if evidence.received_at > deadline.expires_at:
            resolution = self._resolve(deadline, AckOutcome.TIMED_OUT, deadline.expires_at)
            self._late.append(evidence)
            return resolution
        outcome = AckOutcome.REJECTED if evidence.negative else AckOutcome.ACKNOWLEDGED
        return self._resolve(deadline, outcome, evidence.received_at, evidence)

    def expire(self, now: datetime) -> tuple[AckResolution, ...]:
        """Time out every pending send whose deadline is at or before `now`."""
        _aware(now, "now")
        due = [d for d in self._pending.values() if d.expires_at <= now]
        return tuple(self._resolve(d, AckOutcome.TIMED_OUT, d.expires_at) for d in due)

    def disconnect(self, now: datetime) -> tuple[AckResolution, ...]:
        """Classify every pending send as disconnected; outcomes stay unknown, not failed."""
        _aware(now, "now")
        return tuple(self._resolve(d, AckOutcome.DISCONNECTED, now) for d in list(self._pending.values()))

    def _resolve(self, deadline: AckDeadline, outcome: AckOutcome, at: datetime,
                 evidence: AckEvidence | None = None) -> AckResolution:
        del self._pending[deadline.ack_key]
        resolution = AckResolution(deadline, outcome, at, evidence)
        self._resolved[deadline.ack_key] = resolution
        return resolution
