"""JSON interchange for explicit session/capture provenance links."""
import json
from datetime import datetime
from typing import Any

from .session_capture_link import SessionCaptureAssociation


def association_to_dict(link: SessionCaptureAssociation) -> dict[str, Any]:
    if not isinstance(link, SessionCaptureAssociation):
        raise ValueError("link must be a SessionCaptureAssociation")
    return {
        "schema_version": "1.0.0",
        "session_id": link.session_id,
        "capture_id": link.capture_id,
        "relationship": link.relationship,
        "associated_at": link.associated_at.isoformat(),
        "metadata": link.metadata,
    }


def association_from_dict(value: dict[str, Any]) -> SessionCaptureAssociation:
    required = {"schema_version", "session_id", "capture_id", "relationship", "associated_at", "metadata"}
    if not isinstance(value, dict) or value.keys() != required:
        raise ValueError("association must contain exactly the versioned association fields")
    if value["schema_version"] != "1.0.0":
        raise ValueError("unsupported association schema version")
    if not isinstance(value["associated_at"], str):
        raise ValueError("associated_at must be an ISO-8601 string")
    try:
        timestamp = datetime.fromisoformat(value["associated_at"].replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("associated_at must be a valid ISO-8601 timestamp") from exc
    return SessionCaptureAssociation(
        session_id=value["session_id"], capture_id=value["capture_id"],
        relationship=value["relationship"], associated_at=timestamp,
        metadata=value["metadata"],
    )


def association_to_json(link: SessionCaptureAssociation) -> str:
    return json.dumps(association_to_dict(link), sort_keys=True, indent=2, allow_nan=False) + "\n"


def association_from_json(payload: str) -> SessionCaptureAssociation:
    if not isinstance(payload, str):
        raise ValueError("payload must be a JSON string")
    try:
        value = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("payload must contain valid JSON") from exc
    return association_from_dict(value)
