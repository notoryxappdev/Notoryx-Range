"""Validated, versioned reference profiles for repeatable field tests."""
from dataclasses import asdict, dataclass
import json
import math
from typing import Literal

TestType = Literal["stationary", "mobile", "point_to_point"]


@dataclass(frozen=True)
class TestProfile:
    """A procedure template; values are configurable, not regulatory standards."""

    __test__ = False

    profile_id: str
    version: str
    test_type: TestType
    duration_seconds: int
    packet_interval_seconds: float
    target_packets: int
    required_metadata: tuple[str, ...] = ()
    gps_sample_interval_seconds: float | None = None
    description: str = ""

    def __post_init__(self) -> None:
        for name in ("profile_id", "version"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if self.test_type not in ("stationary", "mobile", "point_to_point"):
            raise ValueError("test_type must be stationary, mobile, or point_to_point")
        if isinstance(self.duration_seconds, bool) or not isinstance(self.duration_seconds, int) or self.duration_seconds <= 0:
            raise ValueError("duration_seconds must be a positive integer")
        if (
            isinstance(self.packet_interval_seconds, bool)
            or not isinstance(self.packet_interval_seconds, (int, float))
            or not math.isfinite(self.packet_interval_seconds)
            or self.packet_interval_seconds <= 0
        ):
            raise ValueError("packet_interval_seconds must be a positive finite number")
        if isinstance(self.target_packets, bool) or not isinstance(self.target_packets, int) or self.target_packets <= 0:
            raise ValueError("target_packets must be a positive integer")
        if not isinstance(self.required_metadata, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.required_metadata
        ):
            raise ValueError("required_metadata must be a tuple of non-empty strings")
        if len(set(self.required_metadata)) != len(self.required_metadata):
            raise ValueError("required_metadata entries must be unique")
        gps = self.gps_sample_interval_seconds
        if gps is not None and (
            isinstance(gps, bool)
            or not isinstance(gps, (int, float))
            or not math.isfinite(gps)
            or gps <= 0
        ):
            raise ValueError("gps_sample_interval_seconds must be positive and finite or None")
        if self.test_type == "mobile" and gps is None:
            raise ValueError("mobile profiles require a GPS sample interval")


def reference_profiles() -> tuple[TestProfile, ...]:
    """Return editable starting profiles; tune them to the test plan and local rules."""
    return (
        TestProfile(
            profile_id="stationary-baseline",
            version="1.0.0",
            test_type="stationary",
            duration_seconds=600,
            packet_interval_seconds=5.0,
            target_packets=120,
            required_metadata=("device_id", "antenna", "antenna_height_m", "location"),
            description="Fixed-position baseline link observation.",
        ),
        TestProfile(
            profile_id="mobile-route",
            version="1.0.0",
            test_type="mobile",
            duration_seconds=900,
            packet_interval_seconds=2.0,
            target_packets=450,
            required_metadata=("device_id", "antenna", "route_id"),
            gps_sample_interval_seconds=1.0,
            description="Moving route test with timestamped GPS samples when available.",
        ),
        TestProfile(
            profile_id="point-to-point",
            version="1.0.0",
            test_type="point_to_point",
            duration_seconds=600,
            packet_interval_seconds=5.0,
            target_packets=120,
            required_metadata=("transmitter_id", "receiver_id", "antenna", "location_start", "location_end"),
            description="Directed link test between documented endpoints.",
        ),
    )


def validate_profile_metadata(profile: TestProfile, metadata: dict) -> tuple[str, ...]:
    """Return missing required metadata keys without inventing their values."""
    if not isinstance(metadata, dict):
        raise ValueError("metadata must be a dictionary")
    return tuple(key for key in profile.required_metadata if key not in metadata or metadata[key] in (None, ""))


def profile_to_dict(profile: TestProfile) -> dict:
    """Return a JSON-compatible profile representation."""
    value = asdict(profile)
    value["required_metadata"] = list(profile.required_metadata)
    return value


def profile_to_json(profile: TestProfile) -> str:
    return json.dumps(profile_to_dict(profile), sort_keys=True, indent=2, allow_nan=False) + "\n"
