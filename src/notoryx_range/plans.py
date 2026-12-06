"""Deterministic execution plans generated from validated test profiles.

This module schedules intent only. It does not open radios, transmit packets,
or imply that a planned transmission was attempted or received.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from .profiles import TestProfile, validate_profile_metadata


@dataclass(frozen=True)
class PlannedTransmission:
    sequence: int
    scheduled_at: datetime
    offset_seconds: float


@dataclass(frozen=True)
class TestPlan:
    session_id: str
    profile_id: str
    profile_version: str
    test_type: str
    started_at: datetime
    ends_at: datetime
    transmissions: tuple[PlannedTransmission, ...]
    metadata: dict[str, Any]

    @property
    def target_packets(self) -> int:
        return len(self.transmissions)


def build_test_plan(profile: TestProfile, metadata: dict[str, Any], started_at: datetime, session_id: str) -> TestPlan:
    """Build a deterministic packet schedule; no transport I/O is performed."""
    if not isinstance(profile, TestProfile):
        raise ValueError("profile must be a TestProfile")
    if not isinstance(metadata, dict):
        raise ValueError("metadata must be a dictionary")
    if not isinstance(session_id, str) or not session_id.strip():
        raise ValueError("session_id must be a non-empty string")
    if not isinstance(started_at, datetime) or started_at.tzinfo is None or started_at.utcoffset() is None:
        raise ValueError("started_at must be a timezone-aware datetime")
    missing = validate_profile_metadata(profile, metadata)
    if missing:
        raise ValueError("missing required profile metadata: " + ", ".join(missing))
    last_offset = (profile.target_packets - 1) * profile.packet_interval_seconds
    if last_offset > profile.duration_seconds:
        raise ValueError("target_packets and packet_interval_seconds exceed profile duration")
    transmissions = tuple(
        PlannedTransmission(index + 1, started_at + timedelta(seconds=index * profile.packet_interval_seconds), index * profile.packet_interval_seconds)
        for index in range(profile.target_packets)
    )
    return TestPlan(profile_id=profile.profile_id, profile_version=profile.version, test_type=profile.test_type,
                    session_id=session_id, started_at=started_at, ends_at=started_at + timedelta(seconds=profile.duration_seconds),
                    transmissions=transmissions, metadata=dict(metadata))
