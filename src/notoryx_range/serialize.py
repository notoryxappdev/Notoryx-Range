"""Stable JSON serialization and validated session import for RANGE."""
import json
from dataclasses import asdict
from datetime import datetime
from typing import Any

from .models import Observation, Session


def session_to_dict(session: Session) -> dict[str, Any]:
    value = asdict(session)
    value["started_at"] = session.started_at.isoformat()
    value["observations"] = [
        {**asdict(item), "sent_at": item.sent_at.isoformat()}
        for item in session.observations
    ]
    return value


def session_to_json(session: Session) -> str:
    return json.dumps(session_to_dict(session), sort_keys=True, indent=2, allow_nan=False) + "\n"


def _timestamp(value: Any, field_name: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be an ISO-8601 string")
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field_name} must be a valid ISO-8601 timestamp") from exc


def _require_keys(value: dict, required: set[str], allowed: set[str], field_name: str) -> None:
    missing = required - value.keys()
    unknown = value.keys() - allowed
    if missing:
        raise ValueError(f"{field_name} is missing required fields: {sorted(missing)}")
    if unknown:
        raise ValueError(f"{field_name} contains unsupported fields: {sorted(unknown)}")


def session_from_dict(value: dict[str, Any]) -> Session:
    """Reconstruct a validated Session; never silently discard unknown fields."""
    if not isinstance(value, dict):
        raise ValueError("session payload must be a JSON object")
    session_fields = {"session_id", "protocol", "started_at", "profile_version", "device_id", "observations", "conditions", "schema_version"}
    session_required = {"session_id", "protocol", "started_at", "profile_version", "device_id", "observations"}
    _require_keys(value, session_required, session_fields, "session")
    if not isinstance(value["observations"], list):
        raise ValueError("observations must be a JSON array")
    observation_fields = {"sequence", "sent_at", "received", "latency_ms", "rssi_dbm", "snr_db", "hops", "metadata"}
    observation_required = {"sequence", "sent_at", "received"}
    observations = []
    for index, raw in enumerate(value["observations"]):
        field_name = f"observations[{index}]"
        if not isinstance(raw, dict):
            raise ValueError(f"{field_name} must be a JSON object")
        _require_keys(raw, observation_required, observation_fields, field_name)
        observations.append(Observation(
            sequence=raw["sequence"],
            sent_at=_timestamp(raw["sent_at"], f"{field_name}.sent_at"),
            received=raw["received"],
            latency_ms=raw.get("latency_ms"),
            rssi_dbm=raw.get("rssi_dbm"),
            snr_db=raw.get("snr_db"),
            hops=raw.get("hops"),
            metadata=raw.get("metadata", {}),
        ))
    return Session(
        session_id=value["session_id"],
        protocol=value["protocol"],
        started_at=_timestamp(value["started_at"], "started_at"),
        profile_version=value["profile_version"],
        device_id=value["device_id"],
        observations=tuple(observations),
        conditions=value.get("conditions", {}),
        schema_version=value.get("schema_version", "1.0.0"),
    )


def session_from_json(payload: str) -> Session:
    """Parse JSON and pass the decoded content through model validation."""
    if not isinstance(payload, str):
        raise ValueError("payload must be a JSON string")
    try:
        value = json.loads(payload)
    except json.JSONDecodeError as exc:
        raise ValueError("payload must contain valid JSON") from exc
    return session_from_dict(value)
