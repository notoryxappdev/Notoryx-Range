"""Measurement completeness checks; warnings never alter raw observations."""
from dataclasses import dataclass
from .models import Session


RECOMMENDED_CONDITIONS = (
    "antenna",
    "antenna_height_m",
    "frequency_mhz",
    "tx_power_dbm",
    "region",
    "environment",
)


@dataclass(frozen=True)
class SessionQuality:
    attempted_packets: int
    received_packets: int
    missing_condition_fields: tuple[str, ...]
    rssi_coverage: float | None
    snr_coverage: float | None
    latency_coverage: float | None
    hops_coverage: float | None
    warnings: tuple[str, ...]


def audit_session_quality(
    session: Session, *, minimum_attempts: int = 30, minimum_coverage: float = 0.8
) -> SessionQuality:
    """Return transparent completeness warnings, not a pass/fail RF score.

    Telemetry coverage is calculated over received observations because those
    are the only packets eligible for per-packet link metrics in the model.
    """
    if not isinstance(session, Session):
        raise ValueError("session must be a Session")
    if isinstance(minimum_attempts, bool) or not isinstance(minimum_attempts, int) or minimum_attempts < 1:
        raise ValueError("minimum_attempts must be a positive integer")
    if isinstance(minimum_coverage, bool) or not isinstance(minimum_coverage, (int, float)) or not 0 <= minimum_coverage <= 1:
        raise ValueError("minimum_coverage must be between 0 and 1")
    observations = session.observations
    delivered = [item for item in observations if item.received]
    denominator = len(delivered)

    def coverage(field: str) -> float | None:
        if denominator == 0:
            return None
        return sum(getattr(item, field) is not None for item in delivered) / denominator

    missing = tuple(key for key in RECOMMENDED_CONDITIONS if session.conditions.get(key) in (None, ""))
    warnings: list[str] = []
    if len(observations) < minimum_attempts:
        warnings.append(
            f"Only {len(observations)} packet attempts recorded; configured minimum is {minimum_attempts}."
        )
    if not delivered:
        warnings.append("No successful packet deliveries; per-packet telemetry coverage cannot be assessed.")
    if missing:
        warnings.append("Recommended test conditions are missing: " + ", ".join(missing) + ".")
    metrics = {
        "RSSI": coverage("rssi_dbm"),
        "SNR": coverage("snr_db"),
        "latency": coverage("latency_ms"),
        "hop count": coverage("hops"),
    }
    for name, value in metrics.items():
        if value is not None and value < minimum_coverage:
            warnings.append(
                f"{name} is available for {value:.0%} of received packets; configured target is {minimum_coverage:.0%}."
            )
    sequences = [item.sequence for item in observations]
    if sequences and sequences != list(range(min(sequences), max(sequences) + 1)):
        warnings.append("Observation sequence numbers contain gaps or are not in ascending order.")
    timestamps = [item.sent_at for item in observations]
    if timestamps != sorted(timestamps):
        warnings.append("Observation timestamps are not in chronological order.")
    return SessionQuality(
        attempted_packets=len(observations),
        received_packets=denominator,
        missing_condition_fields=missing,
        rssi_coverage=coverage("rssi_dbm"),
        snr_coverage=coverage("snr_db"),
        latency_coverage=coverage("latency_ms"),
        hops_coverage=coverage("hops"),
        warnings=tuple(warnings),
    )
