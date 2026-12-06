"""Comparable session summaries with explicit compatibility checks."""
from dataclasses import dataclass
from .analysis import Summary, summarize
from .models import Session


@dataclass(frozen=True)
class SessionComparison:
    baseline_session_id: str
    candidate_session_id: str
    baseline: Summary
    candidate: Summary
    delivery_delta_percentage_points: float
    latency_median_delta_ms: float | None
    compatible: bool
    compatibility_notes: tuple[str, ...]


def compare_sessions(baseline: Session, candidate: Session) -> SessionComparison:
    """Compare two sessions without implying statistical significance.

    Protocol and profile version must match. Device IDs may differ intentionally
    when comparing hardware, while the returned report preserves both identities.
    """
    if not isinstance(baseline, Session) or not isinstance(candidate, Session):
        raise ValueError("baseline and candidate must be Session records")
    if baseline.protocol.casefold() != candidate.protocol.casefold():
        raise ValueError("sessions must use the same protocol for direct comparison")
    if baseline.profile_version != candidate.profile_version:
        raise ValueError("sessions must use the same profile version for direct comparison")
    left, right = summarize(baseline), summarize(candidate)
    notes: list[str] = []
    if baseline.device_id != candidate.device_id:
        notes.append("Different device IDs; hardware differences may affect results.")
    if left.sent < 30 or right.sent < 30:
        notes.append("One or both sessions contain fewer than 30 attempts; treat results as preliminary.")
    if left.latency_median_ms is None or right.latency_median_ms is None:
        latency_delta = None
        notes.append("Median latency delta unavailable because one or both sessions lack latency samples.")
    else:
        latency_delta = right.latency_median_ms - left.latency_median_ms
    return SessionComparison(
        baseline_session_id=baseline.session_id,
        candidate_session_id=candidate.session_id,
        baseline=left,
        candidate=right,
        delivery_delta_percentage_points=(right.delivery_ratio - left.delivery_ratio) * 100,
        latency_median_delta_ms=latency_delta,
        compatible=True,
        compatibility_notes=tuple(notes),
    )
