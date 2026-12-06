"""Stable JSON serialization for RANGE sessions."""
import json
from dataclasses import asdict
from .models import Session


def session_to_dict(session: Session) -> dict:
    value = asdict(session)
    value["started_at"] = session.started_at.isoformat()
    value["observations"] = [
        {**asdict(item), "sent_at": item.sent_at.isoformat()}
        for item in session.observations
    ]
    return value


def session_to_json(session: Session) -> str:
    return json.dumps(session_to_dict(session), sort_keys=True, indent=2, allow_nan=False) + "\n"
