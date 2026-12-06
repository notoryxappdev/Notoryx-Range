from datetime import datetime, timezone
import json
import pytest
from notoryx_range.models import Observation, Session
from notoryx_range.serialize import session_from_dict, session_from_json, session_to_json

def sample_session():
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    item = Observation(1, now, True, latency_ms=14.5, rssi_dbm=-82, metadata={"source": "radio"})
    return Session("s-1", "meshcore", now, "1.0.0", "node-a", (item,), conditions={"weather": "clear"})

def test_session_json_round_trip_preserves_observations_and_metadata():
    original = sample_session()
    restored = session_from_json(session_to_json(original))
    assert restored == original

def test_session_import_accepts_zulu_timestamps():
    data = json.loads(session_to_json(sample_session()))
    data["started_at"] = "2026-01-01T00:00:00Z"
    data["observations"][0]["sent_at"] = "2026-01-01T00:00:00Z"
    restored = session_from_dict(data)
    assert restored.started_at.utcoffset().total_seconds() == 0

def test_session_import_rejects_naive_timestamp():
    data = json.loads(session_to_json(sample_session()))
    data["started_at"] = "2026-01-01T00:00:00"
    with pytest.raises(ValueError, match="timezone-aware"):
        session_from_dict(data)

def test_session_import_rejects_unknown_fields_instead_of_dropping_them():
    data = json.loads(session_to_json(sample_session()))
    data["unrecognized"] = "value"
    with pytest.raises(ValueError, match="unsupported fields"):
        session_from_dict(data)

def test_session_import_rejects_non_json_object():
    with pytest.raises(ValueError, match="JSON object"):
        session_from_dict([])

def test_session_import_rejects_invalid_json():
    with pytest.raises(ValueError, match="valid JSON"):
        session_from_json("{")

def test_session_import_rejects_latency_for_failed_packet():
    data = json.loads(session_to_json(sample_session()))
    data["observations"][0]["received"] = False
    with pytest.raises(ValueError, match="unsuccessful"):
        session_from_dict(data)
