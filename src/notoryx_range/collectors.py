"""Protocol-neutral contracts for future RANGE transport collectors.

No concrete MeshCore, Meshtastic, or Reticulum radio adapter is implemented here.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol, runtime_checkable

from .models import Observation


@dataclass(frozen=True)
class CollectorCapabilities:
    protocol: str
    supports_rssi: bool = False
    supports_snr: bool = False
    supports_hops: bool = False
    supports_gps: bool = False
    firmware_version: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.protocol, str) or not self.protocol.strip():
            raise ValueError("protocol must be a non-empty string")
        for name in ("supports_rssi", "supports_snr", "supports_hops", "supports_gps"):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be a boolean")
        if self.firmware_version is not None and (not isinstance(self.firmware_version, str) or not self.firmware_version.strip()):
            raise ValueError("firmware_version must be a non-empty string or None")


@runtime_checkable
class Collector(Protocol):
    """Minimal adapter contract; implementations own transport-specific I/O."""

    @property
    def capabilities(self) -> CollectorCapabilities: ...

    def open(self, *, session_id: str, metadata: dict[str, Any]) -> None: ...

    def transmit(self, *, sequence: int, scheduled_at: datetime) -> Observation: ...

    def close(self) -> None: ...


def validate_collector_observation(
    observation: Observation, *, expected_sequence: int, scheduled_at: datetime
) -> Observation:
    """Reject malformed adapter output before it enters a session record."""
    if not isinstance(observation, Observation):
        raise ValueError("collector must return an Observation")
    if observation.sequence != expected_sequence:
        raise ValueError("collector observation sequence does not match the planned sequence")
    if observation.sent_at < scheduled_at:
        raise ValueError("collector observation timestamp precedes its scheduled transmission")
    return observation
