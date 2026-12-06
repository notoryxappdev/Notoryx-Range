"""Conformance checks between declared collector telemetry and observations."""
from .collectors import CollectorCapabilities
from .models import Observation


def validate_capability_observation(
    observation: Observation, capabilities: CollectorCapabilities
) -> Observation:
    """Reject telemetry a collector has declared it cannot provide.

    Missing telemetry is always allowed: a capability describes support, not a
    promise that every packet contains a measurement.
    """
    if not isinstance(observation, Observation):
        raise ValueError("observation must be an Observation")
    if not isinstance(capabilities, CollectorCapabilities):
        raise ValueError("capabilities must be CollectorCapabilities")
    declared_fields = (
        ("rssi_dbm", capabilities.supports_rssi),
        ("snr_db", capabilities.supports_snr),
        ("hops", capabilities.supports_hops),
    )
    for field_name, supported in declared_fields:
        if not supported and getattr(observation, field_name) is not None:
            raise ValueError(
                f"observation contains {field_name} but collector declared that telemetry unsupported"
            )
    return observation
