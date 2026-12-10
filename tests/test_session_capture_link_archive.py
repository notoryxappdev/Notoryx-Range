from datetime import datetime, timezone
import json
import pytest

from notoryx_range.session_capture_link import SessionCaptureAssociation
from notoryx_range.session_capture_link_archive import association_from_json, association_to_json

NOW = datetime(2026, 12, 6, tzinfo=timezone.utc)


def sample():
    return SessionCaptureAssociation("session-1", "capture-1", "same-run", NOW, {"operator": "test"})


def test_association_json_round_trip():
    assert association_from_json(association_to_json(sample())) == sample()


def test_association_import_rejects_unknown_fields():
    value = json.loads(association_to_json(sample()))
    value["extra"] = True
    with pytest.raises(ValueError, match="exactly"):
        association_from_json(json.dumps(value))


def test_association_import_rejects_unknown_schema():
    value = json.loads(association_to_json(sample()))
    value["schema_version"] = "2.0.0"
    with pytest.raises(ValueError, match="unsupported"):
        association_from_json(json.dumps(value))


def test_association_import_rejects_naive_timestamp():
    value = json.loads(association_to_json(sample()))
    value["associated_at"] = "2026-12-06T00:00:00"
    with pytest.raises(ValueError, match="timezone-aware"):
        association_from_json(json.dumps(value))
