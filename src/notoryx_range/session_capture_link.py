"""Explicit provenance links between test sessions and receive captures."""
from dataclasses import dataclass, field
from datetime import datetime
import json
from typing import Any

from .models import Session
from .received_capture import ReceivedCapture


@dataclass(frozen=True)
class SessionCaptureAssociation:
    """A declared relationship, not an inferred packet-level correlation."""

    session_id: str
    capture_id: str
    relationship: str
    associated_at: datetime
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        for name in ("session_id", "capture_id", "relationship"):
            value = getattr(self, name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{name} must be a non-empty string")
        if not isinstance(self.associated_at, datetime) or self.associated_at.tzinfo is None or self.associated_at.utcoffset() is None:
            raise ValueError("associated_at must be timezone-aware")
        if not isinstance(self.metadata, dict):
            raise ValueError("metadata must be a dictionary")
        try:
            json.dumps(self.metadata, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise ValueError("metadata must contain finite JSON-compatible values") from exc


def associate_session_capture(
    session: Session,
    capture: ReceivedCapture,
    *,
    relationship: str,
    associated_at: datetime,
    metadata: dict[str, Any] | None = None,
) -> SessionCaptureAssociation:
    """Create an explicit link after checking protocol compatibility.

    This records an operator/application declaration. It does not prove that
    received packets correspond to session transmissions or that timestamps
    share a synchronized clock.
    """
    if not isinstance(session, Session):
        raise ValueError("session must be a Session")
    if not isinstance(capture, ReceivedCapture):
        raise ValueError("capture must be a ReceivedCapture")
    if session.protocol.casefold() != capture.protocol.casefold():
        raise ValueError("session and capture protocols must match")
    return SessionCaptureAssociation(
        session_id=session.session_id,
        capture_id=capture.capture_id,
        relationship=relationship,
        associated_at=associated_at,
        metadata={} if metadata is None else metadata,
    )
