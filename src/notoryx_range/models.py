from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

@dataclass(frozen=True)
class Observation:
    sequence: int
    sent_at: datetime
    received: bool
    latency_ms: float | None = None
    rssi_dbm: float | None = None
    snr_db: float | None = None
    hops: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

@dataclass(frozen=True)
class Session:
    session_id: str
    protocol: str
    started_at: datetime
    profile_version: str
    device_id: str
    observations: tuple[Observation, ...]
    conditions: dict[str, Any] = field(default_factory=dict)
