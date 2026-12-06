"""Validated, transport-neutral records for NOTORYX RANGE sessions."""
from dataclasses import dataclass, field
from datetime import datetime
import json
import math
from typing import Any


def _require_aware_datetime(value: datetime, field_name: str) -> None:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be a timezone-aware datetime")


def _require_json_object(value: dict[str, Any], field_name: str) -> None:
    if not isinstance(value, dict):
        raise ValueError(f"{field_name} must be a dictionary")
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must contain only finite JSON-compatible values") from exc


def _require_optional_finite_number(value: float | None, field_name: str, *, non_negative: bool = False) -> None:
    if value is None:
        return
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{field_name} must be a finite number or None")
    if non_negative and value < 0:
        raise ValueError(f"{field_name} must be non-negative")


@dataclass(frozen=True)
class Observation:
    """One attempted transmission; failed attempts remain first-class records."""

    sequence: int
    sent_at: datetime
    received: bool
    latency_ms: float | None = None
    rssi_dbm: float | None = None
    snr_db: float | None = None
    hops: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 1:
            raise ValueError("sequence must be a positive integer")
        _require_aware_datetime(self.sent_at, "sent_at")
        if not isinstance(self.received, bool):
            raise ValueError("received must be a boolean")
        _require_optional_finite_number(self.latency_ms, "latency_ms", non_negative=True)
        _require_optional_finite_number(self.rssi_dbm, "rssi_dbm")
        _require_optional_finite_number(self.snr_db, "snr_db")
        if self.latency_ms is not None and not self.received:
            raise ValueError("latency_ms cannot be recorded for an unsuccessful delivery")
        if self.hops is not None and (
            isinstance(self.hops, bool) or not isinstance(self.hops, int) or self.hops < 0
        ):
            raise ValueError("hops must be a non-negative integer or None")
        _require_json_object(self.metadata, "metadata")


@dataclass(frozen=True)
class Session:
    """A reproducible test run and its raw transmission observations."""

    session_id: str
    protocol: str
    started_at: datetime
    profile_version: str
    device_id: str
    observations: tuple[Observation, ...]
    conditions: dict[str, Any] = field(default_factory=dict)
    schema_version: str = "1.0.0"

    def __post_init__(self) -> None:
        for name in ("session_id", "protocol", "profile_version", "device_id", "schema_version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        _require_aware_datetime(self.started_at, "started_at")
        if not isinstance(self.observations, tuple):
            raise ValueError("observations must be an immutable tuple")
        if any(not isinstance(item, Observation) for item in self.observations):
            raise ValueError("observations must contain only Observation records")
        sequences = [item.sequence for item in self.observations]
        if len(sequences) != len(set(sequences)):
            raise ValueError("observation sequence numbers must be unique within a session")
        if any(item.sent_at < self.started_at for item in self.observations):
            raise ValueError("observation sent_at cannot precede session started_at")
        _require_json_object(self.conditions, "conditions")
